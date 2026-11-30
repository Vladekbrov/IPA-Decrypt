#!/usr/bin/env python3
"""Build a separate unsigned, account-free WebKit/Wasm compatibility probe."""
import argparse, hashlib, json, plistlib, shutil, subprocess, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform', choices=['device', 'simulator'], default='device')
    args = parser.parse_args()
    simulator = args.platform == 'simulator'
    sdk = 'iphonesimulator' if simulator else 'iphoneos'
    work = ROOT / '.build-work/compatibility-probe' / args.platform
    work.mkdir(parents=True, exist_ok=True)
    app = work / 'IPA Compatibility Probe.app'
    stage = work / 'IPA Compatibility Probe.building.app'
    if stage.exists(): shutil.rmtree(stage)
    stage.mkdir()
    runtime = ROOT / 'apps/ios/App/NativeStoreRuntime'
    manifest = json.loads((runtime / 'PROVENANCE.json').read_text())
    names = set(manifest['sha256']) | {'PROVENANCE.json', 'index.html', 'ipalab.mjs'}
    for name, digest in manifest['sha256'].items():
        if Path(name).name != name or hashlib.sha256((runtime / name).read_bytes()).hexdigest() != digest:
            raise SystemExit('Missing or changed runtime: ' + name)
    packaged = stage / 'NativeStoreRuntime'
    packaged.mkdir()
    for name in sorted(names): shutil.copy2(runtime / name, packaged / name)
    shutil.copytree(ROOT / 'licenses', stage / 'Licenses')
    shutil.copy2(ROOT / 'LICENSE', stage / 'Licenses/APPLICATION-LICENSE.txt')
    info = dict(CFBundleExecutable='CompatibilityProbe', CFBundleIdentifier='local.ipadecrypt.compatibilityprobe',
                CFBundleName='IPA Compatibility Probe', CFBundleDisplayName='IPA Compatibility Probe',
                CFBundlePackageType='APPL', CFBundleShortVersionString='0.1.0', CFBundleVersion='1',
                CFBundleSupportedPlatforms=['iPhoneSimulator' if simulator else 'iPhoneOS'],
                MinimumOSVersion='16.0', UIDeviceFamily=[1, 2], UILaunchScreen={},
                NSAppTransportSecurity=dict(NSAllowsLocalNetworking=True))
    (stage / 'Info.plist').write_bytes(plistlib.dumps(info))
    sdkpath = subprocess.check_output(['xcrun', '--sdk', sdk, '--show-sdk-path'], text=True).strip()
    target = 'arm64-apple-ios16.0' + ('-simulator' if simulator else '')
    subprocess.run(['xcrun', '--sdk', sdk, 'swiftc', '-parse-as-library', '-O', '-target', target,
                    '-sdk', sdkpath, str(ROOT / 'apps/ios/CompatibilityProbe/Probe.swift'),
                    str(ROOT / 'apps/ios/App/NativeStoreLogin.swift'),
                    '-o', str(stage / 'CompatibilityProbe')], check=True)
    if app.exists(): shutil.rmtree(app)
    stage.rename(app)
    if simulator:
        print(app)
        return
    output = ROOT / 'dist/compatibility-probe'
    output.mkdir(parents=True, exist_ok=True)
    archive = output / 'IPA-Compatibility-Probe-0.1.0-unsigned.ipa'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for item in sorted(app.rglob('*')):
            if item.is_file(): z.write(item, Path('Payload') / app.name / item.relative_to(app))
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None: raise SystemExit('IPA integrity check failed')
    (output / 'SHA256SUMS').write_text(hashlib.sha256(archive.read_bytes()).hexdigest() + '  ' + archive.name + '\n')
    print(archive)

if __name__ == '__main__': main()
