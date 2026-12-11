"""Native adapters for verified SDK entry points, emitted into the staged dispatch.

Each hook group is installed by the dispatch code that owns its address range:
boot hooks once at startup, SYSTEM hooks on every SYSTEM activation (activation
clears that range), and MOVIE hooks on every MOVIE activation.
"""
from pathlib import Path

BEGIN = '// HOTSHOTS_NATIVE_MOVIE_BEGIN\n'
END = '// HOTSHOTS_NATIVE_MOVIE_END\n'
ANCHOR = 'static void finish_overlay('

COMMON = '''#include <cstdlib>
#include <cstring>
#include <unordered_set>
#include "ps2_syscalls.h"
namespace ps2_syscalls {
void SifStopModule(uint8_t*, R5900Context*, PS2Runtime*);
}
namespace ps2_stubs {
void sceSifFreeIopHeap(uint8_t*, R5900Context*, PS2Runtime*);
void sceSifFreeSysMemory(uint8_t*, R5900Context*, PS2Runtime*);
}
template<PS2Runtime::RecompiledFunction Function>
static void native_movie_call(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) {
    ctx->pc = GPR_U32(ctx, 31);
    Function(rdram, ctx, runtime);
}
static std::unordered_set<int32_t> hostStoppedModules;
static void native_stop_module(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) {
    const int32_t moduleId = GPR_S32(ctx, 4);
    native_movie_call<ps2_syscalls::SifStopModule>(rdram, ctx, runtime);
    if (GPR_S32(ctx, 2) >= 0)
        hostStoppedModules.insert(moduleId);
}
static void native_unload_module(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) {
    const int32_t moduleId = GPR_S32(ctx, 4);
    if (hostStoppedModules.erase(moduleId) != 0u) {
        // IopEmulator::stopModule already removes owned threads, RPC servers,
        // imports and the module image. A following SDK unload completes here.
        std::cerr << "[hotshots] unload completed for host-stopped module " << moduleId << std::endl;
        SET_GPR_S32(ctx, 2, 0);
        ctx->pc = GPR_U32(ctx, 31);
        return;
    }
    FUN_0010cbf8_0x10cbf8(rdram, ctx, runtime);
}
static void install_native_boot_hooks() {
    // The retail SDK otherwise binds LOADFILE (0x80000006) just to stop a
    // module. The host service stops the loaded IOP module and writes its result.
    g_ps2RecompiledFunctionTable[(0x10C9F0u-0x100000u)/4] = native_stop_module;
    g_ps2RecompiledFunctionTable[(0x10CBF8u-0x100000u)/4] = native_unload_module;
    // sceSifFreeSysMemory (0x10C248) and its wrapper sceSifFreeIopHeap (0x10C2C0) were left as
    // guest RPCs while sceSifAllocIopHeap/AllocSysMemory are native, so no IOP block was ever
    // returned. After the intro movie the SYSTEM loader's 64 KB sceSifAllocIopHeap then failed
    // and the game spun in its "Can't alloc heap" loop (0x23FEC0).
    g_ps2RecompiledFunctionTable[(0x10C248u-0x100000u)/4] = native_movie_call<ps2_stubs::sceSifFreeSysMemory>;
    g_ps2RecompiledFunctionTable[(0x10C2C0u-0x100000u)/4] = native_movie_call<ps2_stubs::sceSifFreeIopHeap>;
}
static void trace_menu_frame(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) {
    static unsigned traces = 0;
    if (traces++ < 16u)
        std::cerr << "[hotshots:menu-frame] update=" << GPR_U32(ctx, 4)
                  << " draw=" << GPR_U32(ctx, 5) << " frame=" << READ32(0x4F9B90u)
                  << " sema=" << READ32(0x32A118u) << " ra=0x" << std::hex << GPR_U32(ctx, 31)
                  << std::dec << std::endl;
    system_FUN_0022dc60_0x22dc60(rdram, ctx, runtime);
}
// SYSTEM pad manager entry points. 0x230938 is the game's packet-read wrapper, not the libpad
// status struct API: its IOP packet stores the 16-bit active-low button word high byte first.
// The host exposes one DualShock 2 at port 0, slot 0. Opening another slot
// does not connect a controller there.
static bool native_pad_open(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime, uint32_t port, uint32_t slot) {
    return port < 2u && slot < 4u && READ32(0x4F9DE0u + port * 0x70u + slot * 0x1Cu) != 0u;
}
static void native_pad_return(R5900Context* ctx, int32_t value) {
    static const bool trace = std::getenv("HOTSHOTS_TRACE_PAD") != nullptr;
    static unsigned traced = 0;
    if (trace && (traced++ < 24u || traced % 600u == 0u))
        std::cerr << "[hotshots:pad] fn=0x" << std::hex << ctx->pc << " port=" << GPR_U32(ctx, 4) << " slot=" << GPR_U32(ctx, 5)
                  << " ra=0x" << GPR_U32(ctx, 31) << std::dec << " result=" << value << " calls=" << traced << std::endl;
    SET_GPR_S32(ctx, 2, value);
    ctx->pc = GPR_U32(ctx, 31);
}
static bool native_pad_connected(uint32_t port, uint32_t slot) {
    return port == 0u && slot == 0u;
}
static void seed_test_wallet_in_menu(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime, uint64_t tick) {
    // Explicit test-fixture only: seed the live points word once, without editing save data.
    static const char* walletText = std::getenv("HOTSHOTS_TEST_WALLET");
    static const char* tickText = std::getenv("HOTSHOTS_TEST_WALLET_TICK");
    static const bool configured = walletText && *walletText && tickText && *tickText;
    static const uint64_t applyAt = tickText ? std::strtoull(tickText, nullptr, 0) : 0u;
    static const uint32_t points = walletText
        ? static_cast<uint32_t>(std::strtoul(walletText, nullptr, 0)) : 0u;
    static bool applied = false;
    if (!configured || applied || tick < applyAt || READ32(0x004F9BA8u) != 0u)
        return;
    const uint32_t previous = READ32(0x51BED0u);
    WRITE32(0x51BED0u, points);
    applied = true;
    std::cerr << "[hotshots:test-wallet] tick=" << tick
              << " overlay=MENU previous=" << previous
              << " points=" << points << std::endl;
}
static void seed_test_coupons_in_menu(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime, uint64_t tick) {
    // Explicit test-fixture only: seed the live Pinch-Hit count without editing save data.
    static const char* countText = std::getenv("HOTSHOTS_TEST_COUPONS");
    static const char* tickText = std::getenv("HOTSHOTS_TEST_COUPONS_TICK");
    static const bool configured = countText && *countText && tickText && *tickText;
    static const uint64_t applyAt = tickText ? std::strtoull(tickText, nullptr, 0) : 0u;
    static const uint32_t count = countText
        ? static_cast<uint32_t>(std::strtoul(countText, nullptr, 0)) : 0u;
    static bool applied = false;
    if (!configured || count > 99u || applied || tick < applyAt || READ32(0x004F9BA8u) != 0u)
        return;
    const uint8_t previous = READ8(0x51BF0Fu);
    WRITE8(0x51BF0Fu, static_cast<uint8_t>(count));
    applied = true;
    std::cerr << "[hotshots:test-coupons] tick=" << tick
              << " overlay=MENU previous=" << static_cast<unsigned>(previous)
              << " count=" << count << std::endl;
}
static void native_pad_read(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) {
    const uint32_t port = GPR_U32(ctx, 4), slot = GPR_U32(ctx, 5), data = GPR_U32(ctx, 6);
    uint8_t pad[32];
    if (!native_pad_open(rdram, ctx, runtime, port, slot) || !native_pad_connected(port, slot) ||
        !runtime->padBackend().readState(0, static_cast<int>(slot), pad, sizeof(pad)))
        return native_pad_return(ctx, 0);
    const uint64_t tick = ps2_syscalls::GetCurrentVSyncTick(runtime);
    seed_test_wallet_in_menu(rdram, ctx, runtime, tick);
    seed_test_coupons_in_menu(rdram, ctx, runtime, tick);
    static const char* tickScript = std::getenv("HOTSHOTS_INPUT_TICKS");
    uint16_t scriptMask = 0xFFFFu;
    if (tickScript && *tickScript) {
        scriptMask = PSPadBackend::scriptedButtons(tickScript, static_cast<double>(tick), 8.0);
        const uint16_t buttons = uint16_t(pad[2] | (uint16_t(pad[3]) << 8u)) & scriptMask;
        pad[2] = static_cast<uint8_t>(buttons);
        pad[3] = static_cast<uint8_t>(buttons >> 8u);
        PSPadBackend::fillPressure(pad, buttons);
    }
    // PSPadBackend returns padButtonStatus layout (u16 btns, EE little-endian); the game's
    // wrapper buffer mirrors the raw IOP packet, whose button word is high byte first.
    const uint8_t buttonLowByte = pad[2];
    pad[2] = pad[3];
    pad[3] = buttonLowByte;
    static const bool tracePadTicks = std::getenv("HOTSHOTS_TRACE_PAD_TICKS") != nullptr;
    static uint64_t lastTracedPadTick = 0;
    if (tracePadTicks && tick >= 4800u && tick <= 7000u && tick != lastTracedPadTick) {
        const uint16_t activeLow = (uint16_t(pad[2]) << 8u) | uint16_t(pad[3]);
        std::cerr << "[hotshots:pad-tick] tick=" << std::dec << tick
                  << " frame=" << READ32(0x4F9B90u)
                  << " scriptMask=0x" << std::hex << scriptMask
                  << " activeLow=0x" << activeLow << std::dec << std::endl;
        lastTracedPadTick = tick;
    }
    static const bool trace = std::getenv("HOTSHOTS_TRACE_PAD") != nullptr;
    if (trace) {
        static uint32_t previousButtons = 0xFFFFu;
        const uint32_t buttons = (uint32_t(pad[2]) << 8u) | uint32_t(pad[3]);
        if (buttons != previousButtons) {
            std::cerr << "[hotshots:pad-buttons] tick=" << std::dec << tick
                      << " frame=" << READ32(0x4F9B90u)
                      << " activeLow=0x" << std::hex << buttons << std::dec << std::endl;
            previousButtons = buttons;
        }
    }
    for (uint32_t i = 0; i < sizeof(pad); ++i)
        WRITE8(data + i, pad[i]);
    native_pad_return(ctx, static_cast<int32_t>(sizeof(pad)));
}
static void native_pad_get_state(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) {
    const uint32_t port = GPR_U32(ctx, 4), slot = GPR_U32(ctx, 5);
    if (!native_pad_open(rdram, ctx, runtime, port, slot))
        return native_pad_return(ctx, 99);
    native_pad_return(ctx, native_pad_connected(port, slot) ? 6 : 0);
}
static void native_pad_get_req_state(uint8_t*, R5900Context* ctx, PS2Runtime*) {
    native_pad_return(ctx, 0);
}
static bool native_pad_host_port(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) {
    const uint32_t port = GPR_U32(ctx, 4), slot = GPR_U32(ctx, 5);
    return native_pad_connected(port, slot) && native_pad_open(rdram, ctx, runtime, port, slot);
}
// scePadInfoMode (0x230DD8): the host pad is a DualShock 2 (ID 7) whose mode table is {digital 4, analog 7}.
static void native_pad_info_mode(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) {
    if (!native_pad_host_port(rdram, ctx, runtime))
        return native_pad_return(ctx, 0);
    const int32_t term = GPR_S32(ctx, 6), offset = GPR_S32(ctx, 7);
    int32_t value = 0;
    if (term == 1 || term == 2)
        value = 7;
    else if (term == 3)
        value = 1;
    else if (term == 4)
        value = offset == -1 ? 2 : (offset == 0 ? 4 : (offset == 1 ? 7 : 0));
    native_pad_return(ctx, value);
}
// scePadSetMainMode (0x230F10), scePadInfoPressMode (0x2312C8), scePadEnterPressMode (0x231328): accepted at once.
static void native_pad_accept(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) {
    native_pad_return(ctx, native_pad_host_port(rdram, ctx, runtime) ? 1 : 0);
}
// scePadSetActAlign (0x231090) and scePadSetActDirect (0x230FC8): vibration goes to the host controller.
static void native_pad_act(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime, bool align) {
    uint8_t bytes[6];
    for (uint32_t i = 0; i < 6u; ++i)
        bytes[i] = READ8(GPR_U32(ctx, 6) + i);
    if (align)
        runtime->padBackend().setActuatorAlign(GPR_S32(ctx, 4), bytes);
    else
        runtime->padBackend().setActuators(GPR_S32(ctx, 4), bytes);
    native_pad_return(ctx, native_pad_host_port(rdram, ctx, runtime) ? 1 : 0);
}
static void native_pad_set_act_align(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) { native_pad_act(rdram, ctx, runtime, true); }
static void native_pad_set_act_direct(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) { native_pad_act(rdram, ctx, runtime, false); }
static void install_native_system_hooks() {
    if (std::getenv("HOTSHOTS_DIAGNOSTICS"))
        g_ps2RecompiledFunctionTable[(0x22DC60u-0x100000u)/4] = trace_menu_frame;
    g_ps2RecompiledFunctionTable[(0x230938u-0x100000u)/4] = native_pad_read;
    g_ps2RecompiledFunctionTable[(0x2309B0u-0x100000u)/4] = native_pad_get_state;
    g_ps2RecompiledFunctionTable[(0x230B18u-0x100000u)/4] = native_pad_get_req_state;
    g_ps2RecompiledFunctionTable[(0x230DD8u-0x100000u)/4] = native_pad_info_mode;
    g_ps2RecompiledFunctionTable[(0x230F10u-0x100000u)/4] = native_pad_accept;
    g_ps2RecompiledFunctionTable[(0x2312C8u-0x100000u)/4] = native_pad_accept;
    g_ps2RecompiledFunctionTable[(0x231328u-0x100000u)/4] = native_pad_accept;
    g_ps2RecompiledFunctionTable[(0x231090u-0x100000u)/4] = native_pad_set_act_align;
    g_ps2RecompiledFunctionTable[(0x230FC8u-0x100000u)/4] = native_pad_set_act_direct;
}
'''

