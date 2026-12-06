#!/usr/bin/env python3
"""Two-stage SDK observation gate. Never reads or updates the rootfs lock."""
import re
import hashlib
import subprocess
from pathlib import Path


def is_static_elf(binary, run=subprocess.run):
    # Static PIE has PT_DYNAMIC for relocations, but no loader or DT_NEEDED libs.
    result = run(['readelf', '-h', '-l', '-d', str(binary)],
                 stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                 universal_newlines=True, timeout=10, check=False)
    if result.returncode != 0:
        raise ValueError('readelf failed: ' + result.stderr.strip())
    text = result.stdout
    entry = re.search(r'^\s*Entry point address:\s*(0x[0-9a-fA-F]+)\s*$', text, re.M)
    if not (text.startswith('ELF Header:') and
            re.search(r'^\s*Type:\s+(EXEC|DYN)\b', text, re.M) and
            re.search(r'^\s*LOAD\s+0x', text, re.M) and
            entry and int(entry.group(1), 16)):
        raise ValueError('incomplete/non-executable ELF inspection')
    return not (re.search(r'^\s*INTERP\b', text, re.M) or '(NEEDED)' in text)


def collect_runtime(run=subprocess.run, os_release=Path('/etc/os-release')):
    # Run in the SDK engine, NOT under sb2. No package install/image creation.
    arm = '''import os, subprocess, sys
sys.path.insert(0, '/probe')
from sdk_probe import is_static_elf
paths = ['/usr/bin/qemu-aarch64', '/usr/bin/qemu-aarch64-static']
usable = []
for path in paths:
    if not os.path.isfile(path):
        print('SDK-native candidate missing: ' + path, file=sys.stderr)
        continue
    try:
        static = is_static_elf(path)
    except Exception as error:
        print('SDK-native static check failed: %s: %s' % (path, error), file=sys.stderr)
        continue
    print('SDK-native candidate: %s -> %s; static=%s' %
          (path, os.path.realpath(path), static), file=sys.stderr)
    if static:
        usable.append(path)
if not usable:
    sys.exit('No usable SDK-native static AArch64 emulator; see emulator_inventory diagnostics')
subprocess.run([usable[0], '/probe/hello-aarch64'], check=True)
'''
    inventory = '''import glob, json, os, subprocess, mic
patterns = ['/usr/bin/qemu*', '/usr/libexec/qemu*/*',
            '/srv/*/toolings/*/usr/bin/qemu*', '/srv/mer/toolings/*/usr/bin/qemu*',
            '/srv/*/targets/*/usr/bin/qemu*']
print(json.dumps({'mic_source': mic.__file__, 'search_patterns': patterns,
                  'paths': [{'path': p, 'realpath': os.path.realpath(p)}
                            for pattern in patterns for p in sorted(glob.glob(pattern))]}, indent=2))
for command in (['rpm', '-qa', '--qf', '%{NAME} %{VERSION}-%{RELEASE}.%{ARCH}\\n'],
                ['rpm', '-ql', 'qemu-usermode-static'],
                ['rpm', '-ql', 'qemu-usermode'],
                ['rpm', '-qf', '/usr/bin/qemu-aarch64', '/usr/bin/qemu-aarch64-static'],
                ['file', '/usr/bin/qemu-aarch64-static'],
                ['readelf', '-l', '-d', '/usr/bin/qemu-aarch64-static'],
                ['sha256sum', '/usr/bin/qemu-aarch64-static'],
                ['/usr/bin/qemu-aarch64-static', '--version'],
                ['/usr/bin/qemu-aarch64-static', '/probe/hello-aarch64']):
    print('DIAGNOSTIC COMMAND: ' + repr(command), flush=True)
    subprocess.run(command, check=False)
'''
    commands = {
        'python': ['python3', '-c', 'import platform; print(platform.python_version())'],
        'rpm': ['rpm', '--version'],
        'rpmkeys': ['rpmkeys', '--version'],
        'mic_version': ['mic', '--version'],
        'mic_help': ['mic', 'create', '--help'],
        'mic_backend': ['python3', '-c', 'import rpm, zypp; from mic.conf import configmgr; '
                        'assert configmgr.create["pkgmgr"] == "zypp"; '
                        'assert not configmgr.create.get("runtime")'],
        'aarch64_policy': ['python3', '-c', 'from mic.utils.rpmmisc import archPolicies; '
                           'assert "aarch64" in archPolicies'],
        'netns': ['unshare', '--net', '/bin/true'],
        'arm64': ['python3', '-c', arm],
        'emulator_inventory': ['python3', '-c', inventory],
    }
    checks = {}
    for name, command in commands.items():
        try:
            result = run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         universal_newlines=True, timeout=30, check=False)
            checks[name] = {'returncode': result.returncode, 'stdout': result.stdout,
                            'stderr': result.stderr, 'command': command}
        except (OSError, subprocess.TimeoutExpired) as error:
            checks[name] = {'returncode': 125, 'stdout': '', 'stderr': str(error),
                            'command': command}
    try:
        text = os_release.read_text()
    except OSError:
        text = ''
    version = re.search(r'^VERSION_ID=[\"\']?([^\"\'\n]+)', text, re.MULTILINE)
    diagnostics = {'emulator_inventory': checks.pop('emulator_inventory')}
    return {'schema': 1, 'platform_release': version.group(1) if version else None,
            'os_release': text, 'checks': checks, 'diagnostics': diagnostics,
            'emulator_source': 'sdk-native'}

