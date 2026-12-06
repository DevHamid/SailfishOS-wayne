"""Check rescue BusyBox overrides without building or booting a kernel."""
import importlib.util
from pathlib import Path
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


if __name__ == '__main__':
    unittest.main()
