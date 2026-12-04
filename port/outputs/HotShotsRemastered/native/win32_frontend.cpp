#include "win32_frontend.h"

#include <raylib.h>

#ifndef NOMINMAX
#define NOMINMAX
#endif
#define CloseWindow Win32CloseWindow
#define ShowCursor Win32ShowCursor
#include <windows.h>
#include <windowsx.h>
#include <Xinput.h>
#undef CloseWindow
#undef ShowCursor

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <mutex>
#include <string>
#include <thread>

namespace hotshots_win32_frontend
{
    namespace
    {
        using Clock = std::chrono::steady_clock;
        using XInputGetStateFn = DWORD(WINAPI *)(DWORD, XINPUT_STATE *);
        constexpr wchar_t kWindowClass[] = L"HotShotsRemasteredNativeHost";

        struct Frontend
        {
            HWND window{};
            HINSTANCE instance{};
            HMODULE xinput{};
            HANDLE frameTimer{};
            XInputGetStateFn getXInputState{};
            std::mutex gamepadMutex;
            std::array<XINPUT_STATE, XUSER_MAX_COUNT> gamepads{};
            std::array<bool, XUSER_MAX_COUNT> gamepadConnected{};
            std::array<bool, 256> pressed{};
            WINDOWPLACEMENT windowedPlacement{sizeof(WINDOWPLACEMENT)};
            DWORD windowedStyle{};
            uint32_t clientWidth{};
            uint32_t clientHeight{};
            uint32_t targetFps{120};
            Clock::time_point nextFrame{};
            bool closeRequested{};
            bool fullscreen{};
            bool isActive{};
        };

        Frontend frontend;

        int virtualKey(int key)
        {
            switch (key)
            {
            case KEY_UP: return VK_UP;
            case KEY_DOWN: return VK_DOWN;
            case KEY_LEFT: return VK_LEFT;
            case KEY_RIGHT: return VK_RIGHT;
            case KEY_ENTER: return VK_RETURN;
            case KEY_LEFT_ALT: return VK_LMENU;
            case KEY_RIGHT_ALT: return VK_RMENU;
            case KEY_LEFT_CONTROL: return VK_LCONTROL;
            case KEY_RIGHT_CONTROL: return VK_RCONTROL;
            case KEY_RIGHT_SHIFT: return VK_RSHIFT;
            case KEY_SPACE: return VK_SPACE;
            case KEY_TAB: return VK_TAB;
            case KEY_BACKSPACE: return VK_BACK;
            case KEY_ONE: return '1';
            case KEY_THREE: return '3';
            case KEY_A: return 'A';
            case KEY_C: return 'C';
            case KEY_D: return 'D';
            case KEY_E: return 'E';
            case KEY_Q: return 'Q';
            case KEY_R: return 'R';
            case KEY_S: return 'S';
            case KEY_V: return 'V';
            case KEY_W: return 'W';
            case KEY_X: return 'X';
            case KEY_Z: return 'Z';
            default: return 0;
            }
        }

        void pumpMessages(bool clearPressed)
        {
            if (clearPressed)
                frontend.pressed.fill(false);

            MSG message{};
            while (PeekMessageW(&message, nullptr, 0, 0, PM_REMOVE))
            {
                if (message.message == WM_QUIT)
                {
                    frontend.closeRequested = true;
                    continue;
                }
                TranslateMessage(&message);
                DispatchMessageW(&message);
            }
        }

        void updateGamepads()
        {
            std::lock_guard<std::mutex> lock(frontend.gamepadMutex);
            for (DWORD index = 0; index < XUSER_MAX_COUNT; ++index)
            {
                XINPUT_STATE state{};
                const bool connected = frontend.getXInputState &&
                                       frontend.getXInputState(index, &state) == ERROR_SUCCESS;
                frontend.gamepadConnected[index] = connected;
                if (connected)
                    frontend.gamepads[index] = state;
            }
        }

        LRESULT CALLBACK windowProcedure(HWND window, UINT message, WPARAM wParam, LPARAM lParam)
        {
            switch (message)
            {
            case WM_CLOSE:
                frontend.closeRequested = true;
                return 0;
            case WM_DESTROY:
                frontend.closeRequested = true;
                PostQuitMessage(0);
                return 0;
            case WM_SIZE:
                frontend.clientWidth = static_cast<uint32_t>(LOWORD(lParam));
                frontend.clientHeight = static_cast<uint32_t>(HIWORD(lParam));
                return 0;
            case WM_KEYDOWN:
            case WM_SYSKEYDOWN:
                if ((lParam & (1ll << 30)) == 0 && wParam < frontend.pressed.size())
                    frontend.pressed[wParam] = true;
                if (message == WM_SYSKEYDOWN && wParam == VK_RETURN && (GetKeyState(VK_MENU) & 0x8000))
                {
                    toggleFullscreen();
                    return 0;
                }
                break;
            case WM_KEYUP:
            case WM_SYSKEYUP:
                break;
            case WM_KILLFOCUS:
                frontend.pressed.fill(false);
                break;
            }
            return DefWindowProcW(window, message, wParam, lParam);
        }

