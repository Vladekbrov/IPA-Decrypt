#!/usr/bin/env python3
"""Prepare verified native Apple runtime resources for iOS; no device-side extraction."""
import argparse, hashlib, json, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT/'apps/ios/App/AppleStoreAssets.zip'
def verify(directory, lock):
    for item in lock['files']:
        name = item['name']
        if Path(name).name != name: raise ValueError('Invalid Apple resource name')
        path = directory/name
        if not path.is_file() or path.is_symlink(): raise ValueError('Missing Apple resource: '+name)
        if path.stat().st_size != item['size']: raise ValueError('Changed Apple resource size: '+name)
        if hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']: raise ValueError('Changed Apple resource hash: '+name)
def verify_archive(path, lock):
    with zipfile.ZipFile(path) as archive:
        if sorted(archive.namelist()) != sorted(x['name'] for x in lock['files']):
            raise ValueError('Unexpected native Apple resource members')
        for item in lock['files']:
            member=archive.getinfo(item['name'])
            if member.file_size != item['size']: raise ValueError('Changed Apple resource size: '+item['name'])
            if hashlib.sha256(archive.read(member)).hexdigest() != item['sha256']: raise ValueError('Changed Apple resource hash: '+item['name'])
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--from', dest='source', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    lock = json.loads((ROOT/'dependencies/apple-store-assets.lock.json').read_text())
    if not args.check:
        if args.source is None: parser.error('--from must name the prepared v5 native asset directory')
        verify(args.source, lock)
        with zipfile.ZipFile(DESTINATION,'w',compression=zipfile.ZIP_DEFLATED) as archive:
            for item in lock['files']:
                info=zipfile.ZipInfo(item['name'],date_time=(2026,1,1,0,0,0))
                info.compress_type=zipfile.ZIP_DEFLATED
                info.external_attr=0o100644 << 16
                archive.writestr(info,(args.source/item['name']).read_bytes())
    verify_archive(DESTINATION, lock)
    print('Verified 7 bundled native Apple resources; no account state included')
if __name__ == '__main__': main()
