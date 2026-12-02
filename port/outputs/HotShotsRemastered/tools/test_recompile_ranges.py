"""Regression: a branch can skip embedded data without translating it as instructions."""
import argparse
import json
from pathlib import Path
import struct
import subprocess
from recompile_overlay import translation_succeeded


def fixture(path):
    code=struct.pack('<6I',0x10000003,0x24020007,0xFFFFFFFF,0x414A579E,0x03E00008,0x24030009)
    names=b'\0.text\0.shstrtab\0'
    image=bytearray(0x100);image+=code;nameoff=len(image);image+=names
    image+=bytes((-len(image))%16);shoff=len(image)
    image+=bytes(40)
    image+=struct.pack('<10I',1,1,6,0x100000,0x100,len(code),0,0,4,0)
    image+=struct.pack('<10I',7,3,0,0,nameoff,len(names),0,0,1,0)
    image[:52]=struct.pack('<16sHHIIIIIHHHHHH',b'\x7fELF\x01\x01\x01'+bytes(9),2,8,1,
                          0x100000,52,shoff,0x20924001,52,32,1,40,3,2)
    image[52:84]=struct.pack('<8I',1,0x100,0x100000,0x100000,len(code),len(code),5,4)
    path.write_bytes(image)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recompiler',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    elf=args.out/'embedded-data.elf';fixture(elf)
    for mapped in [False,True]:
        tag='ranged' if mapped else 'contiguous'
        csv=args.out/(tag+'.csv')
        csv.write_text('Name,Start,End,Size'+(',Ranges' if mapped else '')+'\n'+
            'branch_data,0x100000,0x100018,16'+
            (',0x100000-0x100008|0x100010-0x100018' if mapped else '')+'\n')
        output=args.out/tag
        config=dict(input=elf.resolve().as_posix(),output=output.resolve().as_posix()+'/',
                    ghidra_output=csv.resolve().as_posix(),single_file_output=False,
                    patch_syscalls=False,patch_cop0=False,patch_cache=False,stubs=[])
        toml=args.out/(tag+'.toml');toml.write_text('[general]\n'+
            '\n'.join(k+' = '+json.dumps(v) for k,v in config.items())+'\n')
        result=subprocess.run([str(args.recompiler.resolve()),str(toml.resolve())],capture_output=True,text=True)
        log=result.stdout+result.stderr;(args.out/(tag+'.log')).write_text(log)
        if mapped:
            assert translation_succeeded(result.returncode,log),log
            source=(output/'branch_data_0x100000.cpp').read_text()
            assert '// 0x100008:' not in source and '// 0x10000c:' not in source
            assert 'label_100010' in source
            assert '0x100004' in source and '0x100014' in source
        else:
            assert not translation_succeeded(result.returncode,log),'Fixture did not detect embedded-data mistranslation'
    print('Embedded-data range regression passed')
