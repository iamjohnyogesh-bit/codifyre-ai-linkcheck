"""CLI: python -m linkcheck <dir> [--online] [--out DIR] [--fail]"""
import argparse
import csv
import os

from .dashboard import BAD, render_dashboard
from .scanner import scan, summarize


def main(argv=None):
    ap = argparse.ArgumentParser(prog="linkcheck",
                                 description="Find broken links and anchors in Markdown and HTML docs.")
    ap.add_argument("root", help="directory with .md / .html files")
    ap.add_argument("--online", action="store_true", help="also check external http(s) links")
    ap.add_argument("--timeout", type=int, default=8, help="seconds per external request")
    ap.add_argument("--out", default="out", help="output directory (default: out)")
    ap.add_argument("--fail", action="store_true", help="exit 1 if any broken link is found (for CI)")
    args = ap.parse_args(argv)

    if not os.path.isdir(args.root):
        ap.error(f"not a directory: {args.root}")
    results = scan(args.root, online=args.online, timeout=args.timeout)
    summary = summarize(results)

    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "dashboard.html"), "w", encoding="utf-8") as fh:
        fh.write(render_dashboard(results, summary, os.path.basename(os.path.abspath(args.root))))
    with open(os.path.join(args.out, "links.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "line", "target", "kind", "status", "detail"])
        for r in results:
            w.writerow([r.file, r.line, r.target, r.kind, r.status, r.detail])

    print(f"Scanned {summary['total']} links: {summary['ok']} ok, {summary['broken']} broken, "
          f"{summary['unchecked']} unchecked")
    for r in results:
        if r.status in BAD:
            print(f"  BROKEN {r.file}:{r.line}  {r.target}  ({r.detail})")
    print(f"\nWrote: {args.out}/dashboard.html, {args.out}/links.csv")
    return 1 if (args.fail and summary["broken"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
