#include "dx11_live.h"

#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>

#include "gs_trace.h"
#include "pcsx2gs_api.h"
#include "runtime/guest_call_profile.h"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <exception>
#include <future>
#include <memory>
#include <mutex>
#include <stdexcept>
#include <string>
#include <thread>
#include <utility>
#include <vector>

namespace hotshots_dx11
{
    namespace
    {
        using Clock = std::chrono::steady_clock;

        struct alignas(16) Quadword
        {
            uint8_t bytes[16];
        };

        struct Command
        {
            enum class Kind
            {
                Gif,
                Fifo,
                Field,
                Reset,
                Snapshot,
                Present,
            };

            Kind kind = Kind::Reset;
            std::vector<uint8_t> bytes;
            Pcsx2GsPrivRegs field{};
            uint32_t size = 0;
            uint64_t gifCalls = 0;
            std::string path;
            std::promise<std::vector<uint8_t>> fifoResult;
            std::promise<int> snapshotResult;
        };

        struct Session
        {
            HMODULE module{};
            HWND window{};
            HWND parent{};
            const Pcsx2GsApi *api{}; // Used by the GS owner thread only.
            std::thread worker;
            std::mutex mutex;
            std::condition_variable changed;
            std::condition_variable spaceAvailable;
            std::deque<Command> queue;
            bool started = false;
            bool stopping = false;
            bool pendingPresent = false;
            bool opened = false;
            bool snapshotQueued = false;
            uint64_t pendingGifCalls = 0;
            std::vector<uint8_t> pendingGif; // Producer-owned; the game thread is the sole producer.
            std::atomic<uint32_t> hostWidth{0};
            std::atomic<uint32_t> hostHeight{0};
            std::atomic<uint32_t> desiredWidth{0};
            std::atomic<uint32_t> desiredHeight{0};
            uint64_t presentRequests = 0;
            uint64_t coalescedRequests = 0;
        };

        Session session;
        constexpr size_t kQueueLimit = 32u;
        constexpr auto kPresentInterval = std::chrono::nanoseconds(8333333);

        bool onlyEnabled()
        {
            static const bool enabled = []
            {
                const char *value = std::getenv("HOTSHOTS_DX11_ONLY");
                return value && std::strcmp(value, "1") == 0;
            }();
            return enabled;
        }

        bool nvidiaSmoothMotionEnabled()
        {
            static const bool enabled = []
            {
                const char *value = std::getenv("HOTSHOTS_NVIDIA_SMOOTH_MOTION");
                return value && std::strcmp(value, "1") == 0;
            }();
            return enabled;
        }

        void enqueue(Command &&command)
        {
            std::unique_lock<std::mutex> lock(session.mutex);
            session.spaceAvailable.wait(lock, []
                                        { return session.stopping || session.queue.size() < kQueueLimit; });
            if (session.stopping)
                throw std::runtime_error("DX11 GS command queue is stopping");
            session.queue.push_back(std::move(command));
            lock.unlock();
            session.changed.notify_one();
        }

        void queuePendingGif()
        {
            if (session.pendingGif.empty())
                return;
            Command command;
            command.kind = Command::Kind::Gif;
            command.bytes = std::move(session.pendingGif);
            session.pendingGif.clear();
            command.size = static_cast<uint32_t>(command.bytes.size());
            command.gifCalls = session.pendingGifCalls;
            enqueue(std::move(command));
            session.pendingGifCalls = 0;
        }

        void closeOnWorker()
        {
            if (session.opened)
            {
                try
                {
                    session.api->close();
                }
                catch (...)
                {
                    std::fprintf(stderr, "[hotshots:dx11] GS close failed\n");
                }
                session.opened = false;
            }
            session.api = nullptr;
            if (session.module)
            {
                FreeLibrary(session.module);
                session.module = nullptr;
            }
        }

