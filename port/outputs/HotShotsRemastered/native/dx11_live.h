#pragma once

#include <cstdint>

struct GSRegisters;

namespace hotshots_dx11
{
    void initialize(void *parentWindow, uint32_t width, uint32_t height);
    void shutdown();
    void gif(const uint8_t *bytes, uint32_t size);
    void fifo(uint8_t *bytes, uint32_t size);
    void field(const GSRegisters &regs, uint64_t tick);
    void reset();
    void resize(uint32_t width, uint32_t height);
    void requestPresent();
    bool only();
}