        bool loadXInput()
        {
            constexpr const wchar_t *candidates[] = {L"xinput1_4.dll", L"xinput9_1_0.dll", L"xinput1_3.dll"};
            for (const wchar_t *candidate : candidates)
            {
                frontend.xinput = LoadLibraryW(candidate);
                if (frontend.xinput)
                {
                    frontend.getXInputState = reinterpret_cast<XInputGetStateFn>(
                        GetProcAddress(frontend.xinput, "XInputGetState"));
                    if (frontend.getXInputState)
                        return true;
                    FreeLibrary(frontend.xinput);
                    frontend.xinput = nullptr;
                }
            }
            return false;
        }

        bool gamepadButton(const XINPUT_GAMEPAD &pad, int button)
        {
            switch (button)
            {
            case GAMEPAD_BUTTON_LEFT_FACE_UP: return (pad.wButtons & XINPUT_GAMEPAD_DPAD_UP) != 0;
            case GAMEPAD_BUTTON_LEFT_FACE_RIGHT: return (pad.wButtons & XINPUT_GAMEPAD_DPAD_RIGHT) != 0;
            case GAMEPAD_BUTTON_LEFT_FACE_DOWN: return (pad.wButtons & XINPUT_GAMEPAD_DPAD_DOWN) != 0;
            case GAMEPAD_BUTTON_LEFT_FACE_LEFT: return (pad.wButtons & XINPUT_GAMEPAD_DPAD_LEFT) != 0;
            case GAMEPAD_BUTTON_RIGHT_FACE_DOWN: return (pad.wButtons & XINPUT_GAMEPAD_A) != 0;
            case GAMEPAD_BUTTON_RIGHT_FACE_RIGHT: return (pad.wButtons & XINPUT_GAMEPAD_B) != 0;
            case GAMEPAD_BUTTON_RIGHT_FACE_LEFT: return (pad.wButtons & XINPUT_GAMEPAD_X) != 0;
            case GAMEPAD_BUTTON_RIGHT_FACE_UP: return (pad.wButtons & XINPUT_GAMEPAD_Y) != 0;
            case GAMEPAD_BUTTON_LEFT_TRIGGER_1: return (pad.wButtons & XINPUT_GAMEPAD_LEFT_SHOULDER) != 0;
            case GAMEPAD_BUTTON_RIGHT_TRIGGER_1: return (pad.wButtons & XINPUT_GAMEPAD_RIGHT_SHOULDER) != 0;
            case GAMEPAD_BUTTON_LEFT_TRIGGER_2: return pad.bLeftTrigger > XINPUT_GAMEPAD_TRIGGER_THRESHOLD;
            case GAMEPAD_BUTTON_RIGHT_TRIGGER_2: return pad.bRightTrigger > XINPUT_GAMEPAD_TRIGGER_THRESHOLD;
            case GAMEPAD_BUTTON_MIDDLE_LEFT: return (pad.wButtons & XINPUT_GAMEPAD_BACK) != 0;
            case GAMEPAD_BUTTON_MIDDLE_RIGHT: return (pad.wButtons & XINPUT_GAMEPAD_START) != 0;
            case GAMEPAD_BUTTON_LEFT_THUMB: return (pad.wButtons & XINPUT_GAMEPAD_LEFT_THUMB) != 0;
            case GAMEPAD_BUTTON_RIGHT_THUMB: return (pad.wButtons & XINPUT_GAMEPAD_RIGHT_THUMB) != 0;
            default: return false;
            }
        }

        float stickAxis(SHORT value, int deadzone)
        {
            const int magnitude = std::abs(static_cast<int>(value));
            if (magnitude <= deadzone)
                return 0.0f;
            const float scaled = static_cast<float>(magnitude - deadzone) /
                                 static_cast<float>(32767 - deadzone);
            return std::copysign(std::min(1.0f, scaled), static_cast<float>(value));
        }
    }

