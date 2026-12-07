import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from linkcheck.scanner import scan, slugify, summarize, anchors_for


def make(tmp, files):
    for p, body in files.items():
        full = os.path.join(tmp, p)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(body)


class SlugTest(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(slugify("Quick Start"), "quick-start")

    def test_punctuation_and_code(self):
        self.assertEqual(slugify("Advanced `Options`!"), "advanced-options")

    def test_duplicate_headings(self):
        with tempfile.TemporaryDirectory() as t:
            make(t, {"a.md": "# Intro\n## Notes\n## Notes\n"})
            self.assertEqual(anchors_for(os.path.join(t, "a.md")), {"intro", "notes", "notes-1"})


class ScanTest(unittest.TestCase):
    def run_scan(self, files, **kw):
        with tempfile.TemporaryDirectory() as t:
            make(t, files)
            return scan(t, **kw)

    def statuses(self, res):
        return {(r.file, r.target): r.status for r in res}

    def test_good_and_broken_file(self):
        res = self.run_scan({"a.md": "[b](b.md) [c](c.md)\n", "b.md": "# B\n"})
        st = self.statuses(res)
        self.assertEqual(st[("a.md", "b.md")], "ok")
        self.assertEqual(st[("a.md", "c.md")], "broken_file")

    def test_anchor_checks(self):
        res = self.run_scan({"a.md": "[x](b.md#hello-world) [y](b.md#nope) [z](#self)\n# Self\n",
                             "b.md": "## Hello World\n"})
        st = self.statuses(res)
        self.assertEqual(st[("a.md", "b.md#hello-world")], "ok")
        self.assertEqual(st[("a.md", "b.md#nope")], "broken_anchor")
        self.assertEqual(st[("a.md", "#self")], "ok")

    def test_code_fences_and_inline_code_ignored(self):
        res = self.run_scan({"a.md": "```\n[x](gone.md)\n```\n`[y](gone2.md)`\n"})
        self.assertEqual(res, [])

    def test_external_unchecked_offline(self):
        res = self.run_scan({"a.md": "[e](https://example.com)\n"})
        self.assertEqual(res[0].status, "unchecked")

    def test_mailto_ok(self):
        res = self.run_scan({"a.md": "[m](mailto:a@b.co)\n"})
        self.assertEqual(res[0].status, "ok")

    def test_relative_parent_paths(self):
        res = self.run_scan({"d/a.md": "[up](../top.md)\n", "top.md": "# T\n"})
        self.assertEqual(res[0].status, "ok")

    def test_html_links(self):
        res = self.run_scan({"p.html": '<h1 id="top">x</h1><a href="#top">a</a><a href="#no">b</a><img src="m.png">'})
        st = {r.target: r.status for r in res}
        self.assertEqual(st["#top"], "ok")
        self.assertEqual(st["#no"], "broken_anchor")
        self.assertEqual(st["m.png"], "broken_file")

    def test_summary(self):
        res = self.run_scan({"a.md": "[b](b.md) [c](c.md)\n", "b.md": "# B\n"})
        s = summarize(res)
        self.assertEqual((s["total"], s["ok"], s["broken"]), (2, 1, 1))


class CliTest(unittest.TestCase):
    def test_end_to_end_sample(self):
        with tempfile.TemporaryDirectory() as t:
            r = subprocess.run([sys.executable, os.path.join(ROOT, "gen_sample.py")], cwd=t,
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            out = os.path.join(t, "out")
            r = subprocess.run([sys.executable, "-m", "linkcheck", os.path.join(t, "docs"), "--out", out, "--fail"],
                               cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("BROKEN", r.stdout)
            html = open(os.path.join(out, "dashboard.html"), encoding="utf-8").read()
            self.assertIn("Codifyre AI", html)
            self.assertIn("theme-toggle", html)
            self.assertTrue(os.path.getsize(os.path.join(out, "links.csv")) > 100)

    def test_clean_docs_exit_zero(self):
        with tempfile.TemporaryDirectory() as t:
            make(t, {"a.md": "# A\n[a](#a)\n"})
            r = subprocess.run([sys.executable, "-m", "linkcheck", t, "--out", os.path.join(t, "o"), "--fail"],
                               cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
