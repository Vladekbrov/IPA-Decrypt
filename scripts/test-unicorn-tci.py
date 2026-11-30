#!/usr/bin/env python3
"""Offline host check: TCI must work while dynamic executable mappings are denied."""
import os, platform, subprocess, sys, tarfile, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def run(*args, **kwargs):
    subprocess.run([str(x) for x in args], check=True, **kwargs)
def main():
    if platform.system() != 'Darwin':
        raise SystemExit('This denial shim requires a Darwin test host')
    run(sys.executable, ROOT/'scripts/verify-dependencies.py')
    work=ROOT/'.build-work';work.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='tci-host-',dir=work) as directory:
        temp=Path(directory)
        with tarfile.open(ROOT/'apps/ios/Tools/ipatool/unicorn/unicorn-2.1.4.tgz') as archive:
            archive.extractall(temp,filter='data')
        source=temp/'unicorn-2.1.4';build=temp/'build'
        run(sys.executable,ROOT/'scripts/prepare-unicorn-ios.py',source,'--engine','tci')
        run('cmake','-S',source,'-B',build,'-G','Ninja','-DUNICORN_ARCH=aarch64',
            '-DUNICORN_BUILD_TESTS=OFF','-DUNICORN_INSTALL=OFF','-DBUILD_SHARED_LIBS=OFF','-DCMAKE_BUILD_TYPE=Release')
        run('cmake','--build',build,'-j6')
        shim=temp/'deny-exec.dylib';probe=temp/'smoke'
        run('clang','-dynamiclib',ROOT/'tests/native/deny_dynamic_exec_darwin.c','-o',shim)
        run('clang','-Wall','-Wextra','-Werror','-I',source/'include',
            ROOT/'tests/native/unicorn_tci_smoke.c',build/'libunicorn.a','-lm','-lpthread','-o',probe)
        run(probe,env=dict(os.environ,DYLD_INSERT_LIBRARIES=str(shim)))
if __name__=='__main__':main()
