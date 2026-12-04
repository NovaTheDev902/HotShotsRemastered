#pragma once

#include "runtime/ps2_memory.h"

#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <mutex>

namespace hotshots_gs_trace
{
    constexpr char magic[] = "HSGS1";
    enum class Kind : uint32_t { Gif, Field, Reset, Fifo, End };
    struct Record
    {
        Kind kind;
        uint32_t size;
        uint64_t tick;
    };
    using Registers = std::array<uint64_t, 19>;

    inline void write(Kind kind, const void *data, uint32_t size, uint64_t tick = 0)
    {
        static const char *const path = std::getenv("HOTSHOTS_GS_TRACE_FILE");
        if (!path)
            return;
        static std::mutex mutex;
        std::lock_guard lock(mutex);
        static FILE *file = [] {
            FILE *out = std::fopen(path, "wb");
            if (out)
                std::fwrite(magic, sizeof(magic), 1, out);
            else
                std::fprintf(stderr, "[hotshots:gs-trace] cannot open %s\n", path);
            return out;
        }();
        if (!file)
            return;
        const Record record{kind, size, tick};
        const bool written = std::fwrite(&record, sizeof(record), 1, file) == 1 &&
                             (size == 0 || std::fwrite(data, size, 1, file) == 1);
        if (!written || kind == Kind::End)
        {
            const bool complete = std::fclose(file) == 0 && written;
            std::fprintf(stderr, "[hotshots:gs-trace] complete=%u tick=%llu\n", unsigned(complete),
                         static_cast<unsigned long long>(tick));
            file = nullptr;
        }
    }

    inline void field(const GSRegisters &regs, uint64_t tick)
    {
        static const bool enabled = std::getenv("HOTSHOTS_GS_TRACE_FILE") != nullptr;
        if (!enabled)
            return;
        Registers values{};
        std::memcpy(values.data(), &regs.pmode, 15 * sizeof(uint64_t));
        values[15] = regs.csr.load(std::memory_order_acquire);
        values[16] = regs.imr;
        values[17] = regs.busdir;
        values[18] = regs.siglblid;
        write(Kind::Field, values.data(), sizeof(values), tick);
        static const uint64_t stop = [] {
            const char *value = std::getenv("HOTSHOTS_GS_TRACE_END_TICK");
            return value ? std::strtoull(value, nullptr, 10) : 0ull;
        }();
        if (stop != 0 && tick >= stop)
            write(Kind::End, nullptr, 0, tick);
    }
}
