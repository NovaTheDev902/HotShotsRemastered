"""Collect noninvasive thread stacks from this workbench's native test child."""
import argparse
from pathlib import Path
import subprocess


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('executable',type=Path)
    p.add_argument('boot',type=Path)
    p.add_argument('--debugger',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--startup-seconds',type=int,default=5)
    p.add_argument('--commands',default='.reload /f; ~* kb; qd',
                   help='Debugger command sequence; default captures every thread stack')
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    with (a.out/'startup.log').open('w') as log:
        child=subprocess.Popen([str(a.executable.resolve()),str(a.boot.resolve())],
                               stdout=log,stderr=subprocess.STDOUT,
                               creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            try:
                child.wait(timeout=a.startup_seconds)
                print('Native child exited before attachment:',child.returncode)
            except subprocess.TimeoutExpired:
                with (a.out/'stacks.log').open('w') as stacks:
                    result=subprocess.run([str(a.debugger),'-pv','-p',str(child.pid),
                        '-y',str(a.executable.resolve().parent),'-c',a.commands],
                        stdout=stacks,stderr=subprocess.STDOUT,
                        creationflags=subprocess.CREATE_NO_WINDOW,timeout=40)
                    print('Debugger exit:',result.returncode)
        finally:
            if child.poll() is None:
                child.terminate()
                try:child.wait(timeout=5)
                except subprocess.TimeoutExpired:child.kill();child.wait()
