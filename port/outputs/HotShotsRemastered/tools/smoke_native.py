"""Run a bounded native startup probe and record its actual exit or timeout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def wait_for_probe(child, log_path, seconds, stop_on_missing_target):
    if not stop_on_missing_target:
        return {"outcome": "exited", "exit_code": child.wait(timeout=seconds)}

    marker = b"[guest-branch:missing-target]"
    deadline = time.monotonic() + seconds
    tail = b""
    with log_path.open("rb") as trace:
        while True:
            chunk = trace.read(65536)
            if marker in tail + chunk:
                return {"outcome": "missing_target"}
            tail = (tail + chunk)[-len(marker):]
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(child.args, seconds)
            if chunk:
                continue
            code = child.poll()
            if code is not None:
                if trace.read(1):
                    trace.seek(-1, os.SEEK_CUR)
                    continue
                return {"outcome": "exited", "exit_code": code}
            time.sleep(min(0.25, remaining))


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('executable',type=Path)
    p.add_argument('boot',type=Path)
    p.add_argument('--log',type=Path,required=True)
    p.add_argument('--seconds',type=int,default=20)
    p.add_argument('--stop-on-missing-target', action='store_true',
                   help='End the diagnostic replay as soon as an unresolved guest branch is logged')
    p.add_argument('--cd-image',type=Path)
    p.add_argument('--cd-root',type=Path,
                   help='Prepared disc directory for CDROM0 file and IRX opens')
    p.add_argument('--input-script', help='Wall-clock controller presses, e.g. "t=40:cross;t=45:start". Can be combined with --input-ticks.')
    p.add_argument('--input-ticks', help='Guest VSync ticks, e.g. "t=600:cross;t=720:start". Each press lasts eight ticks. Can be combined with --input-script.')
    p.add_argument('--require-no-input-script', action='store_true',
                   help='Reject controller schedules from the environment or runtime settings files')
    p.add_argument('--game-dir',type=Path,help='Working directory for the game and its relative memory-card paths')
    p.add_argument('--screenshot',type=Path,
                   help='Save the current game frame; DX11 uses --dx11-snapshot-tick instead of a time delay')
    p.add_argument('--screenshot-delay',type=int,
                   help='Seconds to wait before saving --screenshot (default: 8)')
    p.add_argument('--dx11-snapshot-tick',type=int,
                   help='Guest VSync tick for --screenshot when HOTSHOTS_DX11_ONLY=1')
    p.add_argument('--memory-dump',type=Path,
                   help='Save a non-atomic 32 MiB RDRAM diagnostic snapshot at the capture delay')
    p.add_argument('--test-wallet',type=lambda value: int(value, 0),
                   help='One-time in-memory points seed for a disposable development replay; does not edit the memory card')
    p.add_argument('--test-wallet-tick',type=int,
                   help='Guest VSync tick at which --test-wallet may be seeded while MENU is active')
    p.add_argument('--test-coupons',type=lambda value: int(value, 0),
                   help='One-time in-memory Pinch-Hit count seed for a disposable development replay; does not unlock the Shop item or edit the memory card')
    p.add_argument('--test-coupons-tick',type=int,
                   help='Guest VSync tick at which --test-coupons may be seeded while MENU is active')
    p.add_argument('--nvidia-smooth-motion',action='store_true',
                   help='Present guest fields only; requires NVIDIA App Smooth Motion for this executable')
    p.add_argument('--show',action='store_true',
                   help='Show the game window (probes are hidden by default)')
    a=p.parse_args()
    child_env=os.environ.copy()
    dx11_only = child_env.get('HOTSHOTS_DX11_ONLY') == '1'
    if a.nvidia_smooth_motion:
        if not dx11_only:
            p.error('--nvidia-smooth-motion requires HOTSHOTS_DX11_ONLY=1')
        child_env['HOTSHOTS_NVIDIA_SMOOTH_MOTION']='1'
    if child_env.get('HOTSHOTS_NVIDIA_SMOOTH_MOTION') == '1' and not dx11_only:
        p.error('HOTSHOTS_NVIDIA_SMOOTH_MOTION=1 requires HOTSHOTS_DX11_ONLY=1')
    if a.dx11_snapshot_tick is not None:
        if not dx11_only:
            p.error('--dx11-snapshot-tick requires HOTSHOTS_DX11_ONLY=1')
        if a.screenshot is None:
            p.error('--dx11-snapshot-tick requires --screenshot')
        if a.dx11_snapshot_tick <= 0:
            p.error('--dx11-snapshot-tick must be greater than zero')
        if a.screenshot_delay is not None:
            p.error('--screenshot-delay cannot be combined with --dx11-snapshot-tick')
    if a.screenshot and dx11_only:
        if a.screenshot_delay is not None:
            p.error('DX11 snapshots use guest fields; omit --screenshot-delay')
        inherited_tick = child_env.get('HOTSHOTS_DX11_SNAPSHOT_TICK')
        snapshot_tick = a.dx11_snapshot_tick if a.dx11_snapshot_tick is not None else inherited_tick
        if snapshot_tick is None:
            p.error('DX11 --screenshot requires --dx11-snapshot-tick or HOTSHOTS_DX11_SNAPSHOT_TICK')
        try:
            snapshot_tick = int(snapshot_tick, 10) if isinstance(snapshot_tick, str) else snapshot_tick
        except ValueError:
            p.error('HOTSHOTS_DX11_SNAPSHOT_TICK must be a positive integer')
        if snapshot_tick <= 0:
            p.error('HOTSHOTS_DX11_SNAPSHOT_TICK must be a positive integer')
        child_env['HOTSHOTS_DX11_SNAPSHOT']=str(a.screenshot.resolve())
        child_env['HOTSHOTS_DX11_SNAPSHOT_TICK']=str(snapshot_tick)
    elif a.dx11_snapshot_tick is not None:
        p.error('--dx11-snapshot-tick requires --screenshot')
    if (a.test_wallet is None) != (a.test_wallet_tick is None):
        p.error('--test-wallet and --test-wallet-tick must be supplied together')
    if a.test_wallet is not None:
        if not 0 <= a.test_wallet <= 0xFFFFFFFF:
            p.error('--test-wallet must fit in an unsigned 32-bit guest word')
        if a.test_wallet_tick < 0:
            p.error('--test-wallet-tick must be nonnegative')
        child_env['HOTSHOTS_TEST_WALLET']=str(a.test_wallet)
        child_env['HOTSHOTS_TEST_WALLET_TICK']=str(a.test_wallet_tick)
    elif bool(child_env.get('HOTSHOTS_TEST_WALLET')) != bool(child_env.get('HOTSHOTS_TEST_WALLET_TICK')):
        p.error('HOTSHOTS_TEST_WALLET and HOTSHOTS_TEST_WALLET_TICK must be supplied together')
    if (a.test_coupons is None) != (a.test_coupons_tick is None):
        p.error('--test-coupons and --test-coupons-tick must be supplied together')
    if a.test_coupons is not None:
        if not 0 <= a.test_coupons <= 99:
            p.error('--test-coupons must be between 0 and 99')
        if a.test_coupons_tick < 0:
            p.error('--test-coupons-tick must be nonnegative')
        child_env['HOTSHOTS_TEST_COUPONS']=str(a.test_coupons)
        child_env['HOTSHOTS_TEST_COUPONS_TICK']=str(a.test_coupons_tick)
    elif bool(child_env.get('HOTSHOTS_TEST_COUPONS')) != bool(child_env.get('HOTSHOTS_TEST_COUPONS_TICK')):
        p.error('HOTSHOTS_TEST_COUPONS and HOTSHOTS_TEST_COUPONS_TICK must be supplied together')
    elif child_env.get('HOTSHOTS_TEST_COUPONS') and child_env.get('HOTSHOTS_TEST_COUPONS_TICK'):
        try:
            inherited_count = int(child_env['HOTSHOTS_TEST_COUPONS'], 0)
            inherited_tick = int(child_env['HOTSHOTS_TEST_COUPONS_TICK'], 0)
        except ValueError:
            p.error('HOTSHOTS_TEST_COUPONS and HOTSHOTS_TEST_COUPONS_TICK must be integers')
        if not 0 <= inherited_count <= 99:
            p.error('HOTSHOTS_TEST_COUPONS must be between 0 and 99')
        if inherited_tick < 0:
            p.error('HOTSHOTS_TEST_COUPONS_TICK must be nonnegative')
    if a.input_script is not None:
        child_env['HOTSHOTS_INPUT_SCRIPT']=a.input_script
    if a.input_ticks is not None:
        child_env['HOTSHOTS_INPUT_TICKS']=a.input_ticks
    if a.input_script is not None and a.input_ticks is None:
        child_env.pop('HOTSHOTS_INPUT_TICKS', None)
    elif a.input_ticks is not None and a.input_script is None:
        child_env.pop('HOTSHOTS_INPUT_SCRIPT', None)
    if (child_env.get('HOTSHOTS_INPUT_SCRIPT') and child_env.get('HOTSHOTS_INPUT_TICKS') and
            not (a.input_script is not None and a.input_ticks is not None)):
        p.error('Choose one controller input clock')
    executable=a.executable.resolve()
    boot=a.boot.resolve()
    game_dir=(a.game_dir or Path.cwd()).resolve()
    if a.require_no_input_script:
        input_keys = ('HOTSHOTS_INPUT_SCRIPT', 'HOTSHOTS_INPUT_TICKS')
        for key in input_keys:
            if child_env.get(key):
                p.error(f'--require-no-input-script conflicts with {key} in the environment')
            child_env.pop(key, None)
        for directory in dict.fromkeys((executable.parent, game_dir)):
            settings = directory / 'HotShotsRemastered.ini'
            if not settings.is_file():
                continue
            try:
                lines = settings.read_bytes().splitlines()
            except OSError as error:
                p.error(f'Cannot verify controller input settings in {settings}: {error}')
            for line in lines:
                key, separator, value = line.partition(b'=')
                key = key.strip().upper()
                if separator and value.strip() and key in (b'HOTSHOTS_INPUT_SCRIPT', b'HOTSHOTS_INPUT_TICKS'):
                    p.error(f'--require-no-input-script conflicts with {key.decode("ascii")} in {settings}')
            # The runtime stops after reading the first settings file.
            break
    game_dir.mkdir(parents=True,exist_ok=True)
    a.log.parent.mkdir(parents=True,exist_ok=True)
    result={'executable':str(executable),'boot':str(boot),
            'executable_sha256':sha256(executable),'boot_sha256':sha256(boot),
            'cd_image':str(a.cd_image.resolve()) if a.cd_image else None,
            'cd_image_sha256':sha256(a.cd_image) if a.cd_image else None,
            'cd_root':str(a.cd_root.resolve()) if a.cd_root else None,
            'timeout_seconds':a.seconds,'game_dir':str(game_dir)}
    if a.memory_dump:
        a.memory_dump.parent.mkdir(parents=True,exist_ok=True)
        result['memory_dump']=str(a.memory_dump.resolve())
    if a.screenshot:
        a.screenshot.parent.mkdir(parents=True,exist_ok=True)
        result['screenshot']=str(a.screenshot.resolve())
    if a.screenshot_delay is not None:
        result['screenshot_delay_seconds']=max(0,a.screenshot_delay)
    result['input_script']=child_env.get('HOTSHOTS_INPUT_SCRIPT')
    result['input_ticks']=child_env.get('HOTSHOTS_INPUT_TICKS')
    if child_env.get('HOTSHOTS_TEST_WALLET') and child_env.get('HOTSHOTS_TEST_WALLET_TICK'):
        result['test_wallet_seed']={
            'points':int(child_env['HOTSHOTS_TEST_WALLET'],0),
            'vsync_tick':int(child_env['HOTSHOTS_TEST_WALLET_TICK'],0),
            'persistent':False,
        }
    if child_env.get('HOTSHOTS_TEST_COUPONS') and child_env.get('HOTSHOTS_TEST_COUPONS_TICK'):
        result['test_coupon_seed']={
            'count':int(child_env['HOTSHOTS_TEST_COUPONS'],0),
            'vsync_tick':int(child_env['HOTSHOTS_TEST_COUPONS_TICK'],0),
            'persistent':False,
            'unlocks_shop_item':False,
        }
    if a.require_no_input_script:
        result['require_no_input_script'] = True
    result['skip_movies']=child_env.get('HOTSHOTS_SKIP_MOVIES')
    result['runtime_settings']={
        name:child_env[name] for name in (
            'HOTSHOTS_ASPECT', 'HOTSHOTS_GS_BACKEND', 'HOTSHOTS_TARGET_FPS',
            'HOTSHOTS_FPS_TRACE', 'HOTSHOTS_PROFILE_GUEST', 'HOTSHOTS_TRACE_PAD',
            'HOTSHOTS_TRACE_PAD_TICKS',
            'HOTSHOTS_TRACE_GAME_TARGETS',
            'HOTSHOTS_PROFILE_GUEST_DELAY',
            'HOTSHOTS_GS_NO_UNIFORM_CACHE', 'HOTSHOTS_RENDERDOC_TICK',
            'HOTSHOTS_COLLISION_REBUILD', 'HOTSHOTS_COLLISION_REBUILD_DLL',
            'HOTSHOTS_GS_TRACE_FILE', 'HOTSHOTS_GS_TRACE_END_TICK',
            'HOTSHOTS_DX11_DLL', 'HOTSHOTS_DX11_RESOURCES', 'HOTSHOTS_DX11_ONLY',
            'HOTSHOTS_NVIDIA_SMOOTH_MOTION',
            'HOTSHOTS_SCRIPTED_INPUT_ONLY',
            'HOTSHOTS_DX11_SNAPSHOT', 'HOTSHOTS_DX11_SNAPSHOT_TICK',
            'HOTSHOTS_VU_FALLBACK_DIR', 'HOTSHOTS_VU_FALLBACK_DELAY',
            'HOTSHOTS_VU_CAPTURE_DIR', 'HOTSHOTS_VU_CAPTURE_AFTER_S', 'HOTSHOTS_VU_CAPTURE_TICK',
            'HOTSHOTS_VU_AOT', 'HOTSHOTS_VU_AOT_CHECK_DELAY', 'HOTSHOTS_VU1_THREAD', 'HOTSHOTS_VU1_BACKEND',
            'HOTSHOTS_TEST_WALLET', 'HOTSHOTS_TEST_WALLET_TICK',
            'HOTSHOTS_TEST_COUPONS', 'HOTSHOTS_TEST_COUPONS_TICK',
            'HOTSHOTS_TRACE_MC_RPC', 'HOTSHOTS_TRACE_IOP_MEMCARD', 'HOTSHOTS_TRACE_MENU_TICK',
            'HOTSHOTS_TRACE_EE_THREADS',
            'HOTSHOTS_TRACE_MPEG_FRAMES', 'PS2X_GS_HW_SCALE',
        ) if name in child_env
    }
    collision_dll = child_env.get('HOTSHOTS_COLLISION_REBUILD_DLL')
    if collision_dll:
        collision_dll_path = Path(collision_dll).resolve()
        if not collision_dll_path.is_file():
            p.error(f'HOTSHOTS_COLLISION_REBUILD_DLL does not exist: {collision_dll_path}')
        result['collision_rebuild_logic']={
            'path':str(collision_dll_path),
            'sha256':sha256(collision_dll_path),
        }
    if not a.show:
        child_env['HOTSHOTS_HIDDEN_WINDOW']='1'
    if a.cd_image:
        child_env['PS2X_CD_IMAGE']=str(a.cd_image.resolve())
    if a.cd_root:
        child_env['PS2X_CD_ROOT']=str(a.cd_root.resolve())
    if a.screenshot and not dx11_only:
        child_env['HOTSHOTS_SCREENSHOT']=str(a.screenshot.resolve())
    if a.memory_dump:
        child_env['HOTSHOTS_RDRAM_DUMP']=str(a.memory_dump.resolve())
    if a.screenshot_delay is not None and not dx11_only:
        child_env['HOTSHOTS_SCREENSHOT_DELAY']=str(result['screenshot_delay_seconds'])
    with a.log.open('w') as log:
        started=time.monotonic()
        child=subprocess.Popen([str(executable),str(boot)],
                               stdout=log,stderr=subprocess.STDOUT,
                               env=child_env,cwd=game_dir,
                               creationflags=subprocess.CREATE_NO_WINDOW)
        result['pid']=child.pid
        try:
            result.update(wait_for_probe(child, a.log, a.seconds, a.stop_on_missing_target))
        except subprocess.TimeoutExpired:
            result['outcome']='timed_out'
        finally:
            if child.poll() is None:
                child.terminate()
                try: child.wait(timeout=5)
                except subprocess.TimeoutExpired: child.kill();child.wait()
        result['elapsed_seconds']=round(time.monotonic()-started,3)
    a.log.with_suffix('.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result))
