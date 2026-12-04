#pragma once

#include <cstdint>

namespace hotshots_win32_frontend
{
    bool initialize(const char *title, uint32_t width, uint32_t height, bool hidden, bool fullscreen);
    void shutdown();
    bool active();
    bool shouldClose();
    void *windowHandle();
    uint32_t width();
    uint32_t height();
    void setTargetFps(uint32_t fps);
    void pollEvents();
    void waitUntilNextFrame();
    void toggleFullscreen();

    bool keyDown(int raylibKey);
    bool keyPressed(int raylibKey);
    bool gamepadAvailable(int gamepad);
    bool gamepadButtonDown(int gamepad, int raylibButton);
    float gamepadAxisMovement(int gamepad, int raylibAxis);
}
