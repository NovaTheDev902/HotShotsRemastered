"""Combine separately translated boot/overlay units and install overlay dispatch hooks."""
import argparse
from pathlib import Path
import re
import shutil
from upgrade_signed_branches import upgrade as upgrade_signed_branches
from install_native_movie import install as install_native_movie

OPTIONAL_TAGS = (['game', 'menu', 'movie', 'offmn', 'onmn', 'menu_callbacks', 'boot_callbacks'] +
                 [name+'_init' for name in ['system', 'game', 'menu', 'movie', 'offmn', 'onmn']])
MEMORY_CARD_TEXT_SOURCE = 'system_FUN_002dfea0_0x2dfea0.cpp'
FRUSTUM_SOURCE = 'system_FUN_0023ebf0_0x23ebf0.cpp'
GEOMETRY_TRANSFORM_SOURCE = 'system_FUN_002694b0_0x2694b0.cpp'
OFFMN_CALLBACK_GAP_SOURCE = 'offmn_FUN_0059bac0_0x59bac0.cpp'
OFFMN_SELECTOR_GAP_SOURCE = 'offmn_FUN_0059cb30_0x59cb30.cpp'
GAME_INITIALIZER_HOST_SOURCE = 'game_FUN_00686f80_0x686f80.cpp'
GAME_CALLBACK_56C2F0_HOST_SOURCE = 'game_FUN_0056c290_0x56c290.cpp'
GAME_CALLBACK_56C410_HOST_SOURCE = 'game_FUN_0056c3a0_0x56c3a0.cpp'
GAME_CALLBACK_56E4E0_HOST_SOURCE = 'game_FUN_0056e500_0x56e500.cpp'
GAME_CALLBACK_6042A0_HOST_SOURCE = 'game_FUN_006042b0_0x6042b0.cpp'
GAME_CALLBACK_5CE720_HOST_SOURCE = 'game_FUN_005ce740_0x5ce740.cpp'
GAME_CALLBACK_5FC730_HOST_SOURCE = 'game_FUN_005fc750_0x5fc750.cpp'
GAME_CALLBACK_5EF5D0_HOST_SOURCE = 'game_FUN_005ef880_0x5ef880.cpp'
BOOT_CALLBACK_144910_HOST_SOURCE = 'FUN_00144930_0x144930.cpp'
BOOT_CALLBACK_13C500_HOST_SOURCE = 'FUN_0013c440_0x13c440.cpp'
GAME_CALLBACK_65E510_HOST_SOURCE = 'game_FUN_0065e4b0_0x65e4b0.cpp'
GAME_CALLBACK_540ED0_HOST_SOURCE = 'game_FUN_00540e20_0x540e20.cpp'
GAME_CALLBACK_5930F0_HOST_SOURCE = 'game_FUN_00593090_0x593090.cpp'
GAME_CALLBACK_6028F0_HOST_SOURCE = 'game_FUN_00602870_0x602870.cpp'


def write_changed(path, text):
    if not path.exists() or path.read_text(encoding='utf-8') != text:
        path.write_text(text, encoding='utf-8')


_VU0_MAX = '3.4028234663852886e+38f'
_VU0_Q_PATCHES = (
    # VSQRT: Q = sqrt(|ft|); the old translation clamped negative input to 0.
    ('ctx->vu0_q = sqrtf(std::max(0.0f, ft));', 'ctx->vu0_q = sqrtf(fabsf(ft));'),
    # VDIV: a zero divisor gives +-MAX (sign of fs xor ft), never 0.
    ('ctx->vu0_q = (ft != 0.0f) ? (fs / ft) : 0.0f;',
     '{ float q_ = (ft != 0.0f) ? (fs / ft) : (std::signbit(fs) != std::signbit(ft) ? -' + _VU0_MAX + ' : ' + _VU0_MAX + '); '
     'if (q_ > ' + _VU0_MAX + ') q_ = ' + _VU0_MAX + '; else if (q_ < -' + _VU0_MAX + ') q_ = -' + _VU0_MAX + '; ctx->vu0_q = q_; }'),
)


_VU0_Q_KNOWN = {'sqrtf(fabsf(ft))', 'q_'}


def patch_vu0_semantics(text):
    """Correct VU0 macro instructions emitted by older translators."""
    for old, new in _VU0_Q_PATCHES:
        text = text.replace(old, new)
    text = re.sub(
        r'uint16_t instr_index = ctx->vi\[\d+\] & 0x1FF;(?=\s*uint32_t target_byte_addr = \(uint32_t\)instr_index << 3;\s*ctx->vu0_pc = target_byte_addr;\s*runtime->vu0StartMicroProgram)',
        'uint16_t instr_index = ctx->vu0_cmsar0 & 0x1FF;',
        text,
    )
    # Anything else writing Q is a form this patch does not know (for example the
    # old VRSQRT, which ignored fs): retranslate with the patched recompiler.
    unknown = set(re.findall(r'ctx->vu0_q = ([^;]*);', text)) - _VU0_Q_KNOWN
    if unknown:
        raise ValueError('Unrecognized VU0 Q translation: ' + '; '.join(sorted(unknown)))
    return text


_WIDESCREEN_HELPER = '''#include <cstdio>
#include <cstdlib>
#include <cstring>
// Horizontal widening of the camera frustum relative to the game's 4:3 picture.
// Follows HOTSHOTS_ASPECT (the presentation aspect); 4:3 or unset leaves the game unchanged.
static float hotshots_frustum_widen() {
    static const float widen = [] {
        float w = 0.0f, h = 0.0f;
        const char* text = std::getenv("HOTSHOTS_ASPECT");
        if (text && std::sscanf(text, "%f:%f", &w, &h) == 2 && w > 0.0f && h > 0.0f)
            return (w / h) / (4.0f / 3.0f);
        return 1.0f;
    }();
    return widen;
}
static uint32_t hotshots_frustum_height_bits() {
    const float ratio = 0.75f / hotshots_frustum_widen();
    uint32_t bits; std::memcpy(&bits, &ratio, sizeof(bits));
    return bits;
}

'''


def patch_widescreen_frustum(text):
    """Widen the camera frustum (0x23EBF0) for display aspects beyond 4:3.

    The routine derives the horizontal half-extent from tan(fov/2) at camera+0x54 and the
    vertical one as 0.75 of it; the projection, clip and cull planes all follow from those.
    Scaling the tangent by k and the 0.75 by 1/k keeps the vertical view and adds width.
    """
    if 'hotshots_frustum_widen' in text:
        return text
    height = ('    // 0x23ebf4: 0x3c033f40  lui         $v1, 0x3F40\n'
              '    ctx->pc = 0x23ebf4u;\n'
              '    SET_GPR_S32(ctx, 3, (int32_t)((uint32_t)16192 << 16));\n')
    if text.count(height) != 1:
        raise ValueError('Could not apply widescreen patch: 0.75 height ratio at 0x23ebf4 not found')
    text = text.replace(height, height.replace('SET_GPR_S32(ctx, 3, (int32_t)((uint32_t)16192 << 16));',
                                               'SET_GPR_S32(ctx, 3, (int32_t)hotshots_frustum_height_bits());'))
    for address, register in (('23ec18', 3), ('23ec54', 6)):
        load = re.compile(rf'(    // 0x{address}: 0xc48[36]0054  lwc1[^\n]*\n    ctx->pc = 0x{address}u;\n'
                          rf'    \{{[^\n]*ctx->f\[{register}\] = f; \}}\n)')
        text, count = load.subn(lambda m: m.group(1) + f'    ctx->f[{register}] *= hotshots_frustum_widen();\n', text)
        if count != 1:
            raise ValueError(f'Could not apply widescreen patch: tangent load at 0x{address} not found')
    marker = '// Function: system_FUN_0023ebf0'
    if text.count(marker) != 1:
        raise ValueError('Could not apply widescreen patch: function header not found')
    return text.replace(marker, _WIDESCREEN_HELPER + marker)


def patch_memory_card_text_scale(text):
    """Scale the memory-card overlay to the guest's 640-pixel text baseline."""
    for address in ('2dfed0', '2dffc8'):
        original = re.compile(
            rf'    // 0x{address}: 0x3c044130[^\n]*\n'
            rf'    ctx->pc = 0x{address}u;\n'
            r'    SET_GPR_S32\(ctx, 4, \(int32_t\)\(\(uint32_t\)16688 << 16\)\);'
        )
        patched = (
            f'    // Port fix: normalize the viewport width to the guest 640-pixel baseline.\n'
            f'    // 0x{address}: patched from lui $a0, 0x4130 (11.0) to 0x4420 (640.0)\n'
            f'    ctx->pc = 0x{address}u;\n'
            '    SET_GPR_S32(ctx, 4, (int32_t)((uint32_t)17440 << 16));'
        )
        text, replacements = original.subn(patched, text, count=1)
        if replacements == 0:
            already_patched = (f'ctx->pc = 0x{address}u;\n'
                               '    SET_GPR_S32(ctx, 4, (int32_t)((uint32_t)17440 << 16));')
            if already_patched not in text:
                raise ValueError(f'Could not apply memory-card text scale patch at 0x{address}')
    return text


def patch_empty_geometry_transform(text):
    """Skip the transform's do-while loops when the source mesh has no items.

    The translated routine assumes a nonzero count. A zero count underflows on
    the first decrement and walks memory for billions of iterations. Empty mesh
    records have a null data pointer, so they should take the routine's existing
    shared cleanup path without transforming any entries.
    """
    marker_text = 'Port fix: skip an empty geometry list before its do-while loop.'
    if marker_text in text:
        return text
    guard = ('    // ' + marker_text + '\n'
             '    if (GPR_U32(ctx, 4) == 0u) {\n'
             '        ctx->pc = 0x2698FCu;\n'
             '        goto label_2698fc;\n'
             '    }\n')
    for label in ('269658', '2697c0'):
        marker = f'label_{label}:'
        if text.count(marker) != 1:
            raise ValueError(f'Could not guard the empty geometry loop at {label}')
        text = text.replace(marker, guard + marker)
    return text


def patch_offmn_callback_gap(text):
    """Recover the OFFMN callback entry at 0x59bb50 missing from Ghidra's function list.

    The OFFMN image contains a leaf callback at this address. It chooses a
    status code, follows two tail-jump stubs, and enters the still-loaded MENU
    helper at 0x544910. The original function map stopped at 0x59bb4c, so the
    indirect callback was rejected even though its bytes are present in OFFMN.
    """
    marker = 'Port fix: recover the OFFMN callback entry at 0x59bb50.'
    if marker in text:
        return text

    case_marker = '        case 0x59bb40u: goto label_59bb40;\n'
    if text.count(case_marker) != 1:
        raise ValueError('Could not add the OFFMN callback entry at 0x59bb50')
    text = text.replace(case_marker, case_marker +
                        '        case 0x59bb50u: goto label_59bb50;\n')

    end_marker = '    ctx->pc = 0x59BB4Cu;\n}\n'
    if text.count(end_marker) != 1:
        raise ValueError('Could not extend the OFFMN callback function body')
    recovered = '''    ctx->pc = 0x59BB4Cu;
label_59bb50:
    {
        // ''' + marker + '''
        ctx->pc = 0x59BB50u;
        const uint32_t object = GPR_U32(ctx, 4);
        const uint32_t state = READ8(ADD32(object, 0x54u));
        SET_GPR_ZE32(ctx, 3, state);
        SET_GPR_S32(ctx, 2, 7);

        // The branch delay slot doubles the state on both paths.
        ctx->pc = 0x59BB58u;
        SET_GPR_U32(ctx, 6, state * 2u);
        if (state == 7u)
        {
            ctx->pc = 0x59BB60u;
            SET_GPR_S32(ctx, 1, (int32_t)(0x52u << 16));
            ctx->pc = 0x59BB64u;
            const uint32_t option = READ8(0x51BC90u);
            ctx->pc = 0x59BB68u;
            const bool optionBelowEight = option < 8u;
            SET_GPR_S32(ctx, 2, optionBelowEight ? 1 : 0);
            ctx->pc = 0x59BB6Cu;
            SET_GPR_S32(ctx, 2, 2); // branch delay slot
            if (!optionBelowEight)
            {
                ctx->pc = 0x59BB74u;
                SET_GPR_S32(ctx, 6, 0x12);
                ctx->pc = 0x59BB78u;
                SET_GPR_S32(ctx, 2, 2);
            }
        }
        else
        {
            ctx->pc = 0x59BB78u;
            SET_GPR_S32(ctx, 2, 2);
        }

        // The next branch's delay slot computes the common helper argument.
        ctx->pc = 0x59BB7Cu;
        const uint32_t selector = GPR_U32(ctx, 6);
        SET_GPR_U32(ctx, 5, ADD32(selector, 0x1A0u));
        if (selector == 2u)
        {
            ctx->pc = 0x59BB84u;
            SET_GPR_S32(ctx, 2, READ32(ADD32(object, 0x1Cu)));
            ctx->pc = 0x59BB88u;
            SET_GPR_ZE32(ctx, 2, READ8(ADD32(GPR_U32(ctx, 2), 0x188u)));
            if (GPR_U32(ctx, 2) == 0u)
            {
                ctx->pc = 0x59BB94u;
                SET_GPR_S32(ctx, 5, 0x1CE);
            }
        }

        // Preserve the delay-slot loads in the 0x59ba50 and 0x59a5f0 stubs.
        ctx->pc = 0x59BA54u;
        SET_GPR_S32(ctx, 4, READ32(ADD32(object, 0x50u)));
        ctx->pc = 0x59A5F0u;
        SET_GPR_S32(ctx, 2, READ32(ADD32(GPR_U32(ctx, 4), 0x1Cu)));
        SET_GPR_S32(ctx, 4, READ32(ADD32(GPR_U32(ctx, 2), 0x5Cu)));

        // 0x59a5f8 jumps to the active MENU helper; its delay slot clears a2.
        ctx->pc = 0x59A5F8u;
        SET_GPR_U32(ctx, 6, 0u);
        (void)runtime->dispatchGuestBranch(rdram, ctx, 0x544910u, 0x59A5F8u,
                                           0x59A600u, PS2Runtime::GuestBranchKind::DirectJump, "J");
        return;
    }
}
'''
    return text.replace(end_marker, recovered)


def patch_offmn_return_gap(text):
    """Recover OFFMN's one-instruction return thunk at 0x5a2680."""
    marker = 'Port fix: map the OFFMN return thunk at 0x5a2680.'
    if marker in text:
        return text

    case_marker = '        case 0x59bb50u: goto label_59bb50;\n'
    if text.count(case_marker) != 1:
        raise ValueError('Could not add the OFFMN return thunk at 0x5a2680')
    text = text.replace(case_marker, case_marker +
                        '        case 0x5a2680u: goto label_5a2680;\n')

    recovered = '''
label_5a2680:
    {
        // ''' + marker + '''
        ctx->pc = 0x5A2680u;
        const uint32_t jumpTarget = GPR_U32(ctx, 31);
        ctx->pc = 0x5A2684u;
        ctx->in_delay_slot = true;
        ctx->branch_pc = 0x5A2680u;
        // 0x5a2684 is the JR delay-slot NOP.
        ctx->in_delay_slot = false;
        ctx->pc = jumpTarget;
        #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
        (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x5A2680u, 0u, PS2Runtime::GuestBranchKind::Return, "JR $ra");
        return;
        #else
        return;
        #endif
    }
'''
    close = text.rfind('\n}')
    if close < 0:
        raise ValueError('Could not extend the OFFMN return-thunk function')
    return text[:close] + recovered + text[close:]


def patch_offmn_selector_gap(text):
    """Recover the OFFMN selector helper at 0x59cd70 missing from Ghidra's map."""
    marker = 'Port fix: recover the OFFMN selector helper at 0x59cd70.'
    if marker in text:
        return text

    case_marker = '        case 0x59cd1cu: goto label_59cd1c;\n'
    if text.count(case_marker) != 1:
        raise ValueError('Could not add the OFFMN selector helper at 0x59cd70')
    text = text.replace(case_marker, case_marker +
                        '        case 0x59cd70u: goto label_59cd70;\n')

    recovered = '''
label_59cd70:
    {
        // ''' + marker + '''
        const uint32_t object = GPR_U32(ctx, 4);
        const uint32_t selector = GPR_U32(ctx, 5);
        ctx->pc = 0x59CD70u;
        SET_GPR_S32(ctx, 7, READ32(ADD32(object, 0x88u)));
        ctx->pc = 0x59CD74u;
        SET_GPR_S32(ctx, 3, 10);
        ctx->pc = 0x59CD78u;
        SET_GPR_S32(ctx, 6, READ32(ADD32(object, 0xA8u)));
        ctx->pc = 0x59CD7Cu;
        SET_GPR_U32(ctx, 6, ADD32(GPR_U32(ctx, 6), GPR_U32(ctx, 7)));
        ctx->pc = 0x59CD80u;
        SET_GPR_ZE32(ctx, 6, READ8(GPR_U32(ctx, 6)));

        // The bne at 0x59cd84 always executes its delay-slot clear of v0.
        ctx->pc = 0x59CD88u;
        SET_GPR_U32(ctx, 2, 0u);
        if (GPR_U32(ctx, 6) == 10u)
        {
            ctx->pc = 0x59CD8Cu;
            SET_GPR_S32(ctx, 3, 1);
            if (selector == 1u)
            {
                ctx->pc = 0x59CDB4u;
                SET_GPR_S32(ctx, 2, READ32(ADD32(object, 0x98u)));
            }
            else if (selector == 0u)
            {
                ctx->pc = 0x59CDACu;
                SET_GPR_S32(ctx, 2, READ32(ADD32(object, 0x94u)));
            }
        }
        else
        {
            ctx->pc = 0x59CDB8u;
            SET_GPR_S32(ctx, 3, 1);
            if (selector == 1u)
            {
                ctx->pc = 0x59CDCCu;
                SET_GPR_S32(ctx, 2, READ32(ADD32(object, 0x8Cu)));
            }
            else if (selector == 0u)
            {
                // movz v0,a2,a1 in the branch delay slot at 0x59cdc8.
                SET_GPR_U32(ctx, 2, GPR_U32(ctx, 6));
            }
        }

        ctx->pc = 0x59CDD4u;
        const uint32_t jumpTarget = GPR_U32(ctx, 31);
        ctx->pc = 0x59CDD8u;
        ctx->in_delay_slot = true;
        ctx->branch_pc = 0x59CDD4u;
        // 0x59cdd8 is the JR delay-slot NOP.
        ctx->in_delay_slot = false;
        ctx->pc = jumpTarget;
        #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
        (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x59CDD4u, 0u, PS2Runtime::GuestBranchKind::Return, "JR $ra");
        return;
        #else
        return;
        #endif
    }
'''
    close = text.rfind('\n}')
    if close < 0:
        raise ValueError('Could not extend the OFFMN selector-helper function')
    return text[:close] + recovered + text[close:]