    bool initialize(const char *title, uint32_t width, uint32_t height, bool hidden, bool fullscreen)
    {
        frontend.instance = GetModuleHandleW(nullptr);
        WNDCLASSEXW windowClass{sizeof(WNDCLASSEXW)};
        windowClass.style = CS_HREDRAW | CS_VREDRAW;
        windowClass.lpfnWndProc = windowProcedure;
        windowClass.hInstance = frontend.instance;
        windowClass.hCursor = LoadCursorW(nullptr, MAKEINTRESOURCEW(32512));
        windowClass.hbrBackground = reinterpret_cast<HBRUSH>(GetStockObject(BLACK_BRUSH));
        windowClass.lpszClassName = kWindowClass;
        if (!RegisterClassExW(&windowClass) && GetLastError() != ERROR_CLASS_ALREADY_EXISTS)
            return false;

        const DWORD style = WS_OVERLAPPEDWINDOW | WS_CLIPCHILDREN;
        RECT client{0, 0, static_cast<LONG>(std::max(1u, width)), static_cast<LONG>(std::max(1u, height))};
        AdjustWindowRect(&client, style, FALSE);
        std::wstring wideTitle;
        if (title && *title)
        {
            const int needed = MultiByteToWideChar(CP_UTF8, 0, title, -1, nullptr, 0);
            if (needed > 0)
            {
                wideTitle.resize(static_cast<size_t>(needed));
                MultiByteToWideChar(CP_UTF8, 0, title, -1, wideTitle.data(), needed);
                wideTitle.pop_back();
            }
        }
        if (wideTitle.empty())
            wideTitle = L"Hot Shots Remastered";

        frontend.window = CreateWindowExW(0, kWindowClass, wideTitle.c_str(), style,
                                          CW_USEDEFAULT, CW_USEDEFAULT,
                                          client.right - client.left, client.bottom - client.top,
                                          nullptr, nullptr, frontend.instance, nullptr);
        if (!frontend.window)
            return false;
        frontend.isActive = true;
        frontend.closeRequested = false;
        frontend.clientWidth = std::max(1u, width);
        frontend.clientHeight = std::max(1u, height);
        frontend.windowedPlacement.length = sizeof(WINDOWPLACEMENT);
        frontend.windowedStyle = style;
        frontend.frameTimer = CreateWaitableTimerExW(nullptr, nullptr, 0x00000002u, TIMER_ALL_ACCESS);
        if (!frontend.frameTimer)
            frontend.frameTimer = CreateWaitableTimerW(nullptr, FALSE, nullptr);
        loadXInput();
        ShowWindow(frontend.window, hidden ? SW_HIDE : SW_SHOW);
        UpdateWindow(frontend.window);
        if (fullscreen)
            toggleFullscreen();
        frontend.nextFrame = Clock::now();
        return true;
    }

    void shutdown()
    {
        if (frontend.window)
            DestroyWindow(frontend.window);
        frontend.window = nullptr;
        if (frontend.frameTimer)
            CloseHandle(frontend.frameTimer);
        frontend.frameTimer = nullptr;
        if (frontend.xinput)
            FreeLibrary(frontend.xinput);
        frontend.xinput = nullptr;
        frontend.getXInputState = nullptr;
        frontend.gamepadConnected.fill(false);
        frontend.isActive = false;
        frontend.closeRequested = false;
    }

    bool active() { return frontend.isActive; }
    bool shouldClose() { return frontend.closeRequested; }
    void *windowHandle() { return frontend.window; }
    uint32_t width() { return std::max(1u, frontend.clientWidth); }
    uint32_t height() { return std::max(1u, frontend.clientHeight); }

    void setTargetFps(uint32_t fps)
    {
        frontend.targetFps = std::max(1u, fps);
        frontend.nextFrame = Clock::now();
    }

    void pollEvents()
    {
        pumpMessages(true);
        updateGamepads();
        RECT client{};
        if (frontend.window && GetClientRect(frontend.window, &client))
        {
            frontend.clientWidth = static_cast<uint32_t>(std::max<LONG>(1, client.right - client.left));
            frontend.clientHeight = static_cast<uint32_t>(std::max<LONG>(1, client.bottom - client.top));
        }
    }

    void waitUntilNextFrame()
    {
        if (frontend.targetFps == 0)
            return;
        const auto interval = std::chrono::duration_cast<Clock::duration>(
            std::chrono::duration<double>(1.0 / static_cast<double>(frontend.targetFps)));
        const auto frameEnd = Clock::now();
        frontend.nextFrame += interval;
        if (frontend.nextFrame < frameEnd)
            frontend.nextFrame = frameEnd;

        while (!frontend.closeRequested)
        {
            const auto now = Clock::now();
            if (now >= frontend.nextFrame)
                break;
            const auto remaining = frontend.nextFrame - now;
            const auto due100ns = -std::max<int64_t>(1, std::chrono::duration_cast<std::chrono::nanoseconds>(remaining).count() / 100);
            LARGE_INTEGER due{};
            due.QuadPart = due100ns;
            if (frontend.frameTimer && SetWaitableTimer(frontend.frameTimer, &due, 0, nullptr, nullptr, FALSE))
                MsgWaitForMultipleObjectsEx(1, &frontend.frameTimer, INFINITE, QS_ALLINPUT, MWMO_INPUTAVAILABLE);
            else
                std::this_thread::sleep_for(remaining);
            pumpMessages(false);
        }

        const auto now = Clock::now();
        if (now - frontend.nextFrame > interval * 4)
            frontend.nextFrame = now;
    }

