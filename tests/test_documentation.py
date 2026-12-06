"""Keep the current entry points from reviving obsolete installation advice."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DocumentationSafety(unittest.TestCase):
    def test_readme_describes_boot_only_artifacts_not_flashable_rom(self):
        readme = (ROOT / 'README.md').read_text()
        self.assertNotIn('flashable', readme.lower())
        self.assertIn('DO NOT FLASH', readme)
        self.assertIn('rootfs_included: false', readme)

    def test_readme_links_canonical_consumer_log(self):
        first_line = (ROOT / 'README.md').read_text().splitlines()[0]
        self.assertIn('[progress.md](progress.md)', first_line)

    def test_uppercase_progress_is_only_a_compatibility_pointer(self):
        pointer = (ROOT / 'PROGRESS.md').read_text()
        self.assertIn('[progress.md](progress.md)', pointer)
        self.assertNotIn('35–40%', pointer)
        self.assertNotIn('Flash it', pointer)
        self.assertLess(len(pointer.splitlines()), 12)


if __name__ == '__main__':
    unittest.main()
