"""Generate a translation config from one overlay's Ghidra map and compile it."""
import argparse
import csv
import json
import re
from pathlib import Path
import struct
import subprocess


def translation_succeeded(returncode, log_text):
    """Every reporter summary in the log (one per pass) must report zero errors."""
    errors = re.findall(r'^Warnings: \d+, errors: (\d+)', log_text, re.M)
    return returncode == 0 and bool(errors) and all(count == '0' for count in errors)


def recompile(name, disc, analysis, executable, function_map=None, analysis_elf=None, component=None, exclude_map=None, include_starts=None):
    component = component or name.lower()
    if not re.fullmatch('[a-z][a-z0-9_]*',component): raise ValueError('Invalid component name')
    image = disc/'ZZBIN'/(name+'.BIN')
    if image.exists():
        overlay = image.read_bytes()
        words = struct.unpack_from('<16I', overlay)
        end = words[2]+len(overlay)
    else:
        # The main executable has no overlay image; every executable section counts.
        end = 0xFFFFFFFF
    elf_path = analysis_elf or analysis/'../overlay-analysis-inputs'/(name+'.elf')
    elf = elf_path.read_bytes()
    shoff = struct.unpack_from('<I',elf,32)[0]
    shsize,shcount = struct.unpack_from('<HH',elf,46)
    executable_ranges=[]
    for index in range(shcount):
        section=struct.unpack_from('<10I',elf,shoff+index*shsize)
        # Filter by the image end. The executable sections can already include
        # the wrapper's .boot section when a supplement needs boot-image code.
        if section[2]&4 and section[3] < end:
            executable_ranges.append((section[3],section[3]+section[5]))
    includes=set()
    if include_starts:
        includes={int(line.strip(),16) for line in include_starts.read_text().splitlines() if line.strip()}
    source = function_map or analysis/'ghidra-overlays'/(name+'.elf')/'functions.csv'
    with source.open() as file:
        functions = [row for row in csv.DictReader(file)
                     if any(begin <= int(row['Start'],16) < finish for begin,finish in executable_ranges)]
    if includes:
        present={int(row['Start'],16) for row in functions}
        with source.open() as file:
            functions.extend(row for row in csv.DictReader(file) if int(row['Start'],16) in includes-present and any(a<=int(row['Start'],16)<b for a,b in executable_ranges))
    if exclude_map:
        existing=set()
        for existing_map in exclude_map if isinstance(exclude_map,list) else [exclude_map]:
            with existing_map.open() as file:
                existing.update(int(row['Start'],16) for row in csv.DictReader(file))
        # The backend requires an ELF entry function even for a supplement.
        # Its separately prefixed copy also gives registration a valid owner.
        entry=struct.unpack_from('<I',elf,24)[0]
        functions=[row for row in functions if int(row['Start'],16) not in existing or int(row['Start'],16)==entry]
    for row in functions:
        row['Name'] = component+'_'+row['Name']
        ranges = row.get('Ranges') or f"{row['Start']}-{row['End']}"
        for interval in ranges.split('|'):
            begin,finish = (int(value,16) for value in interval.split('-'))
            if not any(first <= begin < finish <= last for first,last in executable_ranges):
                raise ValueError('Function instruction range crosses an executable section boundary')
    destination = analysis/(component+'-functions.csv')
    with destination.open('w',newline='') as file:
        fields=['Name','Start','End','Size']+(['Ranges'] if functions and 'Ranges' in functions[0] else [])
        writer = csv.DictWriter(file,fieldnames=fields)
        writer.writeheader(); writer.writerows(functions)
    config = dict(input=elf_path.resolve().as_posix(),
                  output=(analysis/(component+'-output')).resolve().as_posix()+'/',
                  ghidra_output=destination.resolve().as_posix(), single_file_output=False,
                  patch_syscalls=False,patch_cop0=True,patch_cache=True,stubs=[])
    target = analysis/(component+'.toml')
    target.write_text('[general]\n'+'\n'.join(k+' = '+json.dumps(v) for k,v in config.items())+'\n')
    generated=(analysis/(component+'-output')).resolve()
    if generated.parent != analysis.resolve() or generated.name != component+'-output':
        raise ValueError('Unsafe generated output directory')
    generated.mkdir(exist_ok=True)
    for old in generated.glob('*.cpp'): old.unlink()
    log = analysis/(component+'-recompile.log')
    with log.open('w') as file:
        result = subprocess.run([str(executable.resolve()),str(target.resolve())],stdout=file,stderr=subprocess.STDOUT)
    print(name,len(functions),'functions, exit',result.returncode,flush=True)
    text = log.read_text()
    for line in text.splitlines():
        if line.startswith(('Warnings:','Unhandled instructions:')): print(line,flush=True)
    if not translation_succeeded(result.returncode, text):
        raise RuntimeError('Inspect overlay translation diagnostics: '+str(log))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('names',nargs='+')
    p.add_argument('--disc',type=Path,required=True)
    p.add_argument('--analysis',type=Path,required=True)
    p.add_argument('--recompiler',type=Path,required=True)
    p.add_argument('--map',type=Path)
    p.add_argument('--elf',type=Path)
    p.add_argument('--component',help='Separate translation unit group for a supplemental map')
    p.add_argument('--exclude-map',type=Path,action='append',help='Omit entries already compiled in this map (repeatable)')
    p.add_argument('--include-starts',type=Path,help='Add selected executable entries, such as cross-image call targets')
    a=p.parse_args()
    if len(a.names) != 1 and (a.map or a.elf or a.component or a.exclude_map or a.include_starts): p.error('Overrides require one overlay name')
    for name in a.names: recompile(name.upper(),a.disc,a.analysis,a.recompiler,a.map,a.elf,a.component,a.exclude_map,a.include_starts)
