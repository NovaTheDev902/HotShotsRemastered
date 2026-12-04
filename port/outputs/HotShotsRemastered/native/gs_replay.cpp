#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include "gs_trace.h"
#include "pcsx2gs_api.h"
#include "runtime/gs/gs_frontend.h"
#include "runtime/gs/gs_threaded_backend.h"

#include <algorithm>
#include <chrono>
#include <fstream>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <vector>

using namespace hotshots_gs_trace;

int main(int argc, char **argv)
{
    if (argc != 4 && argc != 6)
    {
        std::cerr << "Usage: hotshots_gs_replay trace first_timed_tick snapshot [pcsx2gs.dll resources]\n";
        return 2;
    }
    struct Renderer
    {
        HMODULE module{};
        HWND window{};
        const Pcsx2GsApi *api{};
        bool opened = false;
        ~Renderer()
        {
            if (opened) api->close();
            if (window) DestroyWindow(window);
            if (module) FreeLibrary(module);
        }
    } renderer;
    try
    {
        const auto firstTimedTick = std::stoull(argv[2]);
        std::ifstream input(argv[1], std::ios::binary);
        char header[sizeof(magic)]{};
        if (!input.read(header, sizeof(header)) || std::memcmp(header, magic, sizeof(header)))
            throw std::runtime_error("Invalid GS trace header");
        GSRegisters regs{};
        std::vector<uint8_t> vram(PS2_GS_VRAM_SIZE);
        std::unique_ptr<GS> gs;
        if (argc == 6)
        {
            renderer.module = LoadLibraryA(argv[4]);
            if (!renderer.module)
                throw std::runtime_error("Could not load the requested PCSX2 renderer");
            const auto getApi = reinterpret_cast<Pcsx2GsGetApiFn>(GetProcAddress(renderer.module, "pcsx2gs_get_api"));
            renderer.api = getApi ? getApi(PCSX2GS_API_VERSION) : nullptr;
            if (!renderer.api)
                throw std::runtime_error("Incompatible PCSX2 renderer API");
            renderer.window = CreateWindowExA(0, "STATIC", "GS replay", WS_OVERLAPPEDWINDOW,
                                               0, 0, 640, 480, nullptr, nullptr, GetModuleHandleA(nullptr), nullptr);
            const Pcsx2GsOpenParams params{renderer.window, 640, 480, 1.0f, argv[5], ".", 0, 0,
                                           "accurate_alpha_test=1"};
            renderer.opened = renderer.window && renderer.api->open(&params);
            if (!renderer.opened)
                throw std::runtime_error("Could not open the PCSX2 renderer");
        }
        else
        {
            gs = std::make_unique<GS>();
            gs->init(vram.data(), static_cast<uint32_t>(vram.size()), &regs);
            gs->setRasterBackend(GSThreadedBackend::MakeDefault());
        }

        using Clock = std::chrono::steady_clock;
        auto fieldStart = Clock::now();
        double elapsedMs = 0;
        uint64_t fields = 0, mismatches = 0, lastField = 0, records = 0;
        std::vector<uint8_t> bytes, readback;
        Record record{};
        while (input.read(reinterpret_cast<char *>(&record), sizeof(record)))
        {
            ++records;
            if (record.size > 16u * 1024u * 1024u)
                throw std::runtime_error("Oversized GS trace record");
            bytes.resize(record.size);
            if (record.size && !input.read(reinterpret_cast<char *>(bytes.data()), record.size))
                throw std::runtime_error("Truncated GS trace payload");
            switch (record.kind)
            {
            case Kind::Gif:
                if ((record.size & 15u) != 0)
                    throw std::runtime_error("Unaligned GIF trace packet");
                if (gs) gs->processGIFPacket(bytes.data(), record.size);
                else renderer.api->gif(bytes.data(), record.size / 16);
                break;
            case Kind::Field:
            {
                Registers values{};
                if (record.size != sizeof(values))
                    throw std::runtime_error("Invalid GS field size");
                std::memcpy(values.data(), bytes.data(), sizeof(values));
                if (gs)
                {
                    std::memcpy(&regs.pmode, values.data(), 15 * sizeof(uint64_t));
                    regs.csr.store(values[15]);
                    regs.imr = values[16];
                    regs.busdir = values[17];
                    regs.siglblid = values[18];
                    regs.vsyncTick.store(record.tick);
                    gs->latchHostPresentationFrame();
                }
                else
                {
                    Pcsx2GsPrivRegs field{};
                    std::memcpy(field.regset1, values.data(), sizeof(field.regset1));
                    field.csr = values[15];
                    field.imr = values[16];
                    field.busdir = values[17];
                    field.siglblid = values[18];
                    renderer.api->vsync(&field);
                }
                const auto now = Clock::now();
                if (record.tick >= firstTimedTick)
                {
                    elapsedMs += std::chrono::duration<double, std::milli>(now - fieldStart).count();
                    ++fields;
                }
                fieldStart = now;
                lastField = record.tick;
                break;
            }
            case Kind::Reset:
                if (gs) gs->reset();
                else renderer.api->reset();
                break;
            case Kind::Fifo:
                if ((record.size & 15u) != 0)
                    throw std::runtime_error("Replay requires whole-qword FIFO reads");
                readback.assign(record.size, 0);
                if (gs) gs->consumeLocalToHostBytes(readback.data(), record.size);
                else renderer.api->read_fifo(readback.data(), record.size / 16);
                if (readback != bytes)
                {
                    if (mismatches < 3)
                    {
                        const auto first = std::mismatch(bytes.begin(), bytes.end(), readback.begin());
                        std::cerr << "FIFO mismatch after field " << lastField << " at record " << records
                                  << ", byte " << (first.first - bytes.begin()) << " of " << record.size
                                  << ", expected " << unsigned(*first.first)
                                  << ", received " << unsigned(*first.second) << '\n';
                    }
                    if (std::getenv("HOTSHOTS_GS_REPLAY_FIRST_FIFO"))
                    {
                        const auto nonzero = [](uint8_t n) { return n != 0; };
                        std::cerr << "Nonzero bytes: expected " << std::count_if(bytes.begin(), bytes.end(), nonzero)
                                  << ", received " << std::count_if(readback.begin(), readback.end(), nonzero) << '\n';
                        return 1;
                    }
                    ++mismatches;
                }
                break;
            case Kind::End:
                if (!fields)
                    throw std::runtime_error("No fields reached the timed window");
                if (gs)
                {
                    uint32_t width{}, height{};
                    if (!gs->copyLatchedHostPresentationFrame(bytes, width, height))
                        throw std::runtime_error("No OpenGL frame to save");
                    std::ofstream out(argv[3], std::ios::binary);
                    out << "P6\n" << width << ' ' << height << "\n255\n";
                    for (size_t i = 0; i < bytes.size(); i += 4)
                        out.write(reinterpret_cast<const char *>(bytes.data() + i), 3);
                    if (!out) throw std::runtime_error("Could not save the OpenGL snapshot");
                }
                else if (!renderer.api->snapshot(argv[3]))
                    throw std::runtime_error("Could not save the PCSX2 snapshot");
                std::cout << "fields=" << fields << " elapsed_ms=" << elapsedMs
                          << " ms_per_field=" << elapsedMs / fields << " fifo_mismatches=" << mismatches << '\n';
                return mismatches ? 1 : 0;
            default:
                throw std::runtime_error("Unknown GS trace record");
            }
        }
        throw std::runtime_error("GS trace has no end marker");
    }
    catch (const std::exception &error)
    {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
