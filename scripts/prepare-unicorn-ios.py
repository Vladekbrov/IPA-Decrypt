#!/usr/bin/env python3
"""Prepare either the pinned iOS JIT engine or a data-only TCI backend."""
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
TOOLS=ROOT/'apps/ios/Tools/ipatool/unicorn'
def prepare(source, engine):
    source=Path(source).resolve()
    if engine=='tci':
        lock=json.loads((ROOT/'dependencies/qemu-tci.lock.json').read_text())
        for item in lock['files']:
            local=ROOT/item['path']
            if hashlib.sha256(local.read_bytes()).hexdigest()!=item['sha256']:
                raise ValueError('Changed QEMU TCI input: '+local.name)
            relative=local.relative_to(TOOLS/'tci')
            target=source/'qemu'/relative
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(local,target)
        patch=TOOLS/'unicorn-tci.patch'
    else: patch=TOOLS/'unicorn-ios.patch'
    subprocess.run(['patch','-p1','--forward','-i',str(patch)],cwd=source,check=True)
    with (source/'uc.c').open('a') as output:
        output.write('\n'+(TOOLS/'engine_backend.inc').read_text())
    print('Prepared iOS Unicorn backend: '+engine)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--engine',choices=['tci','native'],default='tci')
    args=parser.parse_args();prepare(args.source,args.engine)
