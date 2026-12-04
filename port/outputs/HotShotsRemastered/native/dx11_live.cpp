#include "dx11_live.h"

#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>

#include "gs_trace.h"
#include "pcsx2gs_api.h"
#include "runtime/guest_call_profile.h"

#include <stdexcept>
#include <vector>

namespace hotshots_dx11
{
    struct Session
    {
        HMODULE module{};
        HWND window{};
        const Pcsx2GsApi *api{};
        bool opened = false;
        ~Session()
        {
            if (opened) api->close();
            if (window) DestroyWindow(window);
            if (module) FreeLibrary(module);
        }
    };

    static Session session;

    void reset()
    {
        if (session.opened) session.api->reset();
    }

    bool only()
    {
        static const bool enabled = std::getenv("HOTSHOTS_DX11_ONLY") != nullptr;
        return enabled;
    }

    static Session *open()
    {
        static const char *const dll = std::getenv("HOTSHOTS_DX11_DLL");
        if (!dll)
        {
            if (only()) throw std::runtime_error("HOTSHOTS_DX11_ONLY requires HOTSHOTS_DX11_DLL");
            return nullptr;
        }
        if (session.opened) return &session;
        const char *const resources = std::getenv("HOTSHOTS_DX11_RESOURCES");
        if (!resources)
            throw std::runtime_error("HOTSHOTS_DX11_RESOURCES is required for live DX11");
        session.module = LoadLibraryA(dll);
        const auto getApi = session.module ? reinterpret_cast<Pcsx2GsGetApiFn>(
            GetProcAddress(session.module, "pcsx2gs_get_api")) : nullptr;
        session.api = getApi ? getApi(PCSX2GS_API_VERSION) : nullptr;
        if (!session.api) throw std::runtime_error("Could not load the live DX11 GS API");
        session.window = CreateWindowExA(0, "STATIC", "Hot Shots DX11 probe", WS_OVERLAPPEDWINDOW,
                                         0, 0, 640, 480, nullptr, nullptr, GetModuleHandleA(nullptr), nullptr);
        const Pcsx2GsOpenParams params{session.window, 640, 480, 1.0f, resources, ".", 0, 0,
                                       "accurate_alpha_test=1"};
        session.opened = session.window && session.api->open(&params);
        if (!session.opened) throw std::runtime_error("Could not initialize the live DX11 GS");
        std::fprintf(stderr, "[hotshots:dx11] live GIF and FIFO backend initialized\n");
        return &session;
    }

    void gif(const uint8_t *bytes, uint32_t size)
    {
        if (auto *gs = open())
        {
            if (size % 16u != 0u) throw std::runtime_error("Live DX11 received an unaligned GIF packet");
            guest_call_profile::Scope profile(0x10006010u, 0x10006010u);
            gs->api->gif(bytes, size / 16u);
        }
    }

    void fifo(uint8_t *bytes, uint32_t size)
    {
        if (!session.opened || size == 0u) return;
        guest_call_profile::Scope profile(0x10006030u, 0x10006030u);
        const unsigned previous = bytes[0];
        constexpr uint32_t quadwordBytes = 16u;
        const uint32_t quadwords = size / quadwordBytes + (size % quadwordBytes != 0u);
        if ((reinterpret_cast<uintptr_t>(bytes) % quadwordBytes) == 0u && size % quadwordBytes == 0u)
        {
            session.api->read_fifo(bytes, quadwords);
        }
        else
        {
            struct alignas(16) Quadword { uint8_t bytes[quadwordBytes]; };
            std::vector<Quadword> buffer(quadwords);
            session.api->read_fifo(buffer.front().bytes, quadwords);
            std::memcpy(bytes, buffer.data(), size);
        }
        static thread_local unsigned reads = 0;
        if (++reads <= 3u)
            std::fprintf(stderr, "[hotshots:dx11] guest FIFO read bytes=%u original_first=%u dx11_first=%u\n",
                         size, previous, unsigned(bytes[0]));
    }

    void field(const GSRegisters &regs, uint64_t tick)
    {
        if (!session.opened) return;
        Pcsx2GsPrivRegs field{};
        std::memcpy(field.regset1, &regs.pmode, sizeof(field.regset1));
        field.csr = regs.csr.load(std::memory_order_acquire);
        field.imr = regs.imr;
        field.busdir = regs.busdir;
        field.siglblid = regs.siglblid;
        {
            guest_call_profile::Scope profile(0x10006020u, 0x10006020u);
            session.api->vsync(&field);
        }
        static const char *const output = std::getenv("HOTSHOTS_DX11_SNAPSHOT");
        static const uint64_t snapshotTick = [] {
            const char *value = std::getenv("HOTSHOTS_DX11_SNAPSHOT_TICK");
            return value ? std::strtoull(value, nullptr, 10) : 0ull;
        }();
        static thread_local bool saved = false;
        if (output && snapshotTick && tick >= snapshotTick && !saved)
        {
            saved = true;
            std::fprintf(stderr, "[hotshots:dx11] snapshot tick=%llu saved=%d\n",
                         static_cast<unsigned long long>(tick), session.api->snapshot(output));
        }
    }
}
