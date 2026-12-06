"""Host-only workflow fixtures; these do not compile or boot the ARM64 kernel."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / '.github/workflows/sfos-build.yml'
HOOK = ('\n# Auto-apply sucompat standalone boot.img patch if not already applied\n'
        '$(shell [ -f $(srctree)/patch_sucompat_standalone.patch ] && cd $(srctree)/KernelSU && patch -p1 -N --fuzz=0 < $(srctree)/patch_sucompat_standalone.patch >/dev/null 2>&1; cd $(srctree)/KernelSU && (git fetch --unshallow --tags origin || git fetch --tags origin) >/dev/null 2>&1 || true)\n'
        '# SPDX-License-Identifier: GPL-2.0\n#\n# Makefile for the Linux kernel device drivers.\n')


def step_script(name):
    workflow = WORKFLOW.read_text()
    match = re.search(r'^      - name: ' + re.escape(name) + r'\n(.*?)(?=^      - |\Z)',
                      workflow, re.M | re.S)
    if not match:
        raise AssertionError('Missing checked patch step: ' + name)
    return textwrap.dedent(match.group(1).split('        run: |\n', 1)[1])


def simple_patch(path, before, after):
    return (f'diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n'
            f'@@ -1 +1 @@\n-{before}\n+{after}\n')


class KernelWorkflow(unittest.TestCase):
    def test_sensor_io_self_include_and_compile_evidence_are_not_dropped(self):
        patch = (ROOT / 'patches/kernel/0001-camera-clang-includes.patch').read_text()
        for variant in ('camera_v2', 'camera_v2-legacy', 'camera_v2-oss'):
            target = f'drivers/media/platform/msm/{variant}/sensor/io/Makefile'
            self.assertIn('+++ b/' + target, patch)
            hunk = patch.split('+++ b/' + target + '\n', 1)[1].split('diff --git', 1)[0]
            self.assertIn('+ccflags-y += -I$(srctree)/$(src)', hunk)
        proof = step_script('Prove camera objects, include flags and linked ISP symbol')
        self.assertIn("'sensor/io/msm_camera_tz_i2c.o'", proof)
        self.assertIn("'sensor/io/.msm_camera_tz_i2c.o.cmd'", proof)

    def run_patch_step(self, *, missing=False, drift=False):
        script = step_script('Apply checked kernel patches (camera and KernelSU)')
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            kernel = workspace / 'kernel'
            kernel.mkdir()
            subprocess.run(['git', 'init', '-q', str(kernel)], check=True)
            subprocess.run(['git', '-C', str(kernel), 'config', 'user.email', 'fixture@example.invalid'], check=True)
            subprocess.run(['git', '-C', str(kernel), 'config', 'user.name', 'Workflow fixture'], check=True)
            drivers = kernel / 'drivers'
            drivers.mkdir()
            (drivers / 'Makefile').write_text(HOOK)
            msm = drivers / 'media/platform/msm'
            msm.mkdir(parents=True)
            (msm / 'Makefile').write_text(''.join(f'obj-y += {v}/\n' for v in
                                                ('camera_v2', 'camera_v2-legacy', 'camera_v2-oss')))
            (kernel / 'camera-fixture').write_text('drift\n' if drift else 'before\n')
            ksu = kernel / 'KernelSU'
            ksu.mkdir()
            (ksu / 'sucompat-fixture').write_text('unchanged\n')
            subprocess.run(['git', '-C', str(kernel), 'add', '.'], check=True)
            subprocess.run(['git', '-C', str(kernel), 'commit', '-qm', 'synthetic workflow fixture'], check=True)
            patches = workspace / 'patches/kernel'
            patches.mkdir(parents=True)
            if not missing:
                (patches / '0001-camera-clang-includes.patch').write_text(
                    simple_patch('camera-fixture', 'before', 'after'))
            name = '0002-kernelsu-drop-stale-autopatch.patch'
            (patches / name).write_text((ROOT / 'patches/kernel' / name).read_text())
            result = subprocess.run(['bash', '-c', script], cwd=kernel,
                                    env={**os.environ, 'GITHUB_WORKSPACE': str(workspace)},
                                    text=True, capture_output=True)
            return result, (ksu / 'sucompat-fixture').read_text(), (drivers / 'Makefile').read_text()

    def test_dead_sucompat_hook_is_removed_without_changing_kernelsu(self):
        result, content, makefile = self.run_patch_step()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(content, 'unchanged\n')
        self.assertNotIn('$(shell', makefile)
        self.assertNotIn('patch_sucompat_standalone.patch', makefile)
        self.assertNotIn('cannot open', result.stderr)
        self.assertNotIn('cp ../patch_sucompat_standalone.patch', WORKFLOW.read_text())

    def test_missing_patch_fails_with_patch_name(self):
        result, _, _ = self.run_patch_step(missing=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('0001-camera-clang-includes.patch', result.stdout + result.stderr)

    def test_drifted_patch_fails_without_changing_kernelsu(self):
        result, content, _ = self.run_patch_step(drift=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('0001-camera-clang-includes.patch', result.stdout + result.stderr)
        self.assertEqual(content, 'unchanged\n')

    def test_bluebinder_vhci_uses_fragment_and_resolved_config_gates(self):
        fragment = (ROOT / 'patches/kernel/wayne-4.19-hybris-waydroid.config').read_text()
        self.assertEqual(fragment.splitlines().count('CONFIG_BT_HCIVHCI=y'), 1)
        configure = step_script('Configure the proven hybris kernel and disable verity for this image')
        self.assertIn('wayne-4.19-hybris-waydroid.config', configure)
        proof = step_script('Prove camera objects, include flags and linked ISP symbol')
        for script in (configure, proof):
            self.assertIn("'BT_HCIVHCI'", script)

    def test_ipa_config_and_real_objects_are_required_by_proof(self):
        proof = step_script('Prove camera objects, include flags and linked ISP symbol')
        for symbol in ('IPA', 'IPA3', 'RNDIS_IPA', 'ECM_IPA'):
            self.assertIn(repr(symbol), proof)
        self.assertIn('IPA_OBJECTS=', proof)
        self.assertIn('ipa_v3/ipa.o', proof)
        self.assertIn('ipa_clients/rndis_ipa.o', proof)
        self.assertIn('ipa_clients/ecm_ipa.o', proof)


if __name__ == '__main__':
    unittest.main()