    void toggleFullscreen()
    {
        if (!frontend.window)
            return;
        if (!frontend.fullscreen)
        {
            frontend.windowedPlacement.length = sizeof(WINDOWPLACEMENT);
            GetWindowPlacement(frontend.window, &frontend.windowedPlacement);
            frontend.windowedStyle = static_cast<DWORD>(GetWindowLongPtrW(frontend.window, GWL_STYLE));
            MONITORINFO monitor{sizeof(MONITORINFO)};
            if (GetMonitorInfoW(MonitorFromWindow(frontend.window, MONITOR_DEFAULTTONEAREST), &monitor))
            {
                SetWindowLongPtrW(frontend.window, GWL_STYLE,
                                  frontend.windowedStyle & ~static_cast<DWORD>(WS_OVERLAPPEDWINDOW));
                SetWindowPos(frontend.window, HWND_TOP,
                             monitor.rcMonitor.left, monitor.rcMonitor.top,
                             monitor.rcMonitor.right - monitor.rcMonitor.left,
                             monitor.rcMonitor.bottom - monitor.rcMonitor.top,
                             SWP_NOOWNERZORDER | SWP_FRAMECHANGED);
            }
            frontend.fullscreen = true;
        }
        else
        {
            SetWindowLongPtrW(frontend.window, GWL_STYLE, frontend.windowedStyle);
            SetWindowPlacement(frontend.window, &frontend.windowedPlacement);
            SetWindowPos(frontend.window, nullptr, 0, 0, 0, 0,
                         SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOOWNERZORDER | SWP_FRAMECHANGED);
            frontend.fullscreen = false;
        }
    }

    bool keyDown(int raylibKey)
    {
        const int key = virtualKey(raylibKey);
        return key != 0 && GetForegroundWindow() == frontend.window &&
               (GetAsyncKeyState(key) & 0x8000) != 0;
    }

    bool keyPressed(int raylibKey)
    {
        const int key = virtualKey(raylibKey);
        return key > 0 && static_cast<size_t>(key) < frontend.pressed.size() && frontend.pressed[key];
    }

    bool gamepadAvailable(int gamepad)
    {
        if (gamepad < 0 || static_cast<size_t>(gamepad) >= frontend.gamepadConnected.size())
            return false;
        std::lock_guard<std::mutex> lock(frontend.gamepadMutex);
        return frontend.gamepadConnected[gamepad];
    }

    bool gamepadButtonDown(int gamepad, int raylibButton)
    {
        if (gamepad < 0 || static_cast<size_t>(gamepad) >= frontend.gamepadConnected.size())
            return false;
        std::lock_guard<std::mutex> lock(frontend.gamepadMutex);
        return frontend.gamepadConnected[gamepad] &&
               gamepadButton(frontend.gamepads[gamepad].Gamepad, raylibButton);
    }

    float gamepadAxisMovement(int gamepad, int axis)
    {
        if (gamepad < 0 || static_cast<size_t>(gamepad) >= frontend.gamepadConnected.size())
            return 0.0f;
        std::lock_guard<std::mutex> lock(frontend.gamepadMutex);
        if (!frontend.gamepadConnected[gamepad])
            return 0.0f;
        const XINPUT_GAMEPAD &pad = frontend.gamepads[gamepad].Gamepad;
        switch (axis)
        {
        case GAMEPAD_AXIS_LEFT_X: return stickAxis(pad.sThumbLX, XINPUT_GAMEPAD_LEFT_THUMB_DEADZONE);
        case GAMEPAD_AXIS_LEFT_Y: return -stickAxis(pad.sThumbLY, XINPUT_GAMEPAD_LEFT_THUMB_DEADZONE);
        case GAMEPAD_AXIS_RIGHT_X: return stickAxis(pad.sThumbRX, XINPUT_GAMEPAD_RIGHT_THUMB_DEADZONE);
        case GAMEPAD_AXIS_RIGHT_Y: return -stickAxis(pad.sThumbRY, XINPUT_GAMEPAD_RIGHT_THUMB_DEADZONE);
            case GAMEPAD_AXIS_LEFT_TRIGGER: return 1.0f - static_cast<float>(pad.bLeftTrigger) / 127.5f;
            case GAMEPAD_AXIS_RIGHT_TRIGGER: return 1.0f - static_cast<float>(pad.bRightTrigger) / 127.5f;
        default: return 0.0f;
        }
    }
}
