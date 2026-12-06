"""Synthetic validation fixtures; these tests do not execute a Sailfish SDK."""
import importlib.util
from pathlib import Path
import unittest
import hashlib
import tempfile


def load_probe():
    spec = importlib.util.spec_from_file_location('sdk_probe', SCRIPT)
    assert spec is not None and spec.loader is not None
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    return probe

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / '.github/scripts/sdk_probe.py'


class SDKProbeTests(unittest.TestCase):
    def test_qualification_requires_a_reviewed_sha_before_any_execution(self):
        self.assertTrue(SCRIPT.is_file(), 'SDK qualification controller is missing')
        spec = importlib.util.spec_from_file_location('sdk_probe', SCRIPT)
        assert spec is not None and spec.loader is not None
        probe = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(probe)
        for value in ('', 'a' * 63, 'A' * 64, 'a' * 64 + '\n', '0' * 64):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    probe.validate_request('qualify', value)
        self.assertIsNone(probe.validate_request('qualify', 'a' * 64))
        self.assertIsNone(probe.validate_request('acquire', ''))


    def test_archive_observation_is_not_qualification_and_mismatch_fails(self):
        probe = load_probe()
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / 'synthetic-sdk'
            archive.write_bytes(b'synthetic test fixture, not an SDK')
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            observed = probe.observe_archive(archive, 'acquire', '')
            self.assertEqual(observed['sha256'], digest)
            self.assertFalse(observed['execution_authorized'])
            self.assertFalse(observed['rootfs_qualified'])
            with self.assertRaises(ValueError):
                probe.observe_archive(archive, 'qualify', 'a' * 64)
            pinned = probe.observe_archive(archive, 'qualify', digest)
            self.assertTrue(pinned['execution_authorized'])
            self.assertFalse(pinned['rootfs_qualified'])


    def test_missing_failed_or_incomplete_runtime_evidence_fails_closed(self):
        probe = load_probe()
        self.assertFalse(probe.evaluate_runtime({})['tooling_probe_passed'])
        checks = {name: {'returncode': 0, 'stdout': '', 'stderr': ''}
                  for name in probe.REQUIRED_CHECKS}
        good = {'schema': 1, 'platform_release': '5.1.0.11', 'checks': checks}
        checks['python']['stdout'] = '3.11.15\n'
        checks['arm64']['stdout'] = 'wayne-sdk-aarch64-probe\n'
        checks['mic_help']['stdout'] = '--arch --record-pkgs name,url\n'
        result = probe.evaluate_runtime(good)
        self.assertTrue(result['tooling_probe_passed'], result)
        self.assertFalse(result['rootfs_qualified'])
        for name in probe.REQUIRED_CHECKS:
            with self.subTest(name=name):
                checks[name]['returncode'] = 1
                self.assertFalse(probe.evaluate_runtime(good)['tooling_probe_passed'])
                checks[name]['returncode'] = 0
        checks['python']['stdout'] = '3.8.10\n'
        self.assertFalse(probe.evaluate_runtime(good)['tooling_probe_passed'])
        checks['python']['stdout'] = '3.11.15\n'
        checks['arm64']['stdout'] = 'not arm64\n'
        self.assertFalse(probe.evaluate_runtime(good)['tooling_probe_passed'])
        checks['arm64']['stdout'] = 'wayne-sdk-aarch64-probe\n'
        good['platform_release'] = '5.2.0.22'
        self.assertFalse(probe.evaluate_runtime(good)['tooling_probe_passed'])


    def test_collector_records_missing_commands_and_timeout_without_hiding_failures(self):
        probe = load_probe()
        import subprocess
        calls = []
        def unavailable(command, **kwargs):
            calls.append(command)
            if command[0] == 'mic':
                raise subprocess.TimeoutExpired(command, 30)
            raise FileNotFoundError(command[0])
        with tempfile.TemporaryDirectory() as directory:
            release = Path(directory) / 'os-release'
            release.write_text('NAME=SailfishOS\nVERSION_ID=5.1.0.11\n')
            report = probe.collect_runtime(run=unavailable, os_release=release)
        self.assertEqual(report['platform_release'], '5.1.0.11')
        self.assertEqual(set(report['checks']), set(probe.REQUIRED_CHECKS))
        self.assertEqual(len(calls), len(probe.REQUIRED_CHECKS) + len(report['diagnostics']))
        self.assertFalse(probe.evaluate_runtime(report)['tooling_probe_passed'])
        self.assertTrue(all(row['returncode'] != 0 for row in report['checks'].values()))


    def test_cli_rejects_unapproved_execution_and_reports_incomplete_evidence(self):
        import subprocess
        import sys
        import json
        invalid = subprocess.run([sys.executable, str(SCRIPT), 'validate',
                                  '--mode', 'qualify', '--sha256', ''],
                                 capture_output=True, text=True)
        self.assertNotEqual(invalid.returncode, 0)
        self.assertIn('reviewed', invalid.stderr)
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory) / 'runtime.json'
            evidence.write_text('{}')
            checked = subprocess.run([sys.executable, str(SCRIPT), 'check',
                                      '--runtime-report', str(evidence)],
                                     capture_output=True, text=True)
            self.assertEqual(checked.returncode, 1, checked.stderr)
            self.assertFalse(json.loads(checked.stdout)['tooling_probe_passed'])


    def test_workflow_is_manual_read_only_and_acquisition_never_extracts(self):
        import yaml
        import subprocess
        workflow = ROOT / '.github/workflows/sdk-qualification.yml'
        self.assertTrue(workflow.is_file(), 'separate SDK probe workflow is missing')
        data = yaml.load(workflow.read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(set(data['on']), {'workflow_dispatch'})
        self.assertEqual(data['permissions'], {'contents': 'read'})
        job = data['jobs']['sdk-probe']
        self.assertEqual(job['runs-on'], 'ubuntu-24.04')
        steps = job['steps']
        by_id = {step.get('id'): step for step in steps}
        self.assertLess(steps.index(by_id['validate']), steps.index(by_id['download']))
        self.assertLess(steps.index(by_id['archive']), steps.index(by_id['qualify']))
        self.assertEqual(by_id['qualify']['if'], "inputs.mode == 'qualify'")
        self.assertIn('sudo env GITHUB_ACTIONS=true RUNNER_TEMP="$RUNNER_TEMP"', by_id['qualify']['run'])
        self.assertNotIn('tar ', by_id['download']['run'])
        self.assertNotIn('chroot', by_id['download']['run'])
        self.assertTrue(any(step.get('if') == 'always()' and 'upload-artifact@' in step.get('uses', '')
                            for step in steps))
        for step in steps:
            if 'run' in step:
                self.assertNotIn('${{ inputs.', step['run'])
                checked = subprocess.run(['bash', '-n'], input=step['run'], text=True,
                                         capture_output=True)
                self.assertEqual(checked.returncode, 0, checked.stderr)
        launcher = ROOT / '.github/scripts/run_sdk_probe.sh'
        checked = subprocess.run(['bash', '-n', str(launcher)], capture_output=True, text=True)
        self.assertEqual(checked.returncode, 0, checked.stderr)


    def test_create_help_checks_global_options_at_their_actual_level(self):
        import subprocess
        probe = load_probe()
        calls = []
        def record(command, **kwargs):
            calls.append(command)
            return subprocess.CompletedProcess(command, 0, '', '')
        with tempfile.TemporaryDirectory() as directory:
            release = Path(directory) / 'os-release'
            release.write_text('VERSION_ID=5.1.0.11\n')
            probe.collect_runtime(run=record, os_release=release)
        self.assertIn(['mic', 'create', '--help'], calls)
        self.assertNotIn(['mic', 'create', 'fs', '--help'], calls)


    def test_emulator_failure_is_explicit_and_inventory_covers_package_and_source_locations(self):
        import subprocess
        probe = load_probe()
        commands = []
        def record(command, **kwargs):
            commands.append(command)
            return subprocess.CompletedProcess(command, 0, '', '')
        with tempfile.TemporaryDirectory() as directory:
            release = Path(directory) / 'os-release'
            release.write_text('VERSION_ID=5.1.0.11\n')
            report = probe.collect_runtime(run=record, os_release=release)
        self.assertIn('emulator_inventory', report['diagnostics'])
        inventory = report['diagnostics']['emulator_inventory']['command'][-1]
        for token in ('rpm', 'qemu-usermode-static', 'toolings', 'mic.__file__'):
            self.assertIn(token, inventory)
        arm = report['checks']['arm64']['command'][-1]
        self.assertNotIn('next(', arm)
        self.assertIn('No usable SDK-native static AArch64 emulator', arm)
        # Native execution evidence must not silently search supplemented /probe paths.
        self.assertNotIn('/probe/ubuntu', arm)
        self.assertIn('from sdk_probe import is_static_elf', arm)
        self.assertIn('static = is_static_elf(path)', arm)


    def test_static_classifier_rejects_loaders_needed_libraries_and_bad_inspection(self):
        import subprocess
        probe = load_probe()
        base = ('ELF Header:\n Type: DYN (Position-Independent Executable file)\n'
                ' Entry point address: 0x1234\n'
                ' LOAD 0x000000 0x000000 0x000000 0x100 0x100 R E 0x1000\n')
        for extra in (' INTERP 0x100\n', ' 0x00000001 (NEEDED) Shared library: [libc.so]\n'):
            with self.subTest(extra=extra):
                runner = lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, base + extra, '')
                self.assertFalse(probe.is_static_elf('/sdk/qemu', run=runner))
        for status, text in ((1, ''), (0, 'not ELF'), (0, base.replace('0x1234', '0x0'))):
            with self.subTest(status=status, text=text):
                runner = lambda cmd, **kw: subprocess.CompletedProcess(cmd, status, text, 'bad')
                with self.assertRaises(ValueError):
                    probe.is_static_elf('/sdk/qemu', run=runner)
        self.assertFalse(probe.is_static_elf('/bin/sh'))


    def test_augmented_emulator_cannot_be_labelled_as_native(self):
        probe = load_probe()
        checks = {name: {'returncode': 0, 'stdout': '', 'stderr': ''}
                  for name in probe.REQUIRED_CHECKS}
        checks['python']['stdout'] = '3.11.15\n'
        checks['arm64']['stdout'] = 'wayne-sdk-aarch64-probe\n'
        checks['mic_help']['stdout'] = '--arch --record-pkgs name,url\n'
        report = {'schema': 1, 'platform_release': '5.1.0.11', 'checks': checks,
                  'emulator_source': 'ubuntu-supplement'}
        result = probe.evaluate_runtime(report)
        self.assertFalse(result['tooling_probe_passed'])
        self.assertFalse(result['rootfs_qualified'])
        self.assertIn('native', ' '.join(result['blockers']))


    def test_static_pie_is_accepted_from_elf_structure_not_file_wording(self):
        import subprocess
        probe = load_probe()
        output = ('ELF Header:\n  Type: DYN (Position-Independent Executable file)\n'
                  '  Entry point address: 0x3a730\nProgram Headers:\n'
                  '  LOAD 0x000000 0x00000000 0x00000000 0x100 0x100 R E 0x1000\n'
                  '  DYNAMIC 0x000100 0x00000100 0x00000100 0x10 0x10 RW 0x4\n'
                  'Dynamic section:\n 0x00000000 (NULL) 0x0\n')
        def readelf(command, **kwargs):
            self.assertEqual(command, ['readelf', '-h', '-l', '-d', '/sdk/qemu'])
            return subprocess.CompletedProcess(command, 0, output, '')
        self.assertTrue(probe.is_static_elf('/sdk/qemu', run=readelf))


if __name__ == '__main__':
    unittest.main()