        void openOnWorker()
        {
            const char *dll = std::getenv("HOTSHOTS_DX11_DLL");
            if (!dll)
                throw std::runtime_error("HOTSHOTS_DX11_DLL is required for the live DX11 GS");
            const char *resources = std::getenv("HOTSHOTS_DX11_RESOURCES");
            if (!resources)
                throw std::runtime_error("HOTSHOTS_DX11_RESOURCES is required for live DX11");

            session.module = LoadLibraryA(dll);
            auto getApi = session.module ? reinterpret_cast<Pcsx2GsGetApiFn>(
                GetProcAddress(session.module, "pcsx2gs_get_api")) : nullptr;
            session.api = getApi ? getApi(PCSX2GS_API_VERSION) : nullptr;
            if (!session.api || !session.api->present_current_frame)
                throw std::runtime_error("Could not load the v5 live DX11 GS API");

            const uint32_t width = std::max(1u, session.hostWidth.load(std::memory_order_acquire));
            const uint32_t height = std::max(1u, session.hostHeight.load(std::memory_order_acquire));
            const Pcsx2GsOpenParams params{session.window, width, height, 1.0f, resources, ".", 0, 0,
                                           "accurate_alpha_test=1"};
            session.opened = session.window && session.api->open(&params);
            if (!session.opened)
                throw std::runtime_error("Could not initialize the live DX11 GS");
            session.desiredWidth.store(width, std::memory_order_release);
            session.desiredHeight.store(height, std::memory_order_release);
            std::fprintf(stderr, "[hotshots:dx11] live GS owner thread initialized (API v%u)\n",
                         PCSX2GS_API_VERSION);
            if (nvidiaSmoothMotionEnabled())
                std::fprintf(stderr,
                             "[hotshots:dx11] NVIDIA Smooth Motion path requested: presenting guest fields only; enable the per-program driver setting to generate intermediate frames\n");
        }

        void applyResize()
        {
            const uint32_t width = session.desiredWidth.load(std::memory_order_acquire);
            const uint32_t height = session.desiredHeight.load(std::memory_order_acquire);
            if (width == 0u || height == 0u || !session.api)
                return;
            if (width != session.hostWidth.load(std::memory_order_acquire) ||
                height != session.hostHeight.load(std::memory_order_acquire))
            {
                session.api->resize(width, height);
                session.hostWidth.store(width, std::memory_order_release);
                session.hostHeight.store(height, std::memory_order_release);
            }
        }

        void completeException(Command &command, std::exception_ptr error)
        {
            try
            {
                if (command.kind == Command::Kind::Fifo)
                    command.fifoResult.set_exception(error);
                else if (command.kind == Command::Kind::Snapshot)
                    command.snapshotResult.set_exception(error);
            }
            catch (...)
            {
            }
        }

        void process(Command &command, Clock::time_point &lastPresent,
                     uint64_t &guestFields, uint64_t &extraPresents, uint64_t &throttledRequests)
        {
            applyResize();
            switch (command.kind)
            {
            case Command::Kind::Gif:
            {
                guest_call_profile::Scope profile(0x10006010u, 0x10006010u);
                session.api->gif(command.bytes.data(), command.size / 16u);
                static unsigned batches = 0;
                if (batches++ < 4u)
                    std::fprintf(stderr, "[hotshots:dx11] queued GIF batch calls=%llu qwc=%u\n",
                                 static_cast<unsigned long long>(command.gifCalls), command.size / 16u);
                break;
            }
            case Command::Kind::Fifo:
            {
                guest_call_profile::Scope profile(0x10006030u, 0x10006030u);
                {
                    const uint32_t qwc = command.size / 16u + (command.size % 16u != 0u);
                    std::vector<Quadword> aligned(qwc);
                    if (qwc != 0u)
                        session.api->read_fifo(aligned.front().bytes, qwc);
                    std::vector<uint8_t> result(command.size);
                    if (command.size != 0u)
                        std::memcpy(result.data(), aligned.data(), command.size);
                    command.fifoResult.set_value(std::move(result));
                }
                break;
            }
            case Command::Kind::Field:
            {
                guest_call_profile::Scope profile(0x10006020u, 0x10006020u);
                session.api->vsync(&command.field);
                lastPresent = Clock::now(); // VSync presents once; the host pacer fills intervening refreshes.
                ++guestFields;
                break;
            }
            case Command::Kind::Reset:
                session.api->reset();
                break;
            case Command::Kind::Snapshot:
            {
                const int saved = session.api->snapshot(command.path.c_str());
                std::fprintf(stderr, "[hotshots:dx11] snapshot saved=%d path=%s\n", saved, command.path.c_str());
                command.snapshotResult.set_value(saved);
                break;
            }
            case Command::Kind::Present:
                break;
            }

            const auto now = Clock::now();
            bool mayPresent = command.kind == Command::Kind::Present;
            if (!mayPresent)
            {
                std::lock_guard<std::mutex> lock(session.mutex);
                mayPresent = session.pendingPresent && session.queue.empty() && !session.stopping;
                if (mayPresent)
                    session.pendingPresent = false;
            }
            if (mayPresent)
            {
                if (now - lastPresent >= kPresentInterval)
                {
                    guest_call_profile::Scope profile(0x10006040u, 0x10006040u);
                    session.api->present_current_frame();
                    lastPresent = Clock::now();
                    ++extraPresents;
                }
                else
                {
                    ++throttledRequests;
                }
            }

            static auto lastReport = Clock::now();
            static uint64_t reportedRequests = 0;
            static uint64_t reportedCoalesced = 0;
            static uint64_t reportedGuest = 0;
            static uint64_t reportedExtra = 0;
            static uint64_t reportedThrottled = 0;
            if (now - lastReport >= std::chrono::seconds(2))
            {
                uint64_t requests = 0;
                uint64_t coalesced = 0;
                size_t queuedCommands = 0;
                {
                    std::lock_guard<std::mutex> lock(session.mutex);
                    requests = session.presentRequests;
                    coalesced = session.coalescedRequests;
                    queuedCommands = session.queue.size();
                }
                std::fprintf(stderr,
                             "[hotshots:dx11-present] seconds=%.2f hostRequests=%llu coalesced=%llu guestVsyncs=%llu extraPresents=%llu throttled=%llu queue=%zu\n",
                             std::chrono::duration<double>(now - lastReport).count(),
                             static_cast<unsigned long long>(requests - reportedRequests),
                             static_cast<unsigned long long>(coalesced - reportedCoalesced),
                             static_cast<unsigned long long>(guestFields - reportedGuest),
                             static_cast<unsigned long long>(extraPresents - reportedExtra),
                             static_cast<unsigned long long>(throttledRequests - reportedThrottled),
                             queuedCommands);
                reportedRequests = requests;
                reportedCoalesced = coalesced;
                reportedGuest = guestFields;
                reportedExtra = extraPresents;
                reportedThrottled = throttledRequests;
                lastReport = now;
            }
        }

