"""Check rescue BusyBox overrides without building or booting a kernel."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / '.github/scripts/configure_rescue_busybox.py'


class RescueBusyboxConfig(unittest.TestCase):
    def configure(self, text):
        self.assertTrue(SCRIPT.is_file(), 'Missing source-build config helper')
        spec = importlib.util.spec_from_file_location('rescue_busybox', SCRIPT)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.rescue_config(text)

    def base(self):
        required = ('STATIC', 'LOGIN', 'MKPASSWD', 'FEATURE_SHADOWPASSWDS',
                    'USE_BB_CRYPT', 'FEATURE_VOLUMEID_EXT', 'FEATURE_VOLUMEID_F2FS')
        return ''.join(f'CONFIG_{name}=y\n' for name in required) + (
            '# CONFIG_BLKID is not set\n# CONFIG_FEATURE_BLKID_TYPE is not set\n'
            '# CONFIG_MOUNTPOINT is not set\nCONFIG_PRESERVED="unchanged"\n')

    def test_only_missing_probe_applets_are_enabled(self):
        result = self.configure(self.base())
        for symbol in ('BLKID', 'FEATURE_BLKID_TYPE', 'MOUNTPOINT'):
            self.assertIn(f'CONFIG_{symbol}=y\n', result)
        self.assertEqual(result.replace('CONFIG_BLKID=y', '# CONFIG_BLKID is not set')
                         .replace('CONFIG_FEATURE_BLKID_TYPE=y', '# CONFIG_FEATURE_BLKID_TYPE is not set')
                         .replace('CONFIG_MOUNTPOINT=y', '# CONFIG_MOUNTPOINT is not set'), self.base())

    def test_authentication_feature_cannot_disappear(self):
        with self.assertRaisesRegex(ValueError, 'FEATURE_SHADOWPASSWDS'):
            self.configure(self.base().replace('CONFIG_FEATURE_SHADOWPASSWDS=y\n', ''))

    def test_ambiguous_source_config_fails_closed(self):
        with self.assertRaisesRegex(ValueError, 'BLKID'):
            self.configure(self.base() + 'CONFIG_BLKID=y\n')

    def test_cbq_fallback_supports_old_and_new_cross_headers(self):
        # Synthetic UAPI fixtures exercise both sides of the real source patch.
        patch = ROOT / 'patches/busybox/0001-cbq-old-kernel-headers.patch'
        original = (
            '/* Derived from the following kernel commit, which removed the CBQ UAPI:\n'
            ' * https://git.launchpad.net/~ubuntu-kernel/ubuntu/+source/linux/+git/noble/commit/?id=33241dca486264193ed68167c8eeae1fb197f3df\n'
            ' */\n\n/* CBQ section */\n\n#define TC_CBQ_MAXPRIO\t\t8\n'
            'struct tc_cbq_lssopt { int fallback; };\n'
            'enum {\n\tTCA_CBQ_UNSPEC,\n\t__TCA_CBQ_MAX,\n};\n\n'
            '#define TCA_CBQ_MAX\t(__TCA_CBQ_MAX - 1)\n')
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / 'networking').mkdir()
            (directory / 'linux').mkdir()
            header = directory / 'networking/cbq_compat.h'
            header.write_text(original)
            (directory / 'check.c').write_text('#include "networking/cbq_compat.h"\n'
                                              'struct tc_cbq_lssopt value;\n')
            subprocess.run(['git', 'init', '-q', tmp], check=True)
            subprocess.run(['git', '-C', tmp, 'apply', '--check', str(patch)], check=True, capture_output=True)
            subprocess.run(['git', '-C', tmp, 'apply', str(patch)], check=True, capture_output=True)
            for old_headers in (True, False):
                with self.subTest(old_headers=old_headers):
                    (directory / 'linux/pkt_sched.h').write_text(
                        '#define TCA_CBQ_MAX 8\nstruct tc_cbq_lssopt { int kernel; };\n'
                        if old_headers else '/* CBQ removed from newer UAPI */\n')
                    result = subprocess.run(['cc', '-Wall', '-Werror', '-fsyntax-only', '-I', tmp,
                                             str(directory / 'check.c')], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
