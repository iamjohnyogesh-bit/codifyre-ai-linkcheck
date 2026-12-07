# Codifyre AI - LinkCheck

Find broken links and broken `#anchors` in your Markdown and HTML docs before your readers do. Point it at a folder, get a report, a CSV and a dashboard.

Built by **Codifyre AI** - small, dependency-free tools that do one job well.

## What it checks

- Relative file links in `.md` and `.html` (`[text](page.md)`, `<a href>`, `<img src>`).
- Anchors: `page.md#section` is checked against the real headings of the target file, using GitHub-style slugs (duplicate headings get `-1`, `-2`). `#id` attributes in HTML count too.
- Same-file anchors like `[x](#usage)`.
- Links inside code fences and inline code are ignored.
- External `http(s)` links are listed offline, and actually checked with `--online` (HEAD requests, cached per URL).
- `--fail` exits with code 1 when anything is broken, so it works in CI.

## Quickstart

```bash
git clone https://github.com/iamjohnyogesh-bit/codifyre-ai-linkcheck.git
cd codifyre-ai-linkcheck
python gen_sample.py              # writes a small docs/ folder with good and broken links
python -m linkcheck docs
```

Sample output:

```
Scanned 23 links: 12 ok, 9 broken, 2 unchecked
  BROKEN index.md:4  CHANGELOG.md  (target file not found)
  BROKEN index.md:5  migrate.md  (target file not found)
  BROKEN install.md:7  #troubleshooting-tips  (no heading or id 'troubleshooting-tips')
  BROKEN install.md:8  usage.md#pricing  (no heading or id 'pricing')
  BROKEN page.html:2  #bottom  (no heading or id 'bottom')
  BROKEN page.html:2  img/missing.png  (target file not found)
  BROKEN usage.md:4  img/logo.png  (target file not found)
  BROKEN api/reference.md:4  auth.md  (target file not found)
  BROKEN api/reference.md:4  ../usage.md#nope  (no heading or id 'nope')

Wrote: out/dashboard.html, out/links.csv
```

Open `out/dashboard.html` for the dark/light dashboard.

## Options

```bash
python -m linkcheck DIR [--online] [--timeout 8] [--out out] [--fail]
```

## Use in CI

```bash
python -m linkcheck . --fail
```

## Run the tests

```bash
python -m unittest discover -s tests -v   # 13 tests
```

## Privacy

Offline by default. Only `--online` makes network requests, and only to the URLs in your docs.

## License

MIT - see [LICENSE](LICENSE).