        void workerMain(const std::shared_ptr<std::promise<void>> &ready)
        {
            try
            {
                openOnWorker();
                ready->set_value();
            }
            catch (...)
            {
                ready->set_exception(std::current_exception());
                closeOnWorker();
                return;
            }

            auto lastPresent = Clock::now();
            uint64_t guestFields = 0;
            uint64_t extraPresents = 0;
            uint64_t throttledRequests = 0;
            for (;;)
            {
                Command command;
                bool haveCommand = false;
                {
                    std::unique_lock<std::mutex> lock(session.mutex);
                    session.changed.wait(lock, []
                                         { return session.stopping || !session.queue.empty() || session.pendingPresent; });
                    if (!session.queue.empty())
                    {
                        command = std::move(session.queue.front());
                        session.queue.pop_front();
                        haveCommand = true;
                        session.spaceAvailable.notify_one();
                    }
                    else if (session.stopping)
                    {
                        break;
                    }
                    else if (session.pendingPresent)
                    {
                        session.pendingPresent = false;
                        command.kind = Command::Kind::Present;
                        haveCommand = true;
                    }
                }
                if (!haveCommand)
                    continue;
                try
                {
                    process(command, lastPresent, guestFields, extraPresents, throttledRequests);
                }
                catch (const std::exception &error)
                {
                    completeException(command, std::current_exception());
                    std::fprintf(stderr, "[hotshots:dx11] GS command failed: %s\n", error.what());
                }
                catch (...)
                {
                    completeException(command, std::current_exception());
                    std::fprintf(stderr, "[hotshots:dx11] GS command failed: unknown exception\n");
                }
            }
            closeOnWorker();
        }
    }

    void initialize(void *parentWindow, uint32_t width, uint32_t height)
    {
        if (!std::getenv("HOTSHOTS_DX11_DLL") || session.started)
            return;
        if (onlyEnabled() && !parentWindow)
            throw std::runtime_error("DX11-only mode requires the host window handle");

        session.parent = onlyEnabled() ? static_cast<HWND>(parentWindow) : nullptr;
        const uint32_t windowWidth = session.parent ? std::max(1u, width) : 640u;
        const uint32_t windowHeight = session.parent ? std::max(1u, height) : 480u;
        const DWORD style = session.parent ? (WS_CHILD | WS_VISIBLE) : WS_OVERLAPPEDWINDOW;
        session.window = CreateWindowExA(0, "STATIC", "Hot Shots DX11", style, 0, 0,
                                         static_cast<int>(windowWidth), static_cast<int>(windowHeight),
                                         session.parent, nullptr, GetModuleHandleA(nullptr), nullptr);
        if (!session.window)
            throw std::runtime_error("Could not create the DX11 GS output window");
        session.hostWidth.store(windowWidth, std::memory_order_release);
        session.hostHeight.store(windowHeight, std::memory_order_release);
        session.desiredWidth.store(windowWidth, std::memory_order_release);
        session.desiredHeight.store(windowHeight, std::memory_order_release);

        auto ready = std::make_shared<std::promise<void>>();
        auto initialized = ready->get_future();
        try
        {
            session.worker = std::thread([ready] { workerMain(ready); });
            initialized.get();
            session.started = true;
            std::fprintf(stderr, "[hotshots:dx11] output=%s size=%ux%u\n",
                         session.parent ? "embedded" : "diagnostic", windowWidth, windowHeight);
        }
        catch (...)
        {
            if (session.worker.joinable())
                session.worker.join();
            if (session.window)
                DestroyWindow(session.window);
            session.window = nullptr;
            session.parent = nullptr;
            throw;
        }
    }