def game_initializer_gap_source():
    """Return the recovered GAME initializer omitted from the function map."""
    return r'''label_6cbb80:
    {
        // Port fix: recover GAME initializer at 0x6cbb80.
    ctx->pc = 0x6CBB80u;
    SET_GPR_S32(ctx, 29, (int32_t)ADD32(GPR_U32(ctx, 29), 0xFFFFFFF0u));
    ctx->pc = 0x6CBB88u;
    WRITE64(ADD32(GPR_U32(ctx, 29), 0u), GPR_U64(ctx, 31));

    ctx->pc = 0x6CBB90u; WRITE32(0x6CC79Cu, 0u);
    ctx->pc = 0x6CBB94u; SET_GPR_S32(ctx, 5, 0x130000);
    ctx->pc = 0x6CBB98u; SET_GPR_S32(ctx, 2, 0x3F000000);
    ctx->pc = 0x6CBB9Cu; WRITE32(0x6CC790u, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBBA4u; SET_GPR_S32(ctx, 7, 0x10);
    ctx->pc = 0x6CBBA8u; SET_GPR_S32(ctx, 3, 0x41200000);
    ctx->pc = 0x6CBBACu; WRITE32(0x6CC794u, GPR_U32(ctx, 3));
    ctx->pc = 0x6CBBB4u; SET_GPR_S32(ctx, 2, 0x3F800000);
    ctx->pc = 0x6CBBB8u; SET_GPR_S32(ctx, 4, 0x6CC7A0);
    ctx->pc = 0x6CBBBCu; WRITE32(0x6CC798u, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBBC4u; SET_GPR_S32(ctx, 5, 0x135660);
    ctx->pc = 0x6CBBC8u; SET_GPR_U32(ctx, 6, 0u);

    ctx->pc = 0x6CBBCCu; SET_GPR_U32(ctx, 31, 0x6CBBD4u);
    ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBBCCu;
    SET_GPR_U32(ctx, 8, GPR_U32(ctx, 7)); ctx->in_delay_slot = false;
    ctx->pc = 0x100CD0u;
    if (!runtime->dispatchGuestBranch(rdram, ctx, 0x100CD0u, 0x6CBBCCu, 0x6CBBD4u,
                                      PS2Runtime::GuestBranchKind::DirectCall, "JAL")) return;

    ctx->pc = 0x6CBBD4u; SET_GPR_S32(ctx, 4, 0x6D0000);
    ctx->pc = 0x6CBBD8u; SET_GPR_U32(ctx, 31, 0x6CBBE0u);
    ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBBD8u;
    SET_GPR_S32(ctx, 4, (int32_t)ADD32(GPR_U32(ctx, 4), 0xFFFFC910u)); ctx->in_delay_slot = false;
    ctx->pc = 0x23D620u;
    if (!runtime->dispatchGuestBranch(rdram, ctx, 0x23D620u, 0x6CBBD8u, 0x6CBBE0u,
                                      PS2Runtime::GuestBranchKind::DirectCall, "JAL")) return;

    ctx->pc = 0x6CBBE0u; SET_GPR_S32(ctx, 5, 0x240000);
    ctx->pc = 0x6CBBE4u; SET_GPR_S32(ctx, 6, 0x6D0000);
    ctx->pc = 0x6CBBE8u; SET_GPR_U32(ctx, 4, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBBECu; SET_GPR_S32(ctx, 5, (int32_t)ADD32(GPR_U32(ctx, 5), 0xFFFFD8D0u));
    ctx->pc = 0x6CBBF0u; SET_GPR_U32(ctx, 31, 0x6CBBF8u);
    ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBBF0u;
    SET_GPR_S32(ctx, 6, (int32_t)ADD32(GPR_U32(ctx, 6), 0xFFFFC8F8u)); ctx->in_delay_slot = false;
    ctx->pc = 0x101510u;
    if (!runtime->dispatchGuestBranch(rdram, ctx, 0x101510u, 0x6CBBF0u, 0x6CBBF8u,
                                      PS2Runtime::GuestBranchKind::DirectCall, "JAL")) return;

    ctx->pc = 0x6CBBF8u; SET_GPR_U64(ctx, 31, READ64(ADD32(GPR_U32(ctx, 29), 0u)));
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x6CBBFCu; ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBBFCu;
    SET_GPR_S32(ctx, 29, (int32_t)ADD32(GPR_U32(ctx, 29), 0x10u)); ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x6CBBFCu, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def game_secondary_initializer_gap_source():
    """Return the recovered GAME state-table constructor omitted from the map."""
    return r'''label_6cbc10:
    {
        // Port fix: recover GAME constructor at 0x6cbc10.
    ctx->pc = 0x6CBC10u; SET_GPR_S32(ctx, 29, (int32_t)ADD32(GPR_U32(ctx, 29), 0xFFFFFFE0u));
    ctx->pc = 0x6CBC14u; SET_GPR_S32(ctx, 4, 0x6D0000u);
    ctx->pc = 0x6CBC18u; WRITE64(ADD32(GPR_U32(ctx, 29), 0x10u), GPR_U64(ctx, 31));
    ctx->pc = 0x6CBC1Cu; SET_GPR_S32(ctx, 5, 0x570000u);
    ctx->pc = 0x6CBC20u; WRITE128(ADD32(GPR_U32(ctx, 29), 0u), GPR_VEC(ctx, 16));
    ctx->pc = 0x6CBC24u; SET_GPR_S32(ctx, 2, -1);
    ctx->pc = 0x6CBC28u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBC2Cu; SET_GPR_S32(ctx, 4, (int32_t)ADD32(GPR_U32(ctx, 4), 0xFFFFD610u));
    ctx->pc = 0x6CBC30u; WRITE32(0x6CD5E4u, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBC34u; SET_GPR_S32(ctx, 5, (int32_t)ADD32(GPR_U32(ctx, 5), 0xFFFFC050u));
    ctx->pc = 0x6CBC38u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBC3Cu; WRITE32(0x6CD5F4u, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBC40u; SET_GPR_U32(ctx, 6, 0u);
    ctx->pc = 0x6CBC44u; SET_GPR_S32(ctx, 7, 0x2Cu);
    ctx->pc = 0x6CBC48u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBC4Cu; SET_GPR_S32(ctx, 8, 2);
    ctx->pc = 0x6CBC50u; SET_GPR_U32(ctx, 31, 0x6CBC58u);
    ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBC50u;
    WRITE32(0x6CD604u, GPR_U32(ctx, 2)); ctx->in_delay_slot = false;
    ctx->pc = 0x100CD0u;
    if (!runtime->dispatchGuestBranch(rdram, ctx, 0x100CD0u, 0x6CBC50u, 0x6CBC58u,
                                      PS2Runtime::GuestBranchKind::DirectCall, "JAL")) return;

    ctx->pc = 0x6CBC58u; SET_GPR_S32(ctx, 2, -1);
    ctx->pc = 0x6CBC5Cu; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBC60u; WRITE32(0x6CD6A4u, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBC64u; SET_GPR_S32(ctx, 4, 0x6D0000u);
    ctx->pc = 0x6CBC68u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBC6Cu; SET_GPR_S32(ctx, 5, 0x570000u);
    ctx->pc = 0x6CBC70u; WRITE32(0x6CD6ACu, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBC74u; SET_GPR_S32(ctx, 4, (int32_t)ADD32(GPR_U32(ctx, 4), 0xFFFFD740u));
    ctx->pc = 0x6CBC78u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBC7Cu; SET_GPR_S32(ctx, 5, (int32_t)ADD32(GPR_U32(ctx, 5), 0xFFFFC030u));
    ctx->pc = 0x6CBC80u; WRITE32(0x6CD6C4u, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBC84u; SET_GPR_U32(ctx, 6, 0u);
    ctx->pc = 0x6CBC88u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBC8Cu; SET_GPR_S32(ctx, 7, 0xCu);
    ctx->pc = 0x6CBC90u; WRITE32(0x6CD6E4u, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBC94u; SET_GPR_S32(ctx, 8, 4);
    ctx->pc = 0x6CBC98u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBC9Cu; WRITE32(0x6CD6F4u, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBCA0u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBCA4u; WRITE32(0x6CD704u, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBCA8u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBCACu; WRITE32(0x6CD714u, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBCB0u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBCB4u; WRITE32(0x6CD72Cu, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBCB8u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBCBCu; SET_GPR_U32(ctx, 31, 0x6CBCC4u);
    ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBCBCu;
    WRITE32(0x6CD734u, GPR_U32(ctx, 2)); ctx->in_delay_slot = false;
    ctx->pc = 0x100CD0u;
    if (!runtime->dispatchGuestBranch(rdram, ctx, 0x100CD0u, 0x6CBCBCu, 0x6CBCC4u,
                                      PS2Runtime::GuestBranchKind::DirectCall, "JAL")) return;

    ctx->pc = 0x6CBCC4u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBCC8u; SET_GPR_S32(ctx, 4, 0x6D0000u);
    ctx->pc = 0x6CBCCCu; WRITE32(0x6CD7B8u, 0u);
    ctx->pc = 0x6CBCD0u; SET_GPR_S32(ctx, 16, 0x6D0000u);
    ctx->pc = 0x6CBCD4u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBCD8u; SET_GPR_S32(ctx, 2, 1);
    ctx->pc = 0x6CBCDCu; WRITE32(0x6CD7BCu, 0u);
    ctx->pc = 0x6CBCE0u; SET_GPR_S32(ctx, 4, (int32_t)ADD32(GPR_U32(ctx, 4), 0xFFFFD7D0u));
    ctx->pc = 0x6CBCE4u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBCE8u; SET_GPR_S32(ctx, 16, (int32_t)ADD32(GPR_U32(ctx, 16), 0xFFFFD7B0u));
    ctx->pc = 0x6CBCECu; WRITE32(0x6CD7B0u, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBCF0u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBCF4u; WRITE32(0x6CD7B4u, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBCF8u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBCFCu; SET_GPR_U32(ctx, 31, 0x6CBD04u);
    ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBCFCu;
    WRITE32(0x6CD7C0u, 0u); ctx->in_delay_slot = false;
    ctx->pc = 0x548BA0u;
    if (!runtime->dispatchGuestBranch(rdram, ctx, 0x548BA0u, 0x6CBCFCu, 0x6CBD04u,
                                      PS2Runtime::GuestBranchKind::DirectCall, "JAL")) return;

    ctx->pc = 0x6CBD04u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBD08u; SET_GPR_S32(ctx, 4, 0x6D0000u);
    ctx->pc = 0x6CBD0Cu; WRITE8(0x6CD961u, 0u);
    ctx->pc = 0x6CBD10u; SET_GPR_S32(ctx, 2, 1);
    ctx->pc = 0x6CBD14u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBD18u; SET_GPR_S32(ctx, 4, (int32_t)ADD32(GPR_U32(ctx, 4), 0xFFFFDAE0u));
    ctx->pc = 0x6CBD1Cu; WRITE8(0x6CD9C8u, GPR_U32(ctx, 2));
    ctx->pc = 0x6CBD20u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBD24u; WRITE8(0x6CD962u, 0u);
    ctx->pc = 0x6CBD28u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBD2Cu; WRITE8(0x6CD963u, 0u);
    ctx->pc = 0x6CBD30u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBD34u; WRITE8(0x6CD974u, 0u);
    ctx->pc = 0x6CBD38u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBD3Cu; WRITE8(0x6CD975u, 0u);
    ctx->pc = 0x6CBD40u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBD44u; WRITE8(0x6CD976u, 0u);
    ctx->pc = 0x6CBD48u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBD4Cu; WRITE8(0x6CD977u, 0u);
    ctx->pc = 0x6CBD50u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBD54u; WRITE32(0x6CD978u, 0u);
    ctx->pc = 0x6CBD58u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBD5Cu; WRITE8(0x6CD980u, 0u);
    ctx->pc = 0x6CBD60u; SET_GPR_S32(ctx, 3, (int32_t)ADD32(GPR_U32(ctx, 16), 0x510u));
    for (;;) {
        ctx->pc = 0x6CBD64u; SET_GPR_S32(ctx, 4, (int32_t)ADD32(GPR_U32(ctx, 4), 0x30u));
        ctx->pc = 0x6CBD68u; SET_GPR_ZE32(ctx, 2, GPR_U32(ctx, 4) < GPR_U32(ctx, 3));
        ctx->pc = 0x6CBD78u;
        ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBD78u;
        ctx->pc = 0x6CBD7Cu; ctx->in_delay_slot = false;
        if (GPR_U32(ctx, 2) == 0u) break;
    }
    ctx->pc = 0x6CBD80u; SET_GPR_S32(ctx, 5, 0x570000u);
    ctx->pc = 0x6CBD84u; SET_GPR_S32(ctx, 6, 0x6D0000u);
    ctx->pc = 0x6CBD88u; SET_GPR_U32(ctx, 4, GPR_U32(ctx, 16));
    ctx->pc = 0x6CBD8Cu; SET_GPR_S32(ctx, 5, (int32_t)ADD32(GPR_U32(ctx, 5), 0xFFFFBFD0u));
    ctx->pc = 0x6CBD90u; SET_GPR_U32(ctx, 31, 0x6CBD98u);
    ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBD90u;
    SET_GPR_S32(ctx, 6, (int32_t)ADD32(GPR_U32(ctx, 6), 0xFFFFD798u)); ctx->in_delay_slot = false;
    ctx->pc = 0x101510u;
    if (!runtime->dispatchGuestBranch(rdram, ctx, 0x101510u, 0x6CBD90u, 0x6CBD98u,
                                      PS2Runtime::GuestBranchKind::DirectCall, "JAL")) return;

    ctx->pc = 0x6CBD98u; SET_GPR_U64(ctx, 31, READ64(ADD32(GPR_U32(ctx, 29), 0x10u)));
    ctx->pc = 0x6CBD9Cu; SET_GPR_VEC(ctx, 16, READ128(ADD32(GPR_U32(ctx, 29), 0u)));
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x6CBDA4u; ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBDA0u;
    SET_GPR_S32(ctx, 29, (int32_t)ADD32(GPR_U32(ctx, 29), 0x20u)); ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x6CBDA0u, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def game_callback_56c030_gap_source():
    """Return the omitted GAME callback that clears and returns its record."""
    return r'''label_56c030:
    {
        // Port fix: recover GAME callback at 0x56c030.
    ctx->pc = 0x56C030u; SET_GPR_S32(ctx, 2, -1);
    ctx->pc = 0x56C034u; WRITE32(ADD32(GPR_U32(ctx, 4), 4u), GPR_U32(ctx, 2));
    ctx->pc = 0x56C038u; SET_GPR_U32(ctx, 2, GPR_U32(ctx, 4));
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x56C040u; ctx->in_delay_slot = true; ctx->branch_pc = 0x56C03Cu;
    WRITE8(ADD32(GPR_U32(ctx, 4), 8u), 0u); ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x56C03Cu, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def game_callback_56c050_gap_source():
    """Return the omitted GAME callback that marks and returns its record."""
    return r'''label_56c050:
    {
        // Port fix: recover GAME callback at 0x56c050.
    ctx->pc = 0x56C050u; SET_GPR_S32(ctx, 2, -1);
    ctx->pc = 0x56C054u; WRITE32(ADD32(GPR_U32(ctx, 4), 4u), GPR_U32(ctx, 2));
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x56C05Cu; ctx->in_delay_slot = true; ctx->branch_pc = 0x56C058u;
    SET_GPR_U32(ctx, 2, GPR_U32(ctx, 4)); ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x56C058u, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def game_constructor_6cbdb0_gap_source():
    """Return the recovered GAME byte-table constructor omitted from the map."""
    return r'''label_6cbdb0:
    {
        // Port fix: recover GAME constructor at 0x6cbdb0.
    ctx->pc = 0x6CBDB0u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBDB4u; SET_GPR_S32(ctx, 8, 0xFF);
    ctx->pc = 0x6CBDB8u; WRITE8(0x6CE0ACu, 0u);
    ctx->pc = 0x6CBDBCu; SET_GPR_S32(ctx, 7, 0x40);
    ctx->pc = 0x6CBDC0u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBDC4u; SET_GPR_S32(ctx, 6, 0x68);
    ctx->pc = 0x6CBDC8u; WRITE8(0x6CE0B4u, 0u);
    ctx->pc = 0x6CBDCCu; SET_GPR_S32(ctx, 3, 0x10);
    ctx->pc = 0x6CBDD0u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBDD4u; SET_GPR_S32(ctx, 5, 0x80);
    ctx->pc = 0x6CBDD8u; WRITE8(0x6CE0A0u, GPR_U32(ctx, 8));
    ctx->pc = 0x6CBDDCu; SET_GPR_S32(ctx, 4, 0x18);
    ctx->pc = 0x6CBDE0u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBDE4u; WRITE8(0x6CE0A1u, GPR_U32(ctx, 7));
    ctx->pc = 0x6CBDE8u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBDECu; WRITE8(0x6CE0A2u, GPR_U32(ctx, 7));
    ctx->pc = 0x6CBDF0u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBDF4u; WRITE8(0x6CE0A3u, GPR_U32(ctx, 6));
    ctx->pc = 0x6CBDF8u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBDFCu; WRITE8(0x6CE0A4u, GPR_U32(ctx, 8));
    ctx->pc = 0x6CBE00u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE04u; WRITE8(0x6CE0AFu, GPR_U32(ctx, 3));
    ctx->pc = 0x6CBE08u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE0Cu; WRITE8(0x6CE0A5u, GPR_U32(ctx, 7));
    ctx->pc = 0x6CBE10u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE14u; WRITE8(0x6CE0A6u, GPR_U32(ctx, 5));
    ctx->pc = 0x6CBE18u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE1Cu; WRITE8(0x6CE0A7u, GPR_U32(ctx, 4));
    ctx->pc = 0x6CBE20u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE24u; WRITE8(0x6CE0B7u, GPR_U32(ctx, 4));
    ctx->pc = 0x6CBE28u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE2Cu; WRITE8(0x6CE0A8u, GPR_U32(ctx, 5));
    ctx->pc = 0x6CBE30u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE34u; WRITE8(0x6CE0A9u, GPR_U32(ctx, 8));
    ctx->pc = 0x6CBE38u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE3Cu; WRITE8(0x6CE0AAu, GPR_U32(ctx, 7));
    ctx->pc = 0x6CBE40u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE44u; WRITE8(0x6CE0B1u, GPR_U32(ctx, 7));
    ctx->pc = 0x6CBE48u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE4Cu; WRITE8(0x6CE0ABu, GPR_U32(ctx, 6));
    ctx->pc = 0x6CBE50u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE54u; WRITE8(0x6CE0B3u, GPR_U32(ctx, 6));
    ctx->pc = 0x6CBE58u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE5Cu; WRITE8(0x6CE0ADu, GPR_U32(ctx, 8));
    ctx->pc = 0x6CBE60u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE64u; WRITE8(0x6CE0AEu, GPR_U32(ctx, 5));
    ctx->pc = 0x6CBE68u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE6Cu; WRITE8(0x6CE0B0u, GPR_U32(ctx, 5));
    ctx->pc = 0x6CBE70u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE74u; WRITE8(0x6CE0B2u, GPR_U32(ctx, 8));
    ctx->pc = 0x6CBE78u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBE7Cu; WRITE8(0x6CE0B6u, GPR_U32(ctx, 8));
    ctx->pc = 0x6CBE80u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x6CBE88u; ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBE84u;
    WRITE8(0x6CE0B5u, 0u); ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x6CBE84u, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def game_constructor_6cbe90_gap_source():
    """Return the recovered GAME range-table constructor omitted from the map."""
    return r'''label_6cbe90:
    {
        // Port fix: recover GAME constructor at 0x6cbe90.
    ctx->pc = 0x6CBE90u; SET_GPR_S32(ctx, 29, (int32_t)ADD32(GPR_U32(ctx, 29), 0xFFFFFFF0u));
    ctx->pc = 0x6CBE94u; SET_GPR_S32(ctx, 4, 0x6D0000u);
    ctx->pc = 0x6CBE98u; SET_GPR_S32(ctx, 5, 0x130000u);
    ctx->pc = 0x6CBE9Cu; WRITE64(ADD32(GPR_U32(ctx, 29), 0u), GPR_U64(ctx, 31));
    ctx->pc = 0x6CBEA0u; SET_GPR_S32(ctx, 4, (int32_t)ADD32(GPR_U32(ctx, 4), 0xFFFFE140u));
    ctx->pc = 0x6CBEA4u; SET_GPR_S32(ctx, 5, (int32_t)ADD32(GPR_U32(ctx, 5), 0x5660u));
    ctx->pc = 0x6CBEA8u; SET_GPR_U32(ctx, 6, 0u);
    ctx->pc = 0x6CBEACu; SET_GPR_S32(ctx, 7, 0x10);
    ctx->pc = 0x6CBEB0u; SET_GPR_U32(ctx, 31, 0x6CBEB8u);
    ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBEB0u;
    SET_GPR_S32(ctx, 8, 8); ctx->in_delay_slot = false;
    ctx->pc = 0x100CD0u;
    if (!runtime->dispatchGuestBranch(rdram, ctx, 0x100CD0u, 0x6CBEB0u, 0x6CBEB8u,
                                      PS2Runtime::GuestBranchKind::DirectCall, "JAL")) return;

    ctx->pc = 0x6CBEB8u; SET_GPR_S32(ctx, 5, 0x6D0000u);
    ctx->pc = 0x6CBEBCu; SET_GPR_S32(ctx, 5, (int32_t)ADD32(GPR_U32(ctx, 5), 0xFFFFE500u));
    ctx->pc = 0x6CBEC0u; SET_GPR_S32(ctx, 4, 0x6D0000u);
    ctx->pc = 0x6CBEC4u; SET_GPR_S32(ctx, 4, (int32_t)ADD32(GPR_U32(ctx, 4), 0xFFFFE530u));
    for (;;) {
        ctx->pc = 0x6CBEC8u; SET_GPR_S32(ctx, 5, (int32_t)ADD32(GPR_U32(ctx, 5), 0x10u));
        ctx->pc = 0x6CBECCu; SET_GPR_ZE32(ctx, 3, GPR_U32(ctx, 5) < GPR_U32(ctx, 4));
        ctx->pc = 0x6CBEDCu;
        ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBEDCu;
        ctx->pc = 0x6CBEE0u; ctx->in_delay_slot = false;
        if (GPR_U32(ctx, 3) == 0u) break;
    }
    ctx->pc = 0x6CBEE4u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBEE8u; SET_GPR_S32(ctx, 3, 0x7F7F0000u);
    ctx->pc = 0x6CBEECu; WRITE32(0x6CE4B4u, 0u);
    ctx->pc = 0x6CBEF0u; SET_GPR_U32(ctx, 3, GPR_U32(ctx, 3) | 0xFFFFu);
    ctx->pc = 0x6CBEF4u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBEF8u; WRITE32(0x6CE4F4u, 0u);
    ctx->pc = 0x6CBEFCu; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBF00u; WRITE32(0x6CE4B0u, GPR_U32(ctx, 3));
    ctx->pc = 0x6CBF04u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBF08u; WRITE32(0x6CE4F8u, 0u);
    ctx->pc = 0x6CBF0Cu; SET_GPR_U64(ctx, 31, READ64(ADD32(GPR_U32(ctx, 29), 0u)));
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x6CBF14u; ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBF10u;
    SET_GPR_S32(ctx, 29, (int32_t)ADD32(GPR_U32(ctx, 29), 0x10u)); ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x6CBF10u, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def game_constructor_6cbf20_gap_source():
    """Return the recovered GAME numeric-range constructor."""
    return r'''label_6cbf20:
    {
        // Port fix: recover GAME constructor at 0x6cbf20.
    ctx->pc = 0x6CBF20u; SET_GPR_S32(ctx, 3, 0x7F7F0000u);
    ctx->pc = 0x6CBF24u; SET_GPR_U32(ctx, 3, GPR_U32(ctx, 3) | 0xFFFFu);
    ctx->pc = 0x6CBF28u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBF2Cu; WRITE32(0x6CEB98u, GPR_U32(ctx, 3));
    ctx->pc = 0x6CBF30u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBF34u; WRITE32(0x6CEB94u, GPR_U32(ctx, 3));
    ctx->pc = 0x6CBF38u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBF3Cu; WRITE32(0x6CEB90u, GPR_U32(ctx, 3));
    ctx->pc = 0x6CBF40u; SET_GPR_S32(ctx, 3, 0xFF7F0000u);
    ctx->pc = 0x6CBF44u; SET_GPR_U32(ctx, 3, GPR_U32(ctx, 3) | 0xFFFFu);
    ctx->pc = 0x6CBF48u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBF4Cu; WRITE32(0x6CEBA8u, GPR_U32(ctx, 3));
    ctx->pc = 0x6CBF50u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBF54u; WRITE32(0x6CEBA4u, GPR_U32(ctx, 3));
    ctx->pc = 0x6CBF58u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBF5Cu; WRITE32(0x6CEBA0u, GPR_U32(ctx, 3));
    ctx->pc = 0x6CBF60u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBF64u; WRITE32(0x6CEBACu, 0u);
    ctx->pc = 0x6CBF68u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBF6Cu; WRITE32(0x6CEB9Cu, 0u);
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x6CBF74u; ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBF70u;
    ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x6CBF70u, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def game_constructor_6cbf80_gap_source():
    """Return the recovered GAME floating-point constants constructor."""
    return r'''label_6cbf80:
    {
        // Port fix: recover GAME constructor at 0x6cbf80.
    ctx->pc = 0x6CBF80u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBF84u; SET_GPR_S32(ctx, 3, 0xC11C0000u);
    ctx->pc = 0x6CBF88u; WRITE32(0x6CF29Cu, 0u);
    ctx->pc = 0x6CBF8Cu; SET_GPR_U32(ctx, 4, GPR_U32(ctx, 3) | 0xCCCDu);
    ctx->pc = 0x6CBF90u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBF94u; SET_GPR_S32(ctx, 3, 0xC0000000u);
    ctx->pc = 0x6CBF98u; WRITE32(0x6CF2ACu, 0u);
    ctx->pc = 0x6CBF9Cu; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBFA0u; WRITE32(0x6CF290u, GPR_U32(ctx, 4));
    ctx->pc = 0x6CBFA4u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBFA8u; SET_GPR_S32(ctx, 4, 0xC0400000u);
    ctx->pc = 0x6CBFACu; WRITE32(0x6CF294u, GPR_U32(ctx, 3));
    ctx->pc = 0x6CBFB0u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBFB4u; SET_GPR_S32(ctx, 3, 0xC1200000u);
    ctx->pc = 0x6CBFB8u; WRITE32(0x6CF298u, GPR_U32(ctx, 4));
    ctx->pc = 0x6CBFBCu; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBFC0u; SET_GPR_S32(ctx, 4, 0xBF800000u);
    ctx->pc = 0x6CBFC4u; WRITE32(0x6CF2A0u, GPR_U32(ctx, 3));
    ctx->pc = 0x6CBFC8u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    ctx->pc = 0x6CBFCCu; SET_GPR_S32(ctx, 3, 0xC1100000u);
    ctx->pc = 0x6CBFD0u; WRITE32(0x6CF2A4u, GPR_U32(ctx, 4));
    ctx->pc = 0x6CBFD4u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x6CBFDCu; ctx->in_delay_slot = true; ctx->branch_pc = 0x6CBFD8u;
    WRITE32(0x6CF2A8u, GPR_U32(ctx, 3)); ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x6CBFD8u, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def game_constructor_6cbfe0_gap_source():
    """Return the recovered GAME zeroed lookup-table constructor."""
    return r'''label_6cbfe0:
    {
        // Port fix: recover GAME constructor at 0x6cbfe0.
    ctx->pc = 0x6CBFE0u; SET_GPR_S32(ctx, 5, 0x6D0000u);
    ctx->pc = 0x6CBFE4u; SET_GPR_U64(ctx, 4, 0u);
    ctx->pc = 0x6CBFE8u; SET_GPR_S32(ctx, 5, (int32_t)ADD32(GPR_U32(ctx, 5), 0x2E0u));
    for (;;) {
        ctx->pc = 0x6CBFECu; WRITE32(ADD32(GPR_U32(ctx, 5), 0u), 0u);
        ctx->pc = 0x6CBFF4u; WRITE32(ADD32(GPR_U32(ctx, 5), 4u), 0u);
        ctx->pc = 0x6CBFFCu; WRITE32(ADD32(GPR_U32(ctx, 5), 8u), 0u);
        ctx->pc = 0x6CC000u; WRITE32(ADD32(GPR_U32(ctx, 5), 12u), 0u);
        ctx->pc = 0x6CC004u; WRITE32(ADD32(GPR_U32(ctx, 5), 16u), 0u);
        ctx->pc = 0x6CC008u; WRITE32(ADD32(GPR_U32(ctx, 5), 20u), 0u);
        ctx->pc = 0x6CC00Cu; WRITE32(ADD32(GPR_U32(ctx, 5), 24u), 0u);
        ctx->pc = 0x6CC010u; WRITE32(ADD32(GPR_U32(ctx, 5), 28u), 0u);
        ctx->pc = 0x6CC014u; SET_GPR_S32(ctx, 4, (int32_t)ADD32(GPR_U32(ctx, 4), 8u));
        SET_GPR_ZE32(ctx, 3, GPR_U32(ctx, 4) < 0x6Du ? 1u : 0u);
        ctx->pc = 0x6CC018u; ctx->in_delay_slot = true; ctx->branch_pc = 0x6CC014u;
        SET_GPR_S32(ctx, 5, (int32_t)ADD32(GPR_U32(ctx, 5), 0x20u)); ctx->in_delay_slot = false;
        if (GPR_U32(ctx, 3) == 0u) break;
    }
    for (;;) {
        ctx->pc = 0x6CC01Cu; SET_GPR_ZE32(ctx, 1, GPR_U32(ctx, 4) < 0x75u ? 1u : 0u);
        if (GPR_U32(ctx, 1) == 0u) break;
        ctx->pc = 0x6CC028u; SET_GPR_S32(ctx, 4, (int32_t)ADD32(GPR_U32(ctx, 4), 1u));
        ctx->pc = 0x6CC02Cu; WRITE32(ADD32(GPR_U32(ctx, 5), 0u), 0u);
        ctx->pc = 0x6CC030u; SET_GPR_ZE32(ctx, 3, GPR_U32(ctx, 4) < 0x75u ? 1u : 0u);
        ctx->pc = 0x6CC034u; ctx->in_delay_slot = true; ctx->branch_pc = 0x6CC03Cu;
        SET_GPR_S32(ctx, 5, (int32_t)ADD32(GPR_U32(ctx, 5), 4u)); ctx->in_delay_slot = false;
        if (GPR_U32(ctx, 3) == 0u) break;
    }
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x6CC04Cu; ctx->in_delay_slot = true; ctx->branch_pc = 0x6CC048u;
    ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x6CC048u, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def game_constructor_6cc050_gap_source():
    """Return the recovered GAME feature-flag constructor."""
    return r'''label_6cc050:
    {
        // Port fix: recover GAME constructor at 0x6cc050.
    ctx->pc = 0x6CC050u; SET_GPR_S32(ctx, 3, 1);
    ctx->pc = 0x6CC054u; SET_GPR_S32(ctx, 1, 0x6D0000u);
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x6CC05Cu; ctx->in_delay_slot = true; ctx->branch_pc = 0x6CC058u;
    WRITE32(0x6D04B8u, GPR_U32(ctx, 3)); ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x6CC058u, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def game_constructor_6cc060_gap_source():
    """Return the recovered GAME floating-point adjustment constructor."""
    return r'''label_6cc060:
    {
        // Port fix: recover GAME constructor at 0x6cc060.
    ctx->pc = 0x6CC060u; SET_GPR_S32(ctx, 1, 0x680000u);
    union FloatBits { uint32_t u; float f; } f0{}, f1{};
    ctx->pc = 0x6CC068u; f0.u = READ32(0x687A68u);
    ctx->pc = 0x6CC06Cu; SET_GPR_S32(ctx, 3, 0x3CF50000u);
    ctx->pc = 0x6CC070u; SET_GPR_U32(ctx, 3, GPR_U32(ctx, 3) | 0xC28Fu);
    f1.u = GPR_U32(ctx, 3);
    ctx->pc = 0x6CC078u; f0.f = f1.f + f0.f;
    ctx->pc = 0x6CC07Cu; SET_GPR_S32(ctx, 1, 0x6B0000u);
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x6CC084u; ctx->in_delay_slot = true; ctx->branch_pc = 0x6CC080u;
    WRITE32(0x6B4C38u, f0.u); ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x6CC080u, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def game_constructor_6cc090_gap_source():
    """Return the recovered GAME registration-table constructor."""
    return r'''label_6cc090:
    {
        // Port fix: recover GAME constructor at 0x6cc090.
    ctx->pc = 0x6CC090u; SET_GPR_S32(ctx, 29, (int32_t)ADD32(GPR_U32(ctx, 29), 0xFFFFFFF0u));
    ctx->pc = 0x6CC094u; SET_GPR_S32(ctx, 4, 0x6D0000u);
    ctx->pc = 0x6CC098u; SET_GPR_S32(ctx, 5, 0x660000u);
    ctx->pc = 0x6CC09Cu; WRITE64(ADD32(GPR_U32(ctx, 29), 0u), GPR_U64(ctx, 31));
    ctx->pc = 0x6CC0A0u; SET_GPR_S32(ctx, 4, (int32_t)ADD32(GPR_U32(ctx, 4), 0xCE0u));
    ctx->pc = 0x6CC0A4u; SET_GPR_S32(ctx, 5, (int32_t)ADD32(GPR_U32(ctx, 5), 0xFFFFE510u));
    ctx->pc = 0x6CC0A8u; SET_GPR_U64(ctx, 6, 0u);
    ctx->pc = 0x6CC0ACu; SET_GPR_S32(ctx, 7, 0x18);
    ctx->pc = 0x6CC0B0u; SET_GPR_U32(ctx, 8, 4u);
    ctx->pc = 0x6CC0B4u; SET_GPR_U32(ctx, 31, 0x6CC0B8u);
    ctx->pc = 0x100CD0u;
    if (!runtime->dispatchGuestBranch(rdram, ctx, 0x100CD0u, 0x6CC0B0u, 0x6CC0B8u,
                                      PS2Runtime::GuestBranchKind::DirectCall, "JAL")) return;
    ctx->pc = 0x6CC0B8u; SET_GPR_S32(ctx, 4, 0x6D0000u);
    ctx->pc = 0x6CC0BCu; SET_GPR_S32(ctx, 5, 0x660000u);
    ctx->pc = 0x6CC0C0u; SET_GPR_S32(ctx, 4, (int32_t)ADD32(GPR_U32(ctx, 4), 0xD40u));
    ctx->pc = 0x6CC0C4u; SET_GPR_S32(ctx, 5, (int32_t)ADD32(GPR_U32(ctx, 5), 0xFFFFE510u));
    ctx->pc = 0x6CC0C8u; SET_GPR_U64(ctx, 6, 0u);
    ctx->pc = 0x6CC0CCu; SET_GPR_S32(ctx, 7, 0x18);
    ctx->pc = 0x6CC0D0u; SET_GPR_U32(ctx, 8, 4u);
    ctx->pc = 0x6CC0D4u; SET_GPR_U32(ctx, 31, 0x6CC0D8u);
    ctx->pc = 0x100CD0u;
    if (!runtime->dispatchGuestBranch(rdram, ctx, 0x100CD0u, 0x6CC0D0u, 0x6CC0D8u,
                                      PS2Runtime::GuestBranchKind::DirectCall, "JAL")) return;
    ctx->pc = 0x6CC0D8u; SET_GPR_U64(ctx, 31, READ64(ADD32(GPR_U32(ctx, 29), 0u)));
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x6CC0E0u; ctx->in_delay_slot = true; ctx->branch_pc = 0x6CC0DCu;
    SET_GPR_S32(ctx, 29, (int32_t)ADD32(GPR_U32(ctx, 29), 0x10u)); ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x6CC0DCu, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def game_constructor_6cc0f0_gap_source():
    """Return the recovered GAME course-parameter constants constructor."""
    return r'''label_6cc0f0:
    {
        // Port fix: recover GAME constructor at 0x6cc0f0.
    ctx->pc = 0x6CC0F0u; SET_GPR_S32(ctx, 29, (int32_t)ADD32(GPR_U32(ctx, 29), 0xFFFFFCA0u));
    ctx->pc = 0x6CC0F8u; WRITE128(ADD32(GPR_U32(ctx, 29), 0x80u), GPR_VEC(ctx, 30));
    ctx->pc = 0x6CC100u; WRITE128(ADD32(GPR_U32(ctx, 29), 0x70u), GPR_VEC(ctx, 23));
    ctx->pc = 0x6CC108u; WRITE128(ADD32(GPR_U32(ctx, 29), 0x60u), GPR_VEC(ctx, 22));
    ctx->pc = 0x6CC110u; WRITE128(ADD32(GPR_U32(ctx, 29), 0x50u), GPR_VEC(ctx, 21));
    ctx->pc = 0x6CC118u; WRITE128(ADD32(GPR_U32(ctx, 29), 0x40u), GPR_VEC(ctx, 20));
    ctx->pc = 0x6CC120u; WRITE128(ADD32(GPR_U32(ctx, 29), 0x30u), GPR_VEC(ctx, 19));
    ctx->pc = 0x6CC128u; WRITE128(ADD32(GPR_U32(ctx, 29), 0x20u), GPR_VEC(ctx, 18));
    ctx->pc = 0x6CC130u; WRITE128(ADD32(GPR_U32(ctx, 29), 0x10u), GPR_VEC(ctx, 17));
    ctx->pc = 0x6CC138u; WRITE128(ADD32(GPR_U32(ctx, 29), 0u), GPR_VEC(ctx, 16));
    static constexpr uint32_t stores[][2] = {
        {0x006d1920u, 0x00000000u}, {0x006d1924u, 0x00000000u}, {0x006d1928u, 0xc0800000u},
        {0x006d192cu, 0x00000000u}, {0x006d1760u, 0x40266666u},
        {0x006d1764u, 0x403a3d71u}, {0x006d1768u, 0xc3220000u}, {0x006d176cu, 0x00000000u},
        {0x006d1770u, 0xc3070000u}, {0x006d1780u, 0xbf800000u}, {0x006d1784u, 0xbfae147bu},
        {0x006d1788u, 0xc31f0000u}, {0x006d178cu, 0x00000000u}, {0x006d1790u, 0x43250000u},
        {0x006d17a0u, 0xc0400000u}, {0x006d17a4u, 0x41828f5cu}, {0x006d17a8u, 0xc33b0000u},
        {0x006d17acu, 0x00000000u}, {0x006d17b0u, 0x41700000u}, {0x006d17c0u, 0x41f00000u},
        {0x006d17c4u, 0x414d47aeu}, {0x006d17c8u, 0xc30d0000u}, {0x006d17ccu, 0x00000000u},
        {0x006d17d0u, 0xc1700000u}, {0x006d17e0u, 0x40800000u}, {0x006d17e4u, 0x40933333u},
        {0x006d17e8u, 0xc31f0000u}, {0x006d17ecu, 0x00000000u}, {0x006d17f0u, 0x43898000u},
        {0x006d1800u, 0xc1200000u}, {0x006d1804u, 0xbf19999au}, {0x006d1808u, 0xc3260000u},
        {0x006d180cu, 0x00000000u}, {0x006d1810u, 0xc3a00000u}, {0x006d1820u, 0xc1400000u},
        {0x006d1824u, 0x40ea8f5cu}, {0x006d1828u, 0xc3420000u}, {0x006d182cu, 0x00000000u},
        {0x006d1830u, 0x425c0000u}, {0x006d1840u, 0x40000000u}, {0x006d1844u, 0xc0a6147bu},
        {0x006d1848u, 0xc3240000u}, {0x006d184cu, 0x00000000u}, {0x006d1850u, 0x420c0000u},
        {0x006d1860u, 0xc1700000u}, {0x006d1864u, 0x41a75c29u}, {0x006d1868u, 0xc32e0000u},
        {0x006d186cu, 0x00000000u}, {0x006d1870u, 0x43610000u}, {0x006d1880u, 0x40c00000u},
        {0x006d1884u, 0x413f0a3du}, {0x006d1888u, 0xc31c0000u}, {0x006d188cu, 0x00000000u},
        {0x006d1890u, 0xc2a00000u}, {0x006d18a0u, 0xc1880000u}, {0x006d18a4u, 0xc1673333u},
        {0x006d18a8u, 0xc3b40000u}, {0x006d18acu, 0x00000000u}, {0x006d18b0u, 0xc2200000u},
        {0x006d18c0u, 0x41880000u}, {0x006d18c4u, 0xc1d7d70au}, {0x006d18c8u, 0xc3b78000u},
        {0x006d18ccu, 0x00000000u}, {0x006d18d0u, 0x42e60000u}, {0x006d18e0u, 0xc0c00000u},
        {0x006d18e4u, 0x40f6147bu}, {0x006d18e8u, 0xc2aa0000u}, {0x006d18ecu, 0x00000000u},
        {0x006d18f0u, 0x41f00000u}, {0x006d1900u, 0x00000000u}, {0x006d1904u, 0x00000000u},
        {0x006d1908u, 0x00000000u}, {0x006d190cu, 0x00000000u}, {0x006d1910u, 0x420c0000u},
    };
    for (uint32_t i = 0; i < sizeof(stores) / sizeof(stores[0]); ++i) {
        ctx->pc = 0x6CC140u + i * 4u;
        WRITE32(stores[i][0], stores[i][1]);
    }
    ctx->pc = 0x6CC580u; WRITE32(0x006d1930u, 0x42F00000u);
    ctx->pc = 0x6CC588u; SET_GPR_VEC(ctx, 30, READ128(ADD32(GPR_U32(ctx, 29), 0x80u)));
    ctx->pc = 0x6CC58Cu; SET_GPR_VEC(ctx, 23, READ128(ADD32(GPR_U32(ctx, 29), 0x70u)));
    ctx->pc = 0x6CC590u; SET_GPR_VEC(ctx, 22, READ128(ADD32(GPR_U32(ctx, 29), 0x60u)));
    ctx->pc = 0x6CC594u; SET_GPR_VEC(ctx, 21, READ128(ADD32(GPR_U32(ctx, 29), 0x50u)));
    ctx->pc = 0x6CC598u; SET_GPR_VEC(ctx, 20, READ128(ADD32(GPR_U32(ctx, 29), 0x40u)));
    ctx->pc = 0x6CC59Cu; SET_GPR_VEC(ctx, 19, READ128(ADD32(GPR_U32(ctx, 29), 0x30u)));
    ctx->pc = 0x6CC5A0u; SET_GPR_VEC(ctx, 18, READ128(ADD32(GPR_U32(ctx, 29), 0x20u)));
    ctx->pc = 0x6CC5A4u; SET_GPR_VEC(ctx, 17, READ128(ADD32(GPR_U32(ctx, 29), 0x10u)));
    ctx->pc = 0x6CC5A8u; SET_GPR_VEC(ctx, 16, READ128(ADD32(GPR_U32(ctx, 29), 0u)));
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x6CC5B0u; ctx->in_delay_slot = true; ctx->branch_pc = 0x6CC5ACu;
    SET_GPR_S32(ctx, 29, (int32_t)ADD32(GPR_U32(ctx, 29), 0x360u)); ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x6CC5ACu, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def game_constructor_6cc5c0_gap_source():
    """Return the recovered GAME object-registration tail constructor."""
    return r'''label_6cc5c0:
    {
        // Port fix: recover GAME constructor at 0x6cc5c0.
    ctx->pc = 0x6CC5C0u; SET_GPR_S32(ctx, 2, 0x6D0000u);
    ctx->pc = 0x6CC5C4u; SET_GPR_S32(ctx, 3, 0x6D0000u);
    ctx->pc = 0x6CC5C8u; SET_GPR_S32(ctx, 2, (int32_t)ADD32(GPR_U32(ctx, 2), 0x1C88u));
    ctx->pc = 0x6CC5CCu; SET_GPR_S32(ctx, 7, 0x6D0000u);
    ctx->pc = 0x6CC5D0u; WRITE32(ADD32(GPR_U32(ctx, 2), 0u), 0u);
    ctx->pc = 0x6CC5D4u; SET_GPR_S32(ctx, 4, 0x6D0000u);
    ctx->pc = 0x6CC5D8u; WRITE32(ADD32(GPR_U32(ctx, 2), 4u), 0u);
    ctx->pc = 0x6CC5DCu; SET_GPR_S32(ctx, 5, 0x680000u);
    ctx->pc = 0x6CC5E0u; SET_GPR_S32(ctx, 3, (int32_t)ADD32(GPR_U32(ctx, 3), 0x1C94u));
    ctx->pc = 0x6CC5E4u; WRITE32(ADD32(GPR_U32(ctx, 2), 8u), 0u);
    ctx->pc = 0x6CC5E8u; WRITE32(ADD32(GPR_U32(ctx, 3), 0u), 0u);
    ctx->pc = 0x6CC5ECu; SET_GPR_S32(ctx, 6, 0x6D0000u);
    ctx->pc = 0x6CC5F0u; WRITE32(ADD32(GPR_U32(ctx, 3), 4u), 0u);
    ctx->pc = 0x6CC5F4u; SET_GPR_S32(ctx, 7, (int32_t)ADD32(GPR_U32(ctx, 7), 0x1CA0u));
    ctx->pc = 0x6CC5F8u; WRITE32(ADD32(GPR_U32(ctx, 3), 8u), 0u);
    ctx->pc = 0x6CC5FCu; SET_GPR_S32(ctx, 4, 0x681C30u);
    ctx->pc = 0x6CC600u; WRITE32(ADD32(GPR_U32(ctx, 7), 0u), 0u);
    ctx->pc = 0x6CC604u; SET_GPR_S32(ctx, 5, 0x6811C0u);
    ctx->pc = 0x6CC608u; WRITE32(ADD32(GPR_U32(ctx, 7), 4u), 0u);
    ctx->pc = 0x6CC60Cu; SET_GPR_S32(ctx, 6, (int32_t)ADD32(GPR_U32(ctx, 6), 0x1C20u));
    ctx->pc = 0x6CC610u;
    ctx->in_delay_slot = true; ctx->branch_pc = 0x6CC610u; ctx->pc = 0x6CC614u;
    WRITE32(ADD32(GPR_U32(ctx, 7), 8u), 0u); ctx->in_delay_slot = false;
    ctx->pc = 0x101510u;
    if (!runtime->dispatchGuestBranch(rdram, ctx, 0x101510u, 0x6CC610u, 0u,
                                      PS2Runtime::GuestBranchKind::DirectJump, "J")) return;
    }
'''


def game_callback_65e510_gap_source():
    """Return the recovered small GAME registration callback."""
    return r'''label_65e510:
    {
        // Port fix: recover GAME callback at 0x65e510.
    ctx->pc = 0x65E510u; SET_GPR_S32(ctx, 2, -1);
    ctx->pc = 0x65E514u; WRITE32(ADD32(GPR_U32(ctx, 4), 4u), GPR_U32(ctx, 2));
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x65E51Cu; ctx->in_delay_slot = true; ctx->branch_pc = 0x65E518u;
    SET_GPR_U32(ctx, 2, GPR_U32(ctx, 4)); ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x65E518u, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def patch_game_callback_65e510_gap(text):
    case_line = '        case 0x65e510u: goto label_65e510;\n'
    case_marker = '        case 0x65e4fcu: goto label_65e4fc;\n'
    block_marker = 'Port fix: recover GAME callback at 0x65e510.'
    if case_line in text and block_marker in text:
        return text
    if case_line not in text:
        if text.count(case_marker) != 1:
            raise ValueError('Could not add the 0x65e510 GAME callback entry')
        text = text.replace(case_marker, case_marker+case_line)
    if block_marker not in text:
        close = text.rfind('\n}')
        if close < 0:
            raise ValueError('Could not extend the 0x65e4b0 GAME host function')
        text = text[:close]+'\n'+game_callback_65e510_gap_source()+text[close:]
    return text


def patch_game_callback_65e5c0_gap(text):
    case_line = '        case 0x65e5c0u: goto label_65e5c0;\n'
    case_marker = '        case 0x65e510u: goto label_65e510;\n'
    block_marker = 'Port fix: recover GAME return stub at 0x65e5c0.'
    if case_line in text and block_marker in text:
        return text
    if case_line not in text:
        if text.count(case_marker) != 1:
            raise ValueError('Could not add the 0x65e5c0 GAME return stub')
        text = text.replace(case_marker, case_marker+case_line, 1)
    if block_marker not in text:
        close = text.rfind('\n}')
        if close < 0:
            raise ValueError('Could not extend the 0x65e4b0 GAME host function')
        recovered = '''
label_65e5c0:
    {
        // ''' + block_marker + '''
        if (READ32(0x65E5C0u) != 0x03E00008u || READ32(0x65E5C4u) != 0u)
            throw std::runtime_error("Recovered callback bytes do not match at 0x65E5C0");
        const uint32_t returnPc = 0x65E5C0u;
        const uint32_t jumpTarget = GPR_U32(ctx, 31);
        ctx->pc = 0x65E5C4u;
        ctx->in_delay_slot = true;
        ctx->branch_pc = returnPc;
        ctx->in_delay_slot = false;
        ctx->pc = jumpTarget;
        #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
        (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                           PS2Runtime::GuestBranchKind::Return, "JR $ra");
        #endif
        return;
    }
'''
        text = text[:close]+'\n'+recovered+text[close:]
    return text


def patch_game_callback_59ad00_59ad10(text):
    marker = 'Port fix: recover GAME float setters at 0x59ad00 and 0x59ad10.'
    case_lines = ('        case 0x59ad00u: goto label_59ad00;\n'
                  '        case 0x59ad10u: goto label_59ad10;\n')
    case_marker = '        case 0x65e5c0u: goto label_65e5c0;\n'
    if marker in text:
        return text
    missing_cases = ''.join(line for line in case_lines.splitlines(keepends=True)
                            if line not in text)
    if missing_cases:
        if text.count(case_marker) != 1:
            raise ValueError('Could not add the 0x59ad00 GAME float setters')
        text = text.replace(case_marker, case_marker + missing_cases, 1)

    recovered = '''
label_59ad00:
    {
        // ''' + marker + '''
        if (READ32(0x59AD00u) != 0x3C01006Du ||
            READ32(0x59AD04u) != 0x03E00008u ||
            READ32(0x59AD08u) != 0xE42CEC08u)
            throw std::runtime_error("Recovered callback bytes do not match at 0x59AD00");

        ctx->pc = 0x59AD00u;
        SET_GPR_S32(ctx, 1, 0x006D0000);
        const uint32_t returnPc = 0x59AD04u;
        const uint32_t jumpTarget = GPR_U32(ctx, 31);
        ctx->pc = returnPc;
        ctx->pc = 0x59AD08u;
        ctx->in_delay_slot = true;
        ctx->branch_pc = returnPc;
        uint32_t valueBits = 0;
        std::memcpy(&valueBits, &ctx->f[12], sizeof(valueBits));
        WRITE32(0x006CEC08u, valueBits);
        ctx->in_delay_slot = false;
        ctx->pc = jumpTarget;
        #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
        (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                           PS2Runtime::GuestBranchKind::Return, "JR $ra");
        #endif
        return;
    }
label_59ad10:
    {
        if (READ32(0x59AD10u) != 0x3C03006Du ||
            READ32(0x59AD14u) != 0x00042080u ||
            READ32(0x59AD18u) != 0x2463EC10u ||
            READ32(0x59AD1Cu) != 0x00641821u ||
            READ32(0x59AD20u) != 0x03E00008u ||
            READ32(0x59AD24u) != 0xE46C0000u)
            throw std::runtime_error("Recovered callback bytes do not match at 0x59AD10");

        ctx->pc = 0x59AD10u;
        SET_GPR_S32(ctx, 3, 0x006D0000);
        const uint32_t index = GPR_U32(ctx, 4);
        ctx->pc = 0x59AD14u;
        SET_GPR_S32(ctx, 4, (int32_t)(index << 2));
        ctx->pc = 0x59AD18u;
        SET_GPR_S32(ctx, 3, (int32_t)0x006CEC10u);
        ctx->pc = 0x59AD1Cu;
        const uint32_t address = ADD32(0x006CEC10u, GPR_U32(ctx, 4));
        SET_GPR_S32(ctx, 3, (int32_t)address);
        if (address < 0x006CEC10u || address > 0x02000000u - sizeof(uint32_t))
            return;

        const uint32_t returnPc = 0x59AD20u;
        const uint32_t jumpTarget = GPR_U32(ctx, 31);
        ctx->pc = returnPc;
        ctx->pc = 0x59AD24u;
        ctx->in_delay_slot = true;
        ctx->branch_pc = returnPc;
        uint32_t valueBits = 0;
        std::memcpy(&valueBits, &ctx->f[12], sizeof(valueBits));
        WRITE32(address, valueBits);
        ctx->in_delay_slot = false;
        ctx->pc = jumpTarget;
        #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
        (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                           PS2Runtime::GuestBranchKind::Return, "JR $ra");
        #endif
        return;
    }
'''
    if '#include <cstring>' not in text:
        text = text.replace('#include <stdexcept>', '#include <stdexcept>\n#include <cstring>', 1)
    close = text.rfind('\n}')
    if close < 0:
        raise ValueError('Could not extend the 0x59ad00 GAME callbacks')
    return text[:close] + recovered + text[close:]


def game_callback_540ed0_gap_source():
    """Return the recovered GAME record-clear callback."""
    return r'''label_540ed0:
    {
        // Port fix: recover GAME callback at 0x540ed0.
    ctx->pc = 0x540ED0u; WRITE32(ADD32(GPR_U32(ctx, 4), 0u), GPR_U32(ctx, 0));
    ctx->pc = 0x540ED4u; SET_GPR_U64(ctx, 2, GPR_U64(ctx, 4));
    ctx->pc = 0x540ED8u; WRITE32(ADD32(GPR_U32(ctx, 4), 4u), GPR_U32(ctx, 0));
    ctx->pc = 0x540EDCu; WRITE32(ADD32(GPR_U32(ctx, 4), 8u), GPR_U32(ctx, 0));
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x540EE4u; ctx->in_delay_slot = true; ctx->branch_pc = 0x540EE0u;
    WRITE32(ADD32(GPR_U32(ctx, 4), 12u), GPR_U32(ctx, 0)); ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x540EE0u, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def patch_game_callback_540ed0_gap(text):
    case_line = '        case 0x540ed0u: goto label_540ed0;\n'
    case_marker = '        case 0x540ea8u: goto label_540ea8;\n'
    block_marker = 'Port fix: recover GAME callback at 0x540ed0.'
    if case_line in text and block_marker in text:
        return text
    if case_line not in text:
        if text.count(case_marker) != 1:
            raise ValueError('Could not add the 0x540ed0 GAME callback entry')
        text = text.replace(case_marker, case_marker+case_line)
    if block_marker not in text:
        close = text.rfind('\n}')
        if close < 0:
            raise ValueError('Could not extend the 0x540e20 GAME host function')
        text = text[:close]+'\n'+game_callback_540ed0_gap_source()+text[close:]
    return text


def game_callback_5930f0_gap_source():
    """Return the recovered GAME no-op callback stub."""
    return r'''label_5930f0:
    {
        // Port fix: recover GAME callback at 0x5930f0.
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x5930F4u; ctx->in_delay_slot = true; ctx->branch_pc = 0x5930F0u;
    ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x5930F0u, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def patch_game_callback_5930f0_gap(text):
    case_line = '        case 0x5930f0u: goto label_5930f0;\n'
    case_marker = '        case 0x5930dcu: goto label_5930dc;\n'
    block_marker = 'Port fix: recover GAME callback at 0x5930f0.'
    if case_line in text and block_marker in text:
        return text
    if case_line not in text:
        if text.count(case_marker) != 1:
            raise ValueError('Could not add the 0x5930f0 GAME callback entry')
        text = text.replace(case_marker, case_marker+case_line)
    if block_marker not in text:
        close = text.rfind('\n}')
        if close < 0:
            raise ValueError('Could not extend the 0x593090 GAME host function')
        text = text[:close]+'\n'+game_callback_5930f0_gap_source()+text[close:]
    return text


def game_callback_6028f0_gap_source():
    """Return the recovered GAME two-byte object initializer."""
    return r'''label_6028f0:
    {
        // Port fix: recover GAME callback at 0x6028f0. Its MMI accumulator operations have no memory effect.
    ctx->pc = 0x6028F0u; SET_GPR_S32(ctx, 5, 0x360000u);
    ctx->pc = 0x6028F4u; SET_GPR_S32(ctx, 5, (int32_t)ADD32(GPR_U32(ctx, 5), 0x1660u));
    ctx->pc = 0x602918u; WRITE8(ADD32(GPR_U32(ctx, 4), 0x179u), 0u);
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x602920u; ctx->in_delay_slot = true; ctx->branch_pc = 0x60291Cu;
    WRITE8(ADD32(GPR_U32(ctx, 4), 0x17Au), 0u); ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x60291Cu, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def game_callback_602930_gap_source():
    """Return the adjacent GAME return-only callback stub."""
    return r'''label_602930:
    {
        // Port fix: recover GAME return stub at 0x602930.
    const uint32_t jumpTarget = GPR_U32(ctx, 31);
    ctx->pc = 0x602934u; ctx->in_delay_slot = true; ctx->branch_pc = 0x602930u;
    ctx->in_delay_slot = false;
    ctx->pc = jumpTarget;
    #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
    (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x602930u, 0u,
                                       PS2Runtime::GuestBranchKind::Return, "JR $ra");
    return;
    #else
    return;
    #endif
    }
'''


def patch_game_callback_56c2f0_gap(text):
    if '        case 0x56c2f0u: {' in text:
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x56c2f0 GAME callback')
    recovered = '''        case 0x56c2f0u: {
            // The live GAME image clears the trailing state fields and returns a0.
            const uint32_t callbackPc = ctx->pc;
            ctx->pc = callbackPc;
            WRITE32(ADD32(GPR_U32(ctx, 4), 0x7cu), 0u);
            ctx->pc = callbackPc + 4u;
            SET_GPR_U64(ctx, 2, GPR_U64(ctx, 4));
            ctx->pc = callbackPc + 8u;
            WRITE32(ADD32(GPR_U32(ctx, 4), 0x84u), 0u);
            ctx->pc = callbackPc + 0xcu;
            WRITE32(ADD32(GPR_U32(ctx, 4), 0x88u), 0u);
            const uint32_t returnPc = callbackPc + 0x10u;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = returnPc + 4u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = returnPc;
            WRITE32(ADD32(GPR_U32(ctx, 4), 0x8cu), 0u);
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
            (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                               PS2Runtime::GuestBranchKind::Return, "JR $ra");
            #endif
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_return_stubs_56c410(text):
    if '        case 0x56c410u:' in text:
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x56c410 GAME return stubs')
    recovered = '''        case 0x56c410u:
        case 0x56c420u: {
            const uint32_t callbackPc = ctx->pc;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = callbackPc + 4u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = callbackPc;
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
            (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, callbackPc, 0u,
                                               PS2Runtime::GuestBranchKind::Return, "JR $ra");
            #endif
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_return_stubs_56e4e0(text):
    if '        case 0x56e4e0u:' in text:
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x56e4e0 GAME return stubs')
    recovered = '''        case 0x56e4e0u:
        case 0x56e4f0u: {
            const uint32_t callbackPc = ctx->pc;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = callbackPc + 4u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = callbackPc;
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
            (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, callbackPc, 0u,
                                               PS2Runtime::GuestBranchKind::Return, "JR $ra");
            #endif
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_return_stub_6042a0(text):
    if '        case 0x6042a0u: {' in text:
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x6042a0 GAME return stub')
    recovered = '''        case 0x6042a0u: {
            const uint32_t callbackPc = ctx->pc;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = callbackPc + 4u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = callbackPc;
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
            (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, callbackPc, 0u,
                                               PS2Runtime::GuestBranchKind::Return, "JR $ra");
            #endif
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_callbacks_5ce720(text):
    if '        case 0x5ce720u: {' in text:
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x5ce720 GAME callbacks')
    recovered = '''        case 0x5ce720u: {
            const uint32_t callbackPc = ctx->pc;
            SET_GPR_S32(ctx, 3, -1);
            const uint32_t returnPc = callbackPc + 4u;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = returnPc + 4u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = returnPc;
            WRITE32(ADD32(GPR_U32(ctx, 4), 0x21cu), GPR_U32(ctx, 3));
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
            (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                               PS2Runtime::GuestBranchKind::Return, "JR $ra");
            #endif
            return;
        }
        case 0x5ce730u: {
            const uint32_t callbackPc = ctx->pc;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = callbackPc + 4u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = callbackPc;
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
            (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, callbackPc, 0u,
                                               PS2Runtime::GuestBranchKind::Return, "JR $ra");
            #endif
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_callback_5fc730(text):
    if '        case 0x5fc730u: {' in text:
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x5fc730 GAME callback')
    recovered = '''        case 0x5fc730u: {
            ctx->pc = 0x5fc730u;
            SET_GPR_S32(ctx, 1, 0x6d0000u);
            ctx->pc = 0x5fc734u;
            SET_GPR_S32(ctx, 3, (int32_t)READ32(0x6cc6a0u));
            ctx->pc = 0x5fc738u;
            SET_GPR_S32(ctx, 3, (int32_t)READ32(ADD32(GPR_U32(ctx, 3), 0x28u)));
            const uint32_t returnPc = 0x5fc73cu;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = 0x5fc740u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = returnPc;
            WRITE32(ADD32(GPR_U32(ctx, 4), 0xa8u), GPR_U32(ctx, 3));
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
            (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                               PS2Runtime::GuestBranchKind::Return, "JR $ra");
            #endif
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_callback_5ef5d0(text):
    if '        case 0x5ef5d0u: {' in text:
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x5ef5d0 GAME callback')
    recovered = '''        case 0x5ef5d0u: {
            ctx->pc = 0x5ef5d0u;
            SET_GPR_ZE32(ctx, 3, (uint8_t)READ8(ADD32(GPR_U32(ctx, 4), 0x54u)));
            ctx->pc = 0x5ef5d4u;
            SET_GPR_S32(ctx, 1, 0x6d0000u);
            ctx->pc = 0x5ef5d8u;
            SET_GPR_S32(ctx, 2, (int32_t)READ32(ADD32(GPR_U32(ctx, 1), 0xffffffd8u)));
            ctx->pc = 0x5ef5dcu;
            SET_GPR_S32(ctx, 3, (int32_t)(GPR_U32(ctx, 3) << 2));
            ctx->pc = 0x5ef5e0u;
            SET_GPR_S32(ctx, 3, (int32_t)ADD32(GPR_U32(ctx, 3), GPR_U32(ctx, 2)));
            ctx->pc = 0x5ef5e4u;
            SET_GPR_S32(ctx, 2, (int32_t)READ32(ADD32(GPR_U32(ctx, 3), 0x568u)));
            ctx->pc = 0x5ef5e8u;
            SET_GPR_S32(ctx, 2, (int32_t)ADD32(GPR_U32(ctx, 2), 1u));
            ctx->pc = 0x5ef5f0u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = 0x5ef5ecu;
            WRITE32(ADD32(GPR_U32(ctx, 3), 0x568u), GPR_U32(ctx, 2));
            ctx->in_delay_slot = false;
            ctx->pc = 0x5ef880u;
            if (!runtime->dispatchGuestBranch(rdram, ctx, 0x5ef880u, 0x5ef5ecu, 0x5ef5f4u,
                                              PS2Runtime::GuestBranchKind::DirectJump, "J")) return;
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_callback_5f0080(text):
    if '        case 0x5f0080u: {' in text:
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x5f0080 GAME callback')
    recovered = '''        case 0x5f0080u: {
            // This live overlay block zeroes the 0x138-byte payload after the
            // object's eight-byte header, then returns the object in v0.
            if (READ32(0x5f0080u) != 0x7c800040u ||
                READ32(0x5f0084u) != 0x24860008u ||
                READ32(0x5f0120u) != 0x03e00008u) {
                throw std::runtime_error("Recovered callback bytes do not match at 0x5f0080");
            }
            const uint32_t object = GPR_U32(ctx, 4);
            ctx->pc = 0x5f0080u;
            for (uint32_t offset = 8u; offset < 0x140u; ++offset) {
                WRITE8(ADD32(object, offset), 0);
            }
            SET_GPR_ZE32(ctx, 1, 1u);
            SET_GPR_S32(ctx, 3, 0x138);
            SET_GPR_S32(ctx, 5, 0x138);
            SET_GPR_S32(ctx, 6, (int32_t)ADD32(object, 0x138u));
            SET_GPR_S32(ctx, 7, 0x130);
            const uint32_t returnPc = 0x5f0120u;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = 0x5f0124u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = returnPc;
            SET_GPR_U64(ctx, 2, (uint64_t)GPR_U64(ctx, 4) + (uint64_t)GPR_U64(ctx, 0));
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            if (!runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                              PS2Runtime::GuestBranchKind::Return, "JR $ra")) return;
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_callback_5f0070(text):
    if '        case 0x5f0070u: {' in text:
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x5f0070 GAME callback')
    recovered = '''        case 0x5f0070u: {
            // Overlay signature: JR $ra; daddu v0, a0, zero (delay slot).
            if (READ32(0x5f0070u) != 0x03e00008u ||
                READ32(0x5f0074u) != 0x0080102du) {
                throw std::runtime_error("Recovered callback bytes do not match at 0x5f0070");
            }
            const uint32_t returnPc = 0x5f0070u;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = 0x5f0074u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = returnPc;
            SET_GPR_U64(ctx, 2, (uint64_t)GPR_U64(ctx, 4) + (uint64_t)GPR_U64(ctx, 0));
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            if (!runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                              PS2Runtime::GuestBranchKind::Return, "JR $ra")) return;
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_callback_12d3d0(text):
    if '        case 0x12d3d0u: {' in text:
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x12d3d0 GAME callback')
    recovered = '''        case 0x12d3d0u: {
            // Live boot image: JR $ra; daddu v0, a0, zero (delay slot).
            if (READ32(0x12d3d0u) != 0x03e00008u ||
                READ32(0x12d3d4u) != 0x0080102du) {
                throw std::runtime_error("Recovered callback bytes do not match at 0x12d3d0");
            }
            const uint32_t returnPc = 0x12d3d0u;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = 0x12d3d4u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = returnPc;
            SET_GPR_U64(ctx, 2, (uint64_t)GPR_U64(ctx, 4) + (uint64_t)GPR_U64(ctx, 0));
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            if (!runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                              PS2Runtime::GuestBranchKind::Return, "JR $ra")) return;
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_callback_12d3c0(text):
    if '        case 0x12d3c0u: {' in text:
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x12d3c0 GAME callback')
    recovered = '''        case 0x12d3c0u: {
            // Live boot image: JR $ra; daddu v0, a0, zero (delay slot).
            if (READ32(0x12d3c0u) != 0x03e00008u ||
                READ32(0x12d3c4u) != 0x0080102du) {
                throw std::runtime_error("Recovered callback bytes do not match at 0x12d3c0");
            }
            const uint32_t returnPc = 0x12d3c0u;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = 0x12d3c4u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = returnPc;
            SET_GPR_U64(ctx, 2, (uint64_t)GPR_U64(ctx, 4) + (uint64_t)GPR_U64(ctx, 0));
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            if (!runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                              PS2Runtime::GuestBranchKind::Return, "JR $ra")) return;
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_callback_12d3b0(text):
    if '        case 0x12d3b0u: {' in text:
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x12d3b0 GAME callback')
    recovered = '''        case 0x12d3b0u: {
            // Live boot image: JR $ra; addiu sp, sp, 0x50 (delay slot).
            if (READ32(0x12d3b0u) != 0x03e00008u ||
                READ32(0x12d3b4u) != 0x27bd0050u) {
                throw std::runtime_error("Recovered callback bytes do not match at 0x12d3b0");
            }
            const uint32_t returnPc = 0x12d3b0u;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = 0x12d3b4u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = returnPc;
            SET_GPR_S32(ctx, 29, (int32_t)ADD32(GPR_U32(ctx, 29), 0x50u));
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            if (!runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                              PS2Runtime::GuestBranchKind::Return, "JR $ra")) return;
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_callback_12bbb0(text):
    if '        case 0x12bbb0u: {' in text:
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x12bbb0 GAME callback')
    recovered = '''        case 0x12bbb0u: {
            // This boot-image initializer clears object bytes 0x9c..0xbf,
            // sets its two ready fields, and clears the final field on return.
            if (READ32(0x12bbb0u) != 0x2486009cu ||
                READ32(0x12bbb4u) != 0x240300c0u ||
                READ32(0x12bc3cu) != 0x03e00008u ||
                READ32(0x12bc40u) != 0xac8000a8u) {
                throw std::runtime_error("Recovered callback bytes do not match at 0x12bbb0");
            }
            const uint32_t object = GPR_U32(ctx, 4);
            ctx->pc = 0x12bbb0u;
            for (uint32_t offset = 0x9cu; offset < 0xc0u; ++offset) {
                WRITE8(ADD32(object, offset), 0);
            }
            SET_GPR_ZE32(ctx, 1, 1u);
            SET_GPR_S32(ctx, 3, 1);
            SET_GPR_S32(ctx, 5, 0x24);
            SET_GPR_S32(ctx, 6, (int32_t)ADD32(object, 0xc0u));
            SET_GPR_S32(ctx, 7, 0x24);
            SET_GPR_S32(ctx, 8, 0x1c);
            WRITE8(ADD32(object, 0xa0u), 1);
            WRITE32(ADD32(object, 0xa4u), 1);
            const uint32_t returnPc = 0x12bc3cu;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = 0x12bc40u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = returnPc;
            WRITE32(ADD32(object, 0xa8u), 0);
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            if (!runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                              PS2Runtime::GuestBranchKind::Return, "JR $ra")) return;
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_callback_135a10(text):
    if '        case 0x135a10u: {' in text:
        return text
    marker = '        default: break;\n    }\n\n    ctx->pc = 0x5ef880u;'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x135a10 GAME callback')
    recovered = '''        case 0x135a10u: {
            // This boot-image virtual-call thunk loads the object's second-level
            // method pointer and tail-dispatches through t9.
            if (READ32(0x135a10u) != 0x8c990030u ||
                READ32(0x135a14u) != 0x8f390038u ||
                READ32(0x135a18u) != 0x03200008u ||
                READ32(0x135a1cu) != 0x00000000u) {
                throw std::runtime_error("Recovered callback bytes do not match at 0x135a10");
            }
            const uint32_t object = GPR_U32(ctx, 4);
            const uint32_t vtable = READ32(ADD32(object, 0x30u));
            const uint32_t target = READ32(ADD32(vtable, 0x38u));
            SET_GPR_S32(ctx, 25, (int32_t)target);
            ctx->pc = 0x135a1cu;
            ctx->in_delay_slot = true;
            ctx->branch_pc = 0x135a18u;
            ctx->in_delay_slot = false;
            ctx->pc = target;
            if (!runtime->dispatchGuestBranch(rdram, ctx, target, 0x135a18u, 0x135a20u,
                                              PS2Runtime::GuestBranchKind::IndirectJump,
                                              "JR $t9")) return;
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_callback_135a40(text):
    if '        case 0x135a40u: {' in text:
        return text
    marker = '        default: break;\n    }\n\n    ctx->pc = 0x5ef880u;'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x135a40 GAME callback')
    recovered = '''        case 0x135a40u: {
            // The boot-image method clears [this+0xb8,this+0xe0), sets its
            // ready byte, and copies the default (1,1,1,0) vector to +0xc0.
            if (READ32(0x135a40u) != 0x248600b8u ||
                READ32(0x135a44u) != 0x240300e0u ||
                READ32(0x135a58u) != 0x1020001bu ||
                READ32(0x135ae4u) != 0x7ba30000u ||
                READ32(0x135ae8u) != 0x7c8300c0u ||
                READ32(0x135aecu) != 0x03e00008u ||
                READ32(0x135af0u) != 0x27bd0010u) {
                throw std::runtime_error("Recovered callback bytes do not match at 0x135a40");
            }
            const uint32_t object = GPR_U32(ctx, 4);
            const uint32_t originalSp = GPR_U32(ctx, 29);
            const uint32_t localSp = ADD32(originalSp, 0xfffffff0u);
            ctx->pc = 0x135a40u;
            SET_GPR_S32(ctx, 6, (int32_t)ADD32(object, 0xb8u));
            SET_GPR_S32(ctx, 3, 0xe0);
            SET_GPR_S32(ctx, 5, 0x28);
            SET_GPR_S32(ctx, 29, (int32_t)localSp);
            SET_GPR_S32(ctx, 1, 1);
            SET_GPR_S32(ctx, 7, 0);
            for (uint32_t offset = 0xb8u; offset < 0xe0u; ++offset) {
                WRITE8(ADD32(object, offset), 0);
            }
            SET_GPR_S32(ctx, 8, 0x20);
            SET_GPR_S32(ctx, 3, 1);
            WRITE8(ADD32(object, 0xbcu), 1);
            SET_GPR_S32(ctx, 3, 0x3f800000);
            WRITE32(ADD32(localSp, 0x0cu), 0);
            WRITE32(localSp, 0x3f800000u);
            WRITE32(ADD32(localSp, 4u), 0x3f800000u);
            WRITE32(ADD32(localSp, 8u), 0x3f800000u);
            SET_GPR_VEC(ctx, 3, READ128(localSp));
            WRITE128(ADD32(object, 0xc0u), GPR_VEC(ctx, 3));
            SET_GPR_S32(ctx, 6, (int32_t)ADD32(object, 0xe0u));
            SET_GPR_S32(ctx, 5, 0x28);
            SET_GPR_S32(ctx, 7, 0x28);
            const uint32_t returnPc = 0x135aecu;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = 0x135af0u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = returnPc;
            SET_GPR_S32(ctx, 29, (int32_t)ADD32(GPR_U32(ctx, 29), 0x10u));
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            if (!runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                              PS2Runtime::GuestBranchKind::Return, "JR $ra")) return;
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_callback_6028f0_gap(text):
    cases = [
        ('        case 0x6028f0u: goto label_6028f0;\n',
         'Port fix: recover GAME callback at 0x6028f0.', game_callback_6028f0_gap_source),
        ('        case 0x602930u: goto label_602930;\n',
         'Port fix: recover GAME return stub at 0x602930.', game_callback_602930_gap_source),
    ]
    case_marker = '        case 0x6028c8u: goto label_6028c8;\n'
    new_cases = []
    new_blocks = []
    for case_line, marker, source in cases:
        if case_line not in text:
            new_cases.append(case_line)
        if marker not in text:
            new_blocks.append(source())
    if not new_cases and not new_blocks:
        return text
    if new_cases:
        if text.count(case_marker) != 1:
            raise ValueError('Could not add the 0x6028f0 GAME callback entries')
        text = text.replace(case_marker, case_marker+''.join(new_cases))
    close = text.rfind('\n}')
    if close < 0:
        raise ValueError('Could not extend the 0x602870 GAME host function')
    return text[:close]+'\n'+'\n'.join(new_blocks)+text[close:]


def patch_boot_runtime_return_stubs(text):
    """Recover tiny return stubs written into the live BOOT runtime image."""
    if '        case 0x1535a0u:' in text:
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the runtime BOOT return stubs')
    recovered = '''        case 0x153590u: {
            // The live loader image returns the address 0x362190 from this veneer.
            const uint32_t callbackPc = ctx->pc;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            SET_GPR_S32(ctx, 2, (int32_t)(0x36u << 16));
            ctx->pc = callbackPc + 4u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = callbackPc;
            SET_GPR_S32(ctx, 2, (int32_t)ADD32(GPR_U32(ctx, 2), 0x2190u));
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
            (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, callbackPc, 0u,
                                               PS2Runtime::GuestBranchKind::Return, "JR $ra");
            #endif
            return;
        }
        case 0x1535a0u:
        case 0x1535b0u:
        case 0x1535c0u: {
            // The live loader image contains these return-2 veneers.
            const uint32_t callbackPc = ctx->pc;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = callbackPc + 4u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = callbackPc;
            SET_GPR_S32(ctx, 2, 2);
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
            (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, callbackPc, 0u,
                                               PS2Runtime::GuestBranchKind::Return, "JR $ra");
            #endif
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_boot_callback_144da0(text):
    if '        case 0x144da0u: {' in text:
        return text
    marker = '        case 0x144d7cu: goto label_144d7c;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x144da0 BOOT callback')
    recovered = '''        case 0x144da0u: {
            // This compact boot routine advances a 32-byte span in two
            // 16-byte steps, then returns the original object in v0.
            if (READ32(0x144da0u) != 0x0080282du ||
                READ32(0x144da4u) != 0x24830020u ||
                READ32(0x144dc4u) != 0x03e00008u ||
                READ32(0x144dc8u) != 0x0080102du) {
                throw std::runtime_error("Recovered callback bytes do not match at 0x144da0");
            }
            const uint32_t object = GPR_U32(ctx, 4);
            const uint32_t end = ADD32(object, 0x20u);
            ctx->pc = 0x144da0u;
            SET_GPR_U64(ctx, 5, GPR_U64(ctx, 4));
            SET_GPR_S32(ctx, 3, (int32_t)end);
            for (uint32_t cursor = object;;) {
                ctx->pc = 0x144da8u;
                cursor = ADD32(cursor, 0x10u);
                SET_GPR_S32(ctx, 5, (int32_t)cursor);
                const bool less = cursor < end;
                SET_GPR_ZE32(ctx, 2, less ? 1u : 0u);
                ctx->pc = 0x144dbc;
                ctx->in_delay_slot = true;
                ctx->branch_pc = 0x144dbc;
                ctx->in_delay_slot = false;
                if (!less) break;
            }
            const uint32_t returnPc = 0x144dc4u;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = 0x144dc8u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = returnPc;
            SET_GPR_U64(ctx, 2, GPR_U64(ctx, 4));
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            if (!runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                              PS2Runtime::GuestBranchKind::Return, "JR $ra")) return;
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_boot_callback_144e10(text):
    marker = 'Port fix: recover the boot object initializer callback at 0x144e10.'
    if marker in text:
        return text
    case_marker = '        case 0x144df8u: goto label_144df8;\n'
    if text.count(case_marker) != 1:
        raise ValueError('Could not add the 0x144e10 BOOT callback')
    text = text.replace(case_marker, case_marker +
                        '        case 0x144e10u: goto label_144e10;\n', 1)

    recovered = '''
label_144e10:
    {
        // ''' + marker + '''
        if (READ32(0x144E10u) != 0x248600E8u ||
            READ32(0x144E14u) != 0x240301E0u ||
            READ32(0x144E20u) != 0x0005082Au ||
            READ32(0x144E94u) != 0x03E00008u ||
            READ32(0x144E98u) != 0xA08300ECu)
            throw std::runtime_error("Recovered callback bytes do not match at 0x144E10");

        const uint32_t object = GPR_U32(ctx, 4);
        if (object == 0u || object > 0x02000000u - 0x1E0u)
            return;

        // The guest routine zeroes object[0xe8..0x1df], then sets its
        // initialized byte at object+0xec in the JR delay slot.
        for (uint32_t offset = 0xE8u; offset < 0x1E0u; ++offset)
            WRITE8(ADD32(object, offset), 0u);

        ctx->pc = 0x144E90u;
        SET_GPR_S32(ctx, 3, 1);
        const uint32_t returnPc = 0x144E94u;
        const uint32_t jumpTarget = GPR_U32(ctx, 31);
        ctx->pc = 0x144E98u;
        ctx->in_delay_slot = true;
        ctx->branch_pc = returnPc;
        WRITE8(ADD32(object, 0xECu), 1u);
        ctx->in_delay_slot = false;
        ctx->pc = jumpTarget;
        #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
        (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                           PS2Runtime::GuestBranchKind::Return, "JR $ra");
        #endif
        return;
    }
'''
    close = text.rfind('\n}')
    if close < 0:
        raise ValueError('Could not extend the 0x144e10 BOOT callback')
    return text[:close] + recovered + text[close:]


def patch_boot_callback_15da20(text):
    marker = 'Port fix: recover the dynamic object thunk and initializer at 0x15da20.'
    if marker in text:
        return text
    case_marker = '        case 0x144e10u: goto label_144e10;\n'
    if text.count(case_marker) != 1:
        raise ValueError('Could not add the 0x15da20 BOOT callbacks')
    text = text.replace(case_marker, case_marker +
                        '        case 0x15da20u: goto label_15da20;\n'
                        '        case 0x15da50u: goto label_15da50;\n', 1)

    recovered = '''
label_15da20:
    {
        // ''' + marker + '''
        if (READ32(0x15DA20u) != 0x8C990030u ||
            READ32(0x15DA24u) != 0x8F390038u ||
            READ32(0x15DA28u) != 0x03200008u ||
            READ32(0x15DA2Cu) != 0u)
            throw std::runtime_error("Recovered callback bytes do not match at 0x15DA20");

        const uint32_t object = GPR_U32(ctx, 4);
        if (object == 0u || object > 0x02000000u - 0x30u)
            return;
        const uint32_t vtable = READ32(ADD32(object, 0x30u));
        if (vtable == 0u || vtable > 0x02000000u - 0x3Cu)
            return;
        const uint32_t jumpTarget = READ32(ADD32(vtable, 0x38u));
        if (jumpTarget == 0u || jumpTarget > 0x02000000u - 4u)
            return;

        ctx->pc = 0x15DA20u;
        SET_GPR_S32(ctx, 25, (int32_t)vtable);
        ctx->pc = 0x15DA24u;
        SET_GPR_S32(ctx, 25, (int32_t)jumpTarget);
        ctx->pc = 0x15DA28u;
        ctx->in_delay_slot = true;
        ctx->branch_pc = 0x15DA28u;
        ctx->pc = 0x15DA2Cu;
        ctx->in_delay_slot = false;
        ctx->pc = jumpTarget;
        #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
        (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, 0x15DA28u, 0u,
                                           PS2Runtime::GuestBranchKind::IndirectJump, "JR $t9");
        #endif
        return;
    }
label_15da50:
    {
        if (READ32(0x15DA50u) != 0x2486004Cu ||
            READ32(0x15DA54u) != 0x24030080u ||
            READ32(0x15DAD0u) != 0x24030001u ||
            READ32(0x15DAD4u) != 0x03E00008u ||
            READ32(0x15DAD8u) != 0xA0830050u)
            throw std::runtime_error("Recovered callback bytes do not match at 0x15DA50");

        const uint32_t object = GPR_U32(ctx, 4);
        if (object == 0u || object > 0x02000000u - 0x80u)
            return;
        for (uint32_t offset = 0x4Cu; offset < 0x80u; ++offset)
            WRITE8(ADD32(object, offset), 0u);

        ctx->pc = 0x15DAD0u;
        SET_GPR_S32(ctx, 3, 1);
        const uint32_t returnPc = 0x15DAD4u;
        const uint32_t jumpTarget = GPR_U32(ctx, 31);
        ctx->pc = 0x15DAD8u;
        ctx->in_delay_slot = true;
        ctx->branch_pc = returnPc;
        WRITE8(ADD32(object, 0x50u), 1u);
        ctx->in_delay_slot = false;
        ctx->pc = jumpTarget;
        #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
        (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                           PS2Runtime::GuestBranchKind::Return, "JR $ra");
        #endif
        return;
    }
'''
    close = text.rfind('\n}')
    if close < 0:
        raise ValueError('Could not extend the 0x15da20 BOOT callbacks')
    return text[:close] + recovered + text[close:]


def patch_boot_callback_12b530(text):
    marker = 'Port fix: recover the boot return stub at 0x12b530.'
    if marker in text:
        return text
    case_marker = '        case 0x12b51cu: goto label_12b51c;\n'
    if text.count(case_marker) != 1:
        raise ValueError('Could not add the 0x12b530 BOOT callback')
    text = text.replace(case_marker, case_marker +
                        '        case 0x12b530u: goto label_12b530;\n', 1)

    recovered = '''
label_12b530:
    {
        // ''' + marker + '''
        if (READ32(0x12B530u) != 0x03E00008u || READ32(0x12B534u) != 0u)
            throw std::runtime_error("Recovered callback bytes do not match at 0x12B530");

        const uint32_t returnPc = 0x12B530u;
        const uint32_t jumpTarget = GPR_U32(ctx, 31);
        ctx->pc = returnPc;
        ctx->pc = 0x12B534u;
        ctx->in_delay_slot = true;
        ctx->branch_pc = returnPc;
        ctx->in_delay_slot = false;
        ctx->pc = jumpTarget;
        #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
        (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, returnPc, 0u,
                                           PS2Runtime::GuestBranchKind::Return, "JR $ra");
        #endif
        return;
    }
'''
    close = text.rfind('\n}')
    if close < 0:
        raise ValueError('Could not extend the 0x12b530 BOOT callback')
    return text[:close] + recovered + text[close:]


def patch_boot_dynamic_return_stubs(text):
    if all(f'        case 0x{address}u:' in text
           for address in ('1448f0', '144900', '144910', '144920')):
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the runtime BOOT return stubs near 0x1448f0')
    recovered = '''        case 0x1448f0u: {
            const uint32_t callbackPc = ctx->pc;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            SET_GPR_S32(ctx, 2, (int32_t)(0x36u << 16));
            ctx->pc = callbackPc + 4u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = callbackPc;
            SET_GPR_S32(ctx, 2, (int32_t)ADD32(GPR_U32(ctx, 2), 0x21d0u));
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
            (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, callbackPc, 0u,
                                               PS2Runtime::GuestBranchKind::Return, "JR $ra");
            #endif
            return;
        }
        case 0x144900u: {
            const uint32_t callbackPc = ctx->pc;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = callbackPc + 4u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = callbackPc;
            SET_GPR_S32(ctx, 2, 2);
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
            (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, callbackPc, 0u,
                                               PS2Runtime::GuestBranchKind::Return, "JR $ra");
            #endif
            return;
        }
        case 0x144910u:
        case 0x144920u: {
            const uint32_t callbackPc = ctx->pc;
            const uint32_t jumpTarget = GPR_U32(ctx, 31);
            ctx->pc = callbackPc + 4u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = callbackPc;
            SET_GPR_S32(ctx, 2, 6);
            ctx->in_delay_slot = false;
            ctx->pc = jumpTarget;
            #if defined(PS2X_STRICT_RETURN_DIAGNOSTICS) && PS2X_STRICT_RETURN_DIAGNOSTICS
            (void)runtime->dispatchGuestBranch(rdram, ctx, jumpTarget, callbackPc, 0u,
                                               PS2Runtime::GuestBranchKind::Return, "JR $ra");
            #endif
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_boot_jump_13c500_gap(text):
    if '        case 0x13c500u: {' in text:
        return text
    marker = '        default: break;\n'
    if text.count(marker) != 1:
        raise ValueError('Could not add the 0x13c500 BOOT jump veneer')
    recovered = '''        case 0x13c500u: {
            // The runtime BOOT veneer jumps into the SYSTEM callback at 0x26d990.
            ctx->pc = 0x13c504u;
            ctx->in_delay_slot = true;
            ctx->branch_pc = 0x13c500u;
            SET_GPR_S32(ctx, 5, (int32_t)(GPR_U32(ctx, 5) << 1));
            ctx->in_delay_slot = false;
            ctx->pc = 0x26d990u;
            if (!runtime->dispatchGuestBranch(rdram, ctx, 0x26d990u, 0x13c500u, 0x13c508u,
                                              PS2Runtime::GuestBranchKind::DirectJump, "J")) return;
            return;
        }
'''
    return text.replace(marker, recovered+marker, 1)


def patch_game_initializer_gap(text):
    gaps = [
        ('        case 0x6cbb80u: goto label_6cbb80;\n',
         'Port fix: recover GAME initializer at 0x6cbb80.',
         game_initializer_gap_source),
        ('        case 0x6cbc10u: goto label_6cbc10;\n',
         'Port fix: recover GAME constructor at 0x6cbc10.',
         game_secondary_initializer_gap_source),
        ('        case 0x56c030u: goto label_56c030;\n',
         'Port fix: recover GAME callback at 0x56c030.',
         game_callback_56c030_gap_source),
        ('        case 0x56c050u: goto label_56c050;\n',
         'Port fix: recover GAME callback at 0x56c050.',
         game_callback_56c050_gap_source),
        ('        case 0x6cbdb0u: goto label_6cbdb0;\n',
         'Port fix: recover GAME constructor at 0x6cbdb0.',
         game_constructor_6cbdb0_gap_source),
        ('        case 0x6cbe90u: goto label_6cbe90;\n',
         'Port fix: recover GAME constructor at 0x6cbe90.',
         game_constructor_6cbe90_gap_source),
        ('        case 0x6cbf20u: goto label_6cbf20;\n',
         'Port fix: recover GAME constructor at 0x6cbf20.',
         game_constructor_6cbf20_gap_source),
        ('        case 0x6cbf80u: goto label_6cbf80;\n',
         'Port fix: recover GAME constructor at 0x6cbf80.',
         game_constructor_6cbf80_gap_source),
        ('        case 0x6cbfe0u: goto label_6cbfe0;\n',
         'Port fix: recover GAME constructor at 0x6cbfe0.',
         game_constructor_6cbfe0_gap_source),
        ('        case 0x6cc050u: goto label_6cc050;\n',
         'Port fix: recover GAME constructor at 0x6cc050.',
         game_constructor_6cc050_gap_source),
        ('        case 0x6cc060u: goto label_6cc060;\n',
         'Port fix: recover GAME constructor at 0x6cc060.',
         game_constructor_6cc060_gap_source),
        ('        case 0x6cc090u: goto label_6cc090;\n',
         'Port fix: recover GAME constructor at 0x6cc090.',
         game_constructor_6cc090_gap_source),
        ('        case 0x6cc0f0u: goto label_6cc0f0;\n',
         'Port fix: recover GAME constructor at 0x6cc0f0.',
         game_constructor_6cc0f0_gap_source),
        ('        case 0x6cc5c0u: goto label_6cc5c0;\n',
         'Port fix: recover GAME constructor at 0x6cc5c0.',
         game_constructor_6cc5c0_gap_source),
    ]
    case_marker = '        case 0x686facu: goto label_686fac;\n'
    new_cases = []
    new_blocks = []
    for case_line, marker, source in gaps:
        if case_line not in text:
            new_cases.append(case_line)
        if marker not in text:
            new_blocks.append(source())
    if not new_cases and not new_blocks:
        return text
    if new_cases:
        if text.count(case_marker) != 1:
            raise ValueError('Could not add the GAME initializer entries')
        text = text.replace(case_marker, case_marker+''.join(new_cases))
    close = text.rfind('\n}')
    if close < 0:
        raise ValueError('Could not extend the GAME initializer host function')
    return text[:close]+'\n'+'\n'.join(new_blocks)+text[close:]


def stage(boot, system, output, extra_overlays=None, *, original_frustum=False):
    output.mkdir(parents=True, exist_ok=True)
    declarations = set()
    tables = {}
    components = [('boot', boot), ('system', system)] + list((extra_overlays or {}).items())
    for tag, source in components:
        destination = output/tag
        destination.mkdir(exist_ok=True)
        for header in ['ps2_recompiled_functions.h', 'ps2_recompiled_stubs.h']:
            if tag in ('onmn', 'boot_callbacks') or tag.endswith('_init'):
                # Keep this large late-added overlay's prototypes local, so it
                # can compile independently of the existing boot/overlay PCH.
                content=(source/header).read_text()
                content=content.replace('PS2_RECOMPILED_','HOTSHOTS_'+tag.upper()+'_')
                write_changed(destination/header,content)
            else:
                declarations.update(re.findall(r'^void .*?;', (source/header).read_text(), re.M))
        if destination.resolve().parent != output.resolve():
            raise ValueError('Unsafe component destination')
        owned_names = {path.name for path in source.glob('*.cpp') if path.name != 'register_functions.cpp'}
        if tag == 'boot_callbacks':
            # The recompiler requires the ELF entry in a supplement map, but
            # the base boot translation already defines that function.
            owned_names = {name for name in owned_names if not name.startswith('entry_')}
        for old in destination.glob('*.cpp'):
            if old.name not in owned_names: old.unlink()
        for path in source.glob('*.cpp'):
            if path.name in owned_names:
                text = patch_vu0_semantics(upgrade_signed_branches(path.read_text(encoding='utf-8')))
                if tag == 'system' and path.name == MEMORY_CARD_TEXT_SOURCE:
                    text = patch_memory_card_text_scale(text)
                if tag == 'system' and path.name == GEOMETRY_TRANSFORM_SOURCE:
                    text = patch_empty_geometry_transform(text)
                if tag == 'offmn' and path.name == OFFMN_CALLBACK_GAP_SOURCE:
                    text = patch_offmn_callback_gap(text)
                    text = patch_offmn_return_gap(text)
                if tag == 'offmn' and path.name == OFFMN_SELECTOR_GAP_SOURCE:
                    text = patch_offmn_selector_gap(text)
                if tag == 'game' and path.name == GAME_INITIALIZER_HOST_SOURCE:
                    text = patch_game_initializer_gap(text)
                if tag == 'game' and path.name == GAME_CALLBACK_65E510_HOST_SOURCE:
                    text = patch_game_callback_65e510_gap(text)
                    text = patch_game_callback_65e5c0_gap(text)
                if tag == 'game' and path.name == GAME_CALLBACK_540ED0_HOST_SOURCE:
                    text = patch_game_callback_540ed0_gap(text)
                if tag == 'game' and path.name == GAME_CALLBACK_5930F0_HOST_SOURCE:
                    text = patch_game_callback_5930f0_gap(text)
                if tag == 'game' and path.name == GAME_CALLBACK_6028F0_HOST_SOURCE:
                    text = patch_game_callback_6028f0_gap(text)
                if tag == 'game' and path.name == GAME_CALLBACK_56C2F0_HOST_SOURCE:
                    text = patch_game_callback_56c2f0_gap(text)
                if tag == 'game' and path.name == GAME_CALLBACK_56C410_HOST_SOURCE:
                    text = patch_game_return_stubs_56c410(text)
                if tag == 'game' and path.name == GAME_CALLBACK_56E4E0_HOST_SOURCE:
                    text = patch_game_return_stubs_56e4e0(text)
                if tag == 'game' and path.name == GAME_CALLBACK_6042A0_HOST_SOURCE:
                    text = patch_game_return_stub_6042a0(text)
                if tag == 'game' and path.name == GAME_CALLBACK_5CE720_HOST_SOURCE:
                    text = patch_game_callbacks_5ce720(text)
                if tag == 'game' and path.name == GAME_CALLBACK_5FC730_HOST_SOURCE:
                    text = patch_game_callback_5fc730(text)
                if tag == 'game' and path.name == GAME_CALLBACK_5EF5D0_HOST_SOURCE:
                    text = patch_game_callback_5ef5d0(text)
                    text = patch_game_callback_5f0080(text)
                    text = patch_game_callback_5f0070(text)
                    text = patch_game_callback_12d3d0(text)
                    text = patch_game_callback_12d3c0(text)
                    text = patch_game_callback_12d3b0(text)
                    text = patch_game_callback_12bbb0(text)
                    text = patch_game_callback_135a10(text)
                    text = patch_game_callback_135a40(text)
                if tag == 'game' and path.name == 'game_FUN_0065e4b0_0x65e4b0.cpp':
                    text = patch_game_callback_59ad00_59ad10(text)
                if tag == 'boot' and path.name == 'FUN_00153530_0x153530.cpp':
                    text = patch_boot_runtime_return_stubs(text)
                if tag == 'boot' and path.name == BOOT_CALLBACK_144910_HOST_SOURCE:
                    text = patch_boot_dynamic_return_stubs(text)
                if tag == 'boot' and path.name == BOOT_CALLBACK_13C500_HOST_SOURCE:
                    text = patch_boot_jump_13c500_gap(text)
                if tag == 'boot' and path.name == 'FUN_00144d30_0x144d30.cpp':
                    text = patch_boot_callback_144da0(text)
                if tag == 'boot' and path.name == 'FUN_00144dd0_0x144dd0.cpp':
                    text = patch_boot_callback_144e10(text)
                    text = patch_boot_callback_15da20(text)
                if tag == 'boot' and path.name == 'FUN_0012b4d0_0x12b4d0.cpp':
                    text = patch_boot_callback_12b530(text)
                if tag == 'system' and path.name == FRUSTUM_SOURCE and not original_frustum:
                    text = patch_widescreen_frustum(text)
                write_changed(destination/path.name, text)
        registration = (source/'register_functions.cpp').read_text()
        tables[tag] = re.findall(r'g_ps2RecompiledFunctionTable\[\d+\] = (\w+); // (0x[0-9a-fA-F]+)', registration)
        if tag == 'boot':
            tables[tag].append(('FUN_00144dd0_0x144dd0', '0x144E10'))
            tables[tag].append(('FUN_00144dd0_0x144dd0', '0x15DA20'))
            tables[tag].append(('FUN_00144dd0_0x144dd0', '0x15DA50'))
            tables[tag].append(('FUN_0012b4d0_0x12b4d0', '0x12B530'))
        if tag == 'offmn':
            tables[tag].append(('offmn_FUN_0059bac0_0x59bac0', '0x59BB50'))
            tables[tag].append(('offmn_FUN_0059bac0_0x59bac0', '0x5A2680'))
            tables[tag].append(('offmn_FUN_0059cb30_0x59cb30', '0x59CD70'))
        if tag == 'game':
            tables[tag].append(('game_FUN_00686f80_0x686f80', '0x6CBB80'))
            tables[tag].append(('game_FUN_00686f80_0x686f80', '0x6CBC10'))
            tables[tag].append(('game_FUN_00686f80_0x686f80', '0x56C030'))
            tables[tag].append(('game_FUN_00686f80_0x686f80', '0x56C050'))
            tables[tag].append(('game_FUN_00686f80_0x686f80', '0x6CBDB0'))
            tables[tag].append(('game_FUN_00686f80_0x686f80', '0x6CBE90'))
            tables[tag].append(('game_FUN_00686f80_0x686f80', '0x6CBF20'))
            tables[tag].append(('game_FUN_00686f80_0x686f80', '0x6CBF80'))
            tables[tag].append(('game_FUN_00686f80_0x686f80', '0x6CBFE0'))
            tables[tag].append(('game_FUN_00686f80_0x686f80', '0x6CC050'))
            tables[tag].append(('game_FUN_00686f80_0x686f80', '0x6CC060'))
            tables[tag].append(('game_FUN_00686f80_0x686f80', '0x6CC090'))
            tables[tag].append(('game_FUN_00686f80_0x686f80', '0x6CC0F0'))
            tables[tag].append(('game_FUN_00686f80_0x686f80', '0x6CC5C0'))
            tables[tag].append(('game_FUN_0065e4b0_0x65e4b0', '0x65E510'))
            tables[tag].append(('game_FUN_0065e4b0_0x65e4b0', '0x65E5C0'))
            tables[tag].append(('game_FUN_0065e4b0_0x65e4b0', '0x59AD00'))
            tables[tag].append(('game_FUN_0065e4b0_0x65e4b0', '0x59AD10'))
            tables[tag].append(('game_FUN_00540e20_0x540e20', '0x540ED0'))
            tables[tag].append(('game_FUN_00593090_0x593090', '0x5930F0'))
            tables[tag].append(('game_FUN_00602870_0x602870', '0x6028F0'))
            tables[tag].append(('game_FUN_00602870_0x602870', '0x602930'))
            tables[tag].append(('game_FUN_0056c290_0x56c290', '0x56C2F0'))
            tables[tag].append(('game_FUN_0056c3a0_0x56c3a0', '0x56C410'))
            tables[tag].append(('game_FUN_0056c3a0_0x56c3a0', '0x56C420'))
            tables[tag].append(('game_FUN_0056e500_0x56e500', '0x56E4E0'))
            tables[tag].append(('game_FUN_0056e500_0x56e500', '0x56E4F0'))
            tables[tag].append(('game_FUN_006042b0_0x6042b0', '0x6042A0'))
            tables[tag].append(('game_FUN_005ce740_0x5ce740', '0x5CE720'))
            tables[tag].append(('game_FUN_005ce740_0x5ce740', '0x5CE730'))
            tables[tag].append(('game_FUN_005fc750_0x5fc750', '0x5FC730'))
            tables[tag].append(('game_FUN_005ef880_0x5ef880', '0x5EF5D0'))
            tables[tag].append(('game_FUN_005ef880_0x5ef880', '0x5F0080'))
            tables[tag].append(('game_FUN_005ef880_0x5ef880', '0x5F0070'))
        if tag == 'boot':
            for address in ('0x153590', '0x1535A0', '0x1535B0', '0x1535C0'):
                tables[tag].append(('FUN_00153530_0x153530', address))
            for address in ('0x1448F0', '0x144900', '0x144910', '0x144920'):
                tables[tag].append(('FUN_00144930_0x144930', address))
            tables[tag].append(('FUN_0013c440_0x13c440', '0x13C500'))
            if extra_overlays and 'game' in extra_overlays:
                for address in ('0x12D3D0', '0x12D3C0', '0x12D3B0', '0x12BBB0', '0x135A10', '0x135A40'):
                    tables[tag].append(('game_FUN_005ef880_0x5ef880', address))
            tables[tag].append(('FUN_00144d30_0x144d30', '0x144DA0'))
        if tag == 'boot_callbacks':
            tables[tag] = [(function, address) for function, address in tables[tag]
                           if not function.startswith('entry_')]
        if not tables[tag]:
            raise ValueError('No dispatch entries found for '+tag)
    if not (output/'system'/MEMORY_CARD_TEXT_SOURCE).exists():
        raise ValueError('SYSTEM translation is missing the memory-card text routine')
    # A component staged by an earlier run but omitted now would otherwise
    # still be globbed into the build without any dispatch entries.
    for stale in set(OPTIONAL_TAGS) - set(tables):
        directory = output/stale
        if directory.is_dir() and directory.resolve().parent == output.resolve():
            shutil.rmtree(directory)
    write_changed(output/'ps2_recompiled_functions.h',
        '#pragma once\n#include <cstdint>\nstruct R5900Context;\nclass PS2Runtime;\n' +
        '\n'.join(sorted(declarations))+'\n')
    write_changed(output/'ps2_recompiled_stubs.h', '#pragma once\n#include "ps2_recompiled_functions.h"\n')
    lines = ['#include "ps2_runtime.h"', '#include "ps2_runtime_macros.h"',
             '#include "ps2_recompiled_functions.h"', '#include "ps2_stubs.h"', '#include <cstring>', '#include <iostream>',
             '#include <stdexcept>',
             'extern const uint32_t g_ps2RecompiledFunctionTableBase = 0x100000u;',
             'extern const uint32_t g_ps2RecompiledFunctionTableEnd = 0x800000u;',
             'extern const uint32_t g_ps2RecompiledFunctionTableSlotCount = 0x1C0000u;',
             'PS2Runtime::RecompiledFunction g_ps2RecompiledFunctionTable[0x1C0000u] = {};']
    for tag in tables:
        if tag in ('onmn', 'boot_callbacks') or tag.endswith('_init'): lines.insert(3,f'#include "{tag}/ps2_recompiled_functions.h"')
    for tag, entries in tables.items():
        runs=[]
        for function, address in entries:
            pc=int(address,16)
            if runs and runs[-1][2]==function and runs[-1][1]==pc: runs[-1][1]=pc+4
            else: runs.append([pc,pc+4,function])
        # Compression preserves registration order, including any overwrites.
        assert [(function,pc) for begin,end,function in runs for pc in range(begin,end,4)] == [(function,int(address,16)) for function,address in entries]
        lines.append('static const struct { uint32_t begin,end; PS2Runtime::RecompiledFunction function; } '+tag+'Entries[] = {')
        for begin,end,function in runs:
            lines.append(f' {{0x{begin:X}u, 0x{end:X}u, {function}}},')
        lines.append('};')
        lines.append('static void install_'+tag+'() {')
        lines.append(' for (const auto& entry : '+tag+'Entries) for (uint32_t pc=entry.begin; pc<entry.end; pc+=4) g_ps2RecompiledFunctionTable[(pc-0x100000u)/4] = entry.function;')
        lines.append('}')
    # Run the original loader-finalization function after installing the new
    # dispatch entries, so its constructor loop can invoke the translated code.
    cases = []
    identities = {'system':(1,0x22cc80,0x53cd80), 'menu':(3,0x53cd80,0x6d1d00),
                  'game':(4,0x53cd80,0x6d1d00), 'movie':(5,0x53cd80,0x6d1d00),
                  'offmn':(7,0x55fb80,0x6d1d00), 'onmn':(8,0x55fb80,0x6d1d00)}
    for tag in tables:
        if tag in ('boot','boot_callbacks','menu_callbacks') or tag.endswith('_init'): continue
        identity, base, end = identities[tag]
        supplement = f' install_{tag}_init();' if tag+'_init' in tables else ''
        if tag == 'system':
            supplement += ' install_native_system_hooks();'
        elif tag == 'movie':
            supplement += ' install_native_movie();'
        install = f'install_{tag}();{supplement}'
        if tag == 'menu' and 'menu_callbacks' in tables:
            # MENU contains three callable MIPS routines in its .data section.
            # Install their translations after the regular MENU text map.
            install = 'install_menu(); install_menu_callbacks();' + supplement
        cases.append(f'case {identity}: if (address != 0x{base:X}u) throw std::runtime_error("Wrong overlay destination"); '
                     f'for (uint32_t pc=0x{base:X}u; pc<0x{end:X}u; pc+=4) g_ps2RecompiledFunctionTable[(pc-0x100000u)/4]=nullptr; '
                     f'{install} break;')
    lines += [r'''
static void finish_overlay(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) {
    const uint32_t address = GPR_U32(ctx, 4);
    uint32_t magic = 0, id = 0, destination = 0;
    if (address > 0x02000000u-64u) throw std::runtime_error("Overlay header outside EE RAM");
    std::memcpy(&magic, rdram+address, 4);
    std::memcpy(&id, rdram+address+4, 4);
    std::memcpy(&destination, rdram+address+8, 4);
    if (magic != 0x336F574Du || destination != address)
        throw std::runtime_error("Unexpected MWo3 overlay header");
    std::cerr << "[hotshots] activate overlay id=" << id << " at 0x" << std::hex << address << std::dec << std::endl;
    switch (id) {
'''+'\n'.join(cases)+r'''
    default: throw std::runtime_error("Overlay translation has not been installed for this ID yet");
    }
    FUN_00100a50_0x100a50(rdram, ctx, runtime);
    std::cerr << "[hotshots] overlay initialization returned pc=0x" << std::hex << ctx->pc
              << " ra=0x" << GPR_U32(ctx,31) << " v0=0x" << GPR_U32(ctx,2)
              << " a0=0x" << GPR_U32(ctx,4) << " a1=0x" << GPR_U32(ctx,5)
              << std::dec << std::endl;
}
// _InitSys patches/scans a real PS2 kernel for timer, alarm, thread, ExecPS2
// and TLB support. The host runtime initializes and owns these facilities.
// Calling that ROM patcher against empty guest kernel memory cannot work.
static void host_kernel_init(uint8_t*, R5900Context* ctx, PS2Runtime*) {
    std::cerr << "[hotshots] using host EE kernel initialization" << std::endl;
    SET_GPR_S32(ctx,2,0);
    ctx->pc = GPR_U32(ctx,31);
}
static void host_sif_get_sreg(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) {
    // This SDK getter is a direct load in the original executable, so symbol
    // inference did not identify it. Use the host InitCmd register storage.
    ps2_stubs::sceSifGetSreg(rdram,ctx,runtime);
    ctx->pc=GPR_U32(ctx,31);
}
static void boot_callback_135660(uint8_t*, R5900Context* ctx, PS2Runtime*) {
    // The SYSTEM callback table points at this boot-ROM leaf, whose only
    // instruction is `jr ra` (verified in the SYSTEM callback disassembly).
    ctx->pc=GPR_U32(ctx,31);
}
static void boot_main(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) {
    // SetupThread's native implementation does not populate the CRT argument
    // area. Supply the original disc boot identity so the loader selects ZZBIN.
    if (GPR_U32(ctx,4) == 0) {
        constexpr uint32_t argc=1, argv=0x1f8e84u, string=0x1f8ea0u, zero=0;
        constexpr char name[] = "cdrom0:\\SCUS_974.01;1";
        std::memcpy(rdram+0x1f8e80u,&argc,4);
        std::memcpy(rdram+argv,&string,4);
        std::memcpy(rdram+argv+4,&zero,4);
        std::memcpy(rdram+string,name,sizeof(name));
        SET_GPR_U32(ctx,4,argc); SET_GPR_U32(ctx,5,argv);
    }
    FUN_00100230_0x100230(rdram,ctx,runtime);
}
namespace {
template<PS2Runtime::RecompiledFunction Function, uint32_t Address>
void trace_boot(uint8_t* rdram, R5900Context* ctx, PS2Runtime* runtime) {
    static uint64_t visits = 0;
    ++visits;
    static const bool traceRegistry = std::getenv("HOTSHOTS_TRACE_CALLBACK_REGISTRY") != nullptr;
    static const bool traceExitPath = std::getenv("HOTSHOTS_TRACE_THREAD_EXIT_PATH") != nullptr;
    if constexpr (Address == 0x122510u || Address == 0x122590u ||
                  Address == 0x122700u || Address == 0x122720u) {
        if (traceRegistry &&
            ((Address == 0x122590u && GPR_U32(ctx, 5) == 6u) ||
             (Address == 0x122700u && GPR_U32(ctx, 4) == 6u) ||
             Address == 0x122510u || Address == 0x122720u)) {
            std::cerr << "[hotshots:callback-registry] phase=enter address=0x" << std::hex << Address
                      << " pc=0x" << ctx->pc << " ra=0x" << GPR_U32(ctx,31)
                      << " a0=0x" << GPR_U32(ctx,4) << " a1=0x" << GPR_U32(ctx,5)
                      << " a2=0x" << GPR_U32(ctx,6) << " v0=0x" << GPR_U32(ctx,2)
                      << std::dec << std::endl;
        }
    }
    if constexpr (Address == 0x1045f0u || Address == 0x1045f8u || Address == 0x104610u ||
                  Address == 0x1227e8u || Address == 0x122788u || Address == 0x11b568u) {
        if (traceExitPath) {
            std::cerr << "[hotshots:exit-path] phase=enter address=0x" << std::hex << Address
                      << " pc=0x" << ctx->pc << " ra=0x" << GPR_U32(ctx,31)
                      << " a0=0x" << GPR_U32(ctx,4) << " a1=0x" << GPR_U32(ctx,5)
                      << " a2=0x" << GPR_U32(ctx,6) << " v0=0x" << GPR_U32(ctx,2)
                      << std::dec << std::endl;
        }
    }
    if ((visits & (visits-1)) == 0) {
        std::cerr << "[hotshots] boot PC=0x" << std::hex << Address
                  << " a0=0x" << GPR_U32(ctx,4) << " a1=0x" << GPR_U32(ctx,5)
                  << " v0=0x" << GPR_U32(ctx,2) << " v1=0x" << GPR_U32(ctx,3)
                  << " ra=0x" << GPR_U32(ctx,31) << std::dec << " visits=" << visits << std::endl;
    }
    Function(rdram, ctx, runtime);
    if constexpr (Address == 0x122510u || Address == 0x122590u ||
                  Address == 0x122700u || Address == 0x122720u) {
        if (traceRegistry &&
            ((Address == 0x122590u && GPR_U32(ctx, 5) == 6u) ||
             (Address == 0x122700u && GPR_U32(ctx, 4) == 6u) ||
             Address == 0x122510u || Address == 0x122720u)) {
            std::cerr << "[hotshots:callback-registry] phase=return address=0x" << std::hex << Address
                      << " pc=0x" << ctx->pc << " ra=0x" << GPR_U32(ctx,31)
                      << " a0=0x" << GPR_U32(ctx,4) << " a1=0x" << GPR_U32(ctx,5)
                      << " a2=0x" << GPR_U32(ctx,6) << " v0=0x" << GPR_U32(ctx,2)
                      << std::dec << std::endl;
        }
    }
    if constexpr (Address == 0x1045f0u || Address == 0x1045f8u || Address == 0x104610u ||
                  Address == 0x1227e8u || Address == 0x122788u || Address == 0x11b568u) {
        if (traceExitPath) {
            std::cerr << "[hotshots:exit-path] phase=return address=0x" << std::hex << Address
                      << " pc=0x" << ctx->pc << " ra=0x" << GPR_U32(ctx,31)
                      << " a0=0x" << GPR_U32(ctx,4) << " a1=0x" << GPR_U32(ctx,5)
                      << " a2=0x" << GPR_U32(ctx,6) << " v0=0x" << GPR_U32(ctx,2)
                      << std::dec << std::endl;
        }
    }
    if constexpr (Address == 0x101540u) {
        std::cerr << "[hotshots] callback sweep returned pc=0x" << std::hex << ctx->pc
                  << " ra=0x" << GPR_U32(ctx,31) << " v0=0x" << GPR_U32(ctx,2)
                  << " a0=0x" << GPR_U32(ctx,4) << " a1=0x" << GPR_U32(ctx,5)
                  << std::dec << std::endl;
    }
}
struct InstallBoot {
    InstallBoot() {
        install_boot();
        // Install recovered entries after base boot code, before callbacks.
        INSTALL_BOOT_CALLBACKS_IF_PRESENT
        g_ps2RecompiledFunctionTable[(0x100a50u-0x100000u)/4] = finish_overlay;
        g_ps2RecompiledFunctionTable[(0x100008u-0x100000u)/4] = trace_boot<entry_0x100008,0x100008u>;
        g_ps2RecompiledFunctionTable[(0x100158u-0x100000u)/4] = trace_boot<entry_0x100008,0x100158u>;
        g_ps2RecompiledFunctionTable[(0x1001ccu-0x100000u)/4] = trace_boot<entry_0x100008,0x1001ccu>;
        g_ps2RecompiledFunctionTable[(0x1001e8u-0x100000u)/4] = trace_boot<entry_0x100008,0x1001e8u>;
        g_ps2RecompiledFunctionTable[(0x100230u-0x100000u)/4] = trace_boot<boot_main,0x100230u>;
        g_ps2RecompiledFunctionTable[(0x100400u-0x100000u)/4] = trace_boot<FUN_00100400_0x100400,0x100400u>;
        g_ps2RecompiledFunctionTable[(0x1005c0u-0x100000u)/4] = trace_boot<FUN_001005c0_0x1005c0,0x1005c0u>;
        g_ps2RecompiledFunctionTable[(0x100ad0u-0x100000u)/4] = trace_boot<FUN_00100ad0_0x100ad0,0x100ad0u>;
        TRACE_BOOT_CALLBACK_1045F0_IF_PRESENT
        g_ps2RecompiledFunctionTable[(0x1045f8u-0x100000u)/4] = trace_boot<FUN_001045f8_0x1045f8,0x1045f8u>;
        g_ps2RecompiledFunctionTable[(0x104610u-0x100000u)/4] = trace_boot<FUN_001045f8_0x1045f8,0x104610u>;
        g_ps2RecompiledFunctionTable[(0x11b568u-0x100000u)/4] = trace_boot<FUN_0011b568_0x11b568,0x11b568u>;
        g_ps2RecompiledFunctionTable[(0x122510u-0x100000u)/4] = trace_boot<FUN_00122510_0x122510,0x122510u>;
        g_ps2RecompiledFunctionTable[(0x122590u-0x100000u)/4] = trace_boot<FUN_00122590_0x122590,0x122590u>;
        g_ps2RecompiledFunctionTable[(0x122700u-0x100000u)/4] = trace_boot<FUN_00122700_0x122700,0x122700u>;
        g_ps2RecompiledFunctionTable[(0x122720u-0x100000u)/4] = trace_boot<FUN_00122720_0x122720,0x122720u>;
        g_ps2RecompiledFunctionTable[(0x1227e8u-0x100000u)/4] = trace_boot<FUN_001227e8_0x1227e8,0x1227e8u>;
        g_ps2RecompiledFunctionTable[(0x122788u-0x100000u)/4] = trace_boot<FUN_00122788_0x122788,0x122788u>;
        // EXTRA_BOOT_PROBES
        g_ps2RecompiledFunctionTable[(0x10e198u-0x100000u)/4] = host_kernel_init;
        g_ps2RecompiledFunctionTable[(0x106c38u-0x100000u)/4] = host_sif_get_sreg;
        g_ps2RecompiledFunctionTable[(0x135660u-0x100000u)/4] = boot_callback_135660;
        install_native_boot_hooks();
    }
} installBoot;
}
''']
    lines[-1] = lines[-1].replace('INSTALL_BOOT_CALLBACKS_IF_PRESENT',
        'install_boot_callbacks();' if 'boot_callbacks' in tables else '')
    callback_1045f0 = next((name for name, address in tables.get('boot_callbacks', [])
                            if int(address, 16) == 0x1045f0), None)
    lines[-1] = lines[-1].replace('TRACE_BOOT_CALLBACK_1045F0_IF_PRESENT',
        f'g_ps2RecompiledFunctionTable[(0x1045f0u-0x100000u)/4] = trace_boot<{callback_1045f0},0x1045f0u>;'
        if callback_1045f0 else '')
    lookup = {int(address,16):function for function,address in tables['boot']}
    probes=[]
    # 0x10e198 is replaced by host_kernel_init, so it is not probed.
    for address in [0x10df48,0x10e088,0x10e678,0x10e7f0,0x10ea30,0x104bf8,0x10e2c0,0x10d7b0,0x101540]:
        if address in lookup:
            probes.append(f'g_ps2RecompiledFunctionTable[(0x{address:X}u-0x100000u)/4] = trace_boot<{lookup[address]},0x{address:X}u>;')
    write_changed(output/'hotshots_dispatch.cpp', install_native_movie(
        '\n'.join(lines).replace('// EXTRA_BOOT_PROBES','\n'.join(probes)), 'movie' in tables))
    print('Staged',len(declarations),'declarations; dispatch entries:',{k:len(v) for k,v in tables.items()})


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--boot',required=True,type=Path)
    p.add_argument('--system',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--original-frustum', action='store_true',
                   help='Preserve the original camera projection for compatibility measurements')
    tags=OPTIONAL_TAGS
    for tag in tags: p.add_argument('--'+tag.replace('_','-'),dest=tag,type=Path)
    a=p.parse_args()
    extra = {tag:getattr(a,tag) for tag in tags if getattr(a,tag)}
    stage(a.boot,a.system,a.out,extra,original_frustum=a.original_frustum)