MOVIE = '''namespace ps2_stubs {
void sceMpegDemuxPssRing(uint8_t*, R5900Context*, PS2Runtime*);
void sceMpegGetPictureRAW8(uint8_t*, R5900Context*, PS2Runtime*);
void sceMpegIsEnd(uint8_t*, R5900Context*, PS2Runtime*);
void sceMpegAddStrCallback(uint8_t*, R5900Context*, PS2Runtime*);
}
static void native_movie_stream_callback(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) {
    // FFmpeg consumes video directly; preserve audio delivery to the guest sound path.
    if (GPR_U32(ctx, 5) != 0u) {
        const R5900Context saved = *ctx;
        ps2_stubs::sceMpegAddStrCallback(rdram, ctx, runtime);
        *ctx = saved;
    }
    movie_FUN_00546f30_0x546f30(rdram, ctx, runtime);
}
static void native_movie_vblank(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) {
    static unsigned traces = 0;
    if (std::getenv("HOTSHOTS_DIAGNOSTICS") && READ32(0x551F80u) && traces++ < 12u)
    {
        const auto& gs = runtime->memory().gs();
        std::cerr << "[hotshots:movie-vblank] active=" << READ32(0x551F80u)
                  << " count=" << READ32(0x551F88u) << " busy=" << READ32(0x551FA0u)
                  << " csr=0x" << std::hex << gs.csr.load() << " imr=0x" << gs.imr << std::dec << std::endl;
    }
    movie_FUN_0054a9d0_0x54a9d0(rdram, ctx, runtime);
}
static void development_skip_movie(uint8_t*, R5900Context* ctx, PS2Runtime*) {
    // SYSTEM calls the complete player at 0x54D110 and ignores its return.
    // Bypass before its allocations, audio setup, thread and IRQ registration.
    std::cerr << "[hotshots] development movie skip at player entry 0x54d110" << std::endl;
    SET_GPR_S32(ctx, 2, 0);
    ctx->pc = GPR_U32(ctx, 31);
}
static void install_native_movie() {
    const char* skipMovies = std::getenv("HOTSHOTS_SKIP_MOVIES");
    if (skipMovies && std::strcmp(skipMovies, "1") == 0)
        g_ps2RecompiledFunctionTable[(0x54D110u-0x100000u)/4] = development_skip_movie;
    const char* enabled = std::getenv("HOTSHOTS_NATIVE_MPEG");
    if (enabled && std::strcmp(enabled, "0") == 0) return;
    g_ps2RecompiledFunctionTable[(0x546B30u-0x100000u)/4] = native_movie_call<ps2_stubs::sceMpegDemuxPssRing>;
    g_ps2RecompiledFunctionTable[(0x542980u-0x100000u)/4] = native_movie_call<ps2_stubs::sceMpegGetPictureRAW8>;
    g_ps2RecompiledFunctionTable[(0x542A58u-0x100000u)/4] = native_movie_call<ps2_stubs::sceMpegIsEnd>;
    g_ps2RecompiledFunctionTable[(0x546F30u-0x100000u)/4] = native_movie_stream_callback;
    g_ps2RecompiledFunctionTable[(0x54A9D0u-0x100000u)/4] = native_movie_vblank;
    std::cerr << "[hotshots] native MPEG demux and RAW8 decoder installed" << std::endl;
}
'''


def adapter(has_movie):
    return BEGIN + COMMON + (MOVIE if has_movie else '') + END


def install(text, has_movie=None):
    """Insert (or refresh) the adapter block ahead of finish_overlay.

    The staged dispatch calls install_native_boot_hooks(), install_native_system_hooks()
    and, when MOVIE is staged, install_native_movie() from its own install points.
    """
    if has_movie is None:
        has_movie = 'static void install_movie()' in text
    if BEGIN in text:
        start = text.index(BEGIN)
        end = text.index(END, start) + len(END)
        text = text[:start] + text[end:]
    if ANCHOR not in text:
        raise ValueError('Dispatch file has no finish_overlay definition')
    return text.replace(ANCHOR, adapter(has_movie) + ANCHOR, 1)


if __name__ == '__main__':
    import sys
    path = Path(sys.argv[1])
    old = path.read_text(encoding='utf-8')
    new = install(old)
    if new != old:
        path.write_text(new, encoding='utf-8')
