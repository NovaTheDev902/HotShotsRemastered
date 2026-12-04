#pragma once

#include <cstdint>

struct GSRegisters;

namespace hotshots_dx11
{
    void gif(const uint8_t *bytes, uint32_t size);
    void fifo(uint8_t *bytes, uint32_t size);
    void field(const GSRegisters &regs, uint64_t tick);
    void reset();
    bool only();
}
