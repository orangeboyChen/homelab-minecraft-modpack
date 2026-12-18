# File: tests/test_conventions.py
# Created: 2026-12-18
# Description: Tests the PR title and commit subject convention gate.

import unittest

from scripts.check_conventions import valid_subject


class ConventionTests(unittest.TestCase):
    def test_accepts_english_conventional_subjects(self):
        self.assertTrue(valid_subject("feat(pack): add a mod"))
        self.assertTrue(valid_subject("fix(ci)!: correct release assets"))

    def test_rejects_nonconventional_or_nonenglish_subjects(self):
        self.assertFalse(valid_subject("Update things"))
        self.assertFalse(valid_subject("feat: 添加模组"))
        self.assertFalse(valid_subject("feat(pack): 123 invalid"))


if __name__ == "__main__":
    unittest.main()