    void shutdown()
    {
        if (!session.started)
            return;
        queuePendingGif();
        {
            std::lock_guard<std::mutex> lock(session.mutex);
            session.pendingPresent = false;
            session.stopping = true;
        }
        session.changed.notify_all();
        session.spaceAvailable.notify_all();
        if (session.worker.joinable())
            session.worker.join();
        if (session.window)
            DestroyWindow(session.window); // Created by and destroyed on the host window thread.
        session.window = nullptr;
        session.parent = nullptr;
        session.started = false;
        session.stopping = false;
        session.snapshotQueued = false;
        session.queue.clear();
        session.pendingGif.clear();
        session.pendingGifCalls = 0;
        session.presentRequests = 0;
        session.coalescedRequests = 0;
    }

    void gif(const uint8_t *bytes, uint32_t size)
    {
        if (!session.started || !bytes || size == 0u)
            return;
        if ((size & 15u) != 0u)
            throw std::runtime_error("Live DX11 received an unaligned GIF packet");
        if (session.pendingGif.size() > static_cast<size_t>(UINT32_MAX) - size)
            throw std::runtime_error("Live DX11 GIF batch exceeded the API size limit");
        session.pendingGif.insert(session.pendingGif.end(), bytes, bytes + size);
        ++session.pendingGifCalls;
    }

    void fifo(uint8_t *bytes, uint32_t size)
    {
        if (!session.started || !bytes || size == 0u)
            return;
        queuePendingGif();
        Command command;
        command.kind = Command::Kind::Fifo;
        command.size = size;
        auto result = command.fifoResult.get_future();
        enqueue(std::move(command));
        const std::vector<uint8_t> readback = result.get();
        if (readback.size() != size)
            throw std::runtime_error("Live DX11 FIFO read returned an incomplete result");
        std::memcpy(bytes, readback.data(), size);
        static thread_local unsigned reads = 0;
        if (++reads <= 3u)
            std::fprintf(stderr, "[hotshots:dx11] guest FIFO read bytes=%u first=%u\n", size, unsigned(bytes[0]));
    }

    void field(const GSRegisters &regs, uint64_t tick)
    {
        if (!session.started)
            return;
        queuePendingGif();
        Command command;
        command.kind = Command::Kind::Field;
        std::memcpy(command.field.regset1, &regs.pmode, sizeof(command.field.regset1));
        command.field.csr = regs.csr.load(std::memory_order_acquire);
        command.field.imr = regs.imr;
        command.field.busdir = regs.busdir;
        command.field.siglblid = regs.siglblid;
        enqueue(std::move(command));

        static const char *const output = std::getenv("HOTSHOTS_DX11_SNAPSHOT");
        static const uint64_t snapshotTick = []
        {
            const char *value = std::getenv("HOTSHOTS_DX11_SNAPSHOT_TICK");
            return value ? std::strtoull(value, nullptr, 10) : 0ull;
        }();
        if (output && snapshotTick && tick >= snapshotTick && !session.snapshotQueued)
        {
            session.snapshotQueued = true;
            Command snapshot;
            snapshot.kind = Command::Kind::Snapshot;
            snapshot.path = output;
            auto saved = snapshot.snapshotResult.get_future();
            enqueue(std::move(snapshot));
            (void)saved.get();
        }
    }

    void reset()
    {
        if (!session.started)
            return;
        queuePendingGif();
        Command command;
        command.kind = Command::Kind::Reset;
        enqueue(std::move(command));
    }

    void resize(uint32_t width, uint32_t height)
    {
        if (!session.started || !session.parent || width == 0u || height == 0u)
            return;
        const uint32_t oldWidth = session.desiredWidth.exchange(width, std::memory_order_acq_rel);
        const uint32_t oldHeight = session.desiredHeight.exchange(height, std::memory_order_acq_rel);
        if (width == oldWidth && height == oldHeight)
            return;
        SetWindowPos(session.window, nullptr, 0, 0, static_cast<int>(width), static_cast<int>(height),
                     SWP_NOZORDER | SWP_NOACTIVATE);
        session.changed.notify_one(); // The owner thread performs the API resize at its next safe boundary.
    }

    void requestPresent()
    {
        if (!session.started || !onlyEnabled() || nvidiaSmoothMotionEnabled())
            return;
        {
            std::lock_guard<std::mutex> lock(session.mutex);
            ++session.presentRequests;
            if (session.pendingPresent)
                ++session.coalescedRequests;
            session.pendingPresent = true;
        }
        session.changed.notify_one();
    }

    bool only()
    {
        return onlyEnabled();
    }
}