REQUIRED_CHECKS = ('python', 'rpm', 'rpmkeys', 'mic_version', 'mic_help',
                   'mic_backend', 'aarch64_policy', 'netns', 'arm64')


def evaluate_runtime(report):
    errors = []
    if report.get('emulator_source', 'sdk-native') != 'sdk-native':
        errors.append('SDK-native gate cannot accept augmented emulator evidence')
    if report.get('schema') != 1 or report.get('platform_release') != '5.1.0.11':
        errors.append('runtime SDK release/schema mismatch')
    checks = report.get('checks', {})
    for name in REQUIRED_CHECKS:
        if not isinstance(checks.get(name), dict) or checks[name].get('returncode') != 0:
            errors.append('missing/failed runtime check: ' + name)
    python = checks.get('python', {}).get('stdout', '').strip()
    if re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', python) is None or tuple(
        int(n) for n in python.split('.')[:2]
    ) < (3, 9):
        errors.append('recipe requires Python >=3.9 inside SDK')
    if checks.get('arm64', {}).get('stdout') != 'wayne-sdk-aarch64-probe\n':
        errors.append('SDK static emulator did not execute the ARM64 fixture')
    help_text = checks.get('mic_help', {}).get('stdout', '')
    if not all(token in help_text for token in ('--arch', '--record-pkgs', 'url')):
        errors.append('MIC CLI does not expose the recipe options')
    return {'schema': 1, 'tooling_probe_passed': not errors, 'blockers': errors,
            'rootfs_qualified': False, 'device_boot_tested': False,
            'scope': 'engine tools and explicit SDK ARM64 emulator only; no image creation, '
                     'binfmt/Scratchbox2/target installation or BSP qualification'}

SDK_URL = ('https://releases.sailfishos.org/sdk/installers/3.13.5/'
           'Sailfish_OS-5.1.0.11-Platform_SDK_Chroot-i486.tar.bz2')


def observe_archive(path, mode, expected_sha256):
    validate_request(mode, expected_sha256)
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    actual = h.hexdigest()
    if mode == 'qualify' and actual != expected_sha256:
        raise ValueError('SDK SHA256 mismatch; refusing extraction/execution')
    return {'schema': 1, 'url': SDK_URL, 'platform_release': '5.1.0.11',
            'sha256': actual, 'bytes': path.stat().st_size,
            'execution_authorized': mode == 'qualify',
            'rootfs_qualified': False,
            'trust': 'HTTPS byte observation/reviewed digest, not a vendor signature'}


def validate_request(mode, expected_sha256):
    if mode not in ('acquire', 'qualify'):
        raise ValueError('unsupported probe mode')
    if mode == 'qualify' and (
        re.fullmatch(r'[0-9a-f]{64}', expected_sha256 or '') is None
        or expected_sha256 == '0' * 64
    ):
        raise ValueError('qualification requires a separately reviewed SDK SHA256')


def main():
    import argparse
    import json
    import os
    import sys
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('validate', 'archive'):
        command = sub.add_parser(name)
        command.add_argument('--mode', required=True, choices=('acquire', 'qualify'))
        command.add_argument('--sha256', default='')
        if name == 'archive':
            command.add_argument('--archive', type=Path, required=True)
    sub.add_parser('runtime')
    check = sub.add_parser('check')
    check.add_argument('--runtime-report', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'validate':
        validate_request(args.mode, args.sha256)
        return 0
    if args.command == 'archive':
        report = observe_archive(args.archive, args.mode, args.sha256)
    elif args.command == 'runtime':
        if os.environ.get('GITHUB_ACTIONS') != 'true' or os.geteuid() != 0:
            raise ValueError('runtime probe only allowed as root in disposable Actions SDK')
        report = collect_runtime()
    else:
        report = evaluate_runtime(json.loads(args.runtime_report.read_text()))
    print(json.dumps(report, indent=2))
    if args.command == 'check' and not report['tooling_probe_passed']:
        return 1
    return 0


if __name__ == '__main__':
    import sys
    try:
        sys.exit(main())
    except (ValueError, OSError) as error:
        print('sdk_probe: ' + str(error), file=sys.stderr)
        sys.exit(1)
