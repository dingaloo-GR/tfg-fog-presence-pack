"""Run: python versioning/test_open_compliance_items.py"""

import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_release_channels as crc  # noqa: E402


def output_of(fn, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        result = fn(*args)
    return result, out.getvalue()


class OpenComplianceItems(unittest.TestCase):
    def checklist(self, text):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "RELEASE_CHECKLIST.md"
        path.write_text(text, encoding="utf-8")
        return path

    def test_only_unticked_lines_under_the_heading(self):
        path = self.checklist("## Other\n- [ ] not this\n## Open compliance items\n- [ ] A1 ask\n- [x] A2 done\n## Later\n- [ ] nor this\n")
        self.assertEqual(crc.open_compliance_items(path), ["A1 ask"])
        _, text = output_of(crc.warn_open_compliance_items, path)
        self.assertIn("1 open compliance item(s)", text)
        self.assertIn("A1 ask", text)
        self.assertNotIn("A2", text)

    def test_all_ticked_is_silent(self):
        path = self.checklist("## Open compliance items\n- [x] A1\n")
        self.assertEqual(output_of(crc.warn_open_compliance_items, path)[1], "")

    def test_missing_file_or_heading_warns(self):
        for path in (Path("no-such-folder") / "x.md", self.checklist("# nothing here\n")):
            self.assertIn("could not read", output_of(crc.warn_open_compliance_items, path)[1])

    def test_the_real_list_is_readable(self):
        self.assertIsNotNone(crc.open_compliance_items(crc.CHECKLIST))

    def test_dry_run_warns_without_adding_a_problem(self):
        """The same release folder gives the same result with and without open items."""
        with tempfile.TemporaryDirectory() as folder:
            results = []
            for items in (["A1 ask"], []):
                with mock.patch.object(sys, "argv", ["check", "--release-dir", folder]), \
                        mock.patch.object(crc, "open_compliance_items", return_value=items):
                    results.append(output_of(crc.main))
        (code_open, text_open), (code_none, text_none) = results
        self.assertIn("warn  A1 ask", text_open)
        self.assertNotIn("warn", text_none)
        self.assertEqual(code_open, code_none)
        self.assertEqual(text_open.splitlines()[-1], text_none.splitlines()[-1])


if __name__ == "__main__":
    unittest.main()
