"""Create a small docs folder with a mix of good and broken links."""
import os

FILES = {
    "docs/index.md": """# Project Docs

Start with the [install guide](install.md) or jump to [usage](usage.md#quick-start).
See the [API reference](api/reference.md#endpoints) and the [changelog](CHANGELOG.md).
Old page: [migration](migrate.md). Email us: [help](mailto:help@example.com).
Site: [Example](https://example.com/docs)

```
[ignored](not-a-real-link.md)
```
""",
    "docs/install.md": """# Install

## Requirements
Python 3.9+. Back to [home](index.md).

## Steps
Run the [quick start](usage.md#quick-start), then read [troubleshooting](#troubleshooting-tips).
Missing section: [pricing](usage.md#pricing).
""",
    "docs/usage.md": """# Usage

## Quick Start
Details in the [API](api/reference.md). Logo: ![logo](img/logo.png)

## Advanced `Options`
See [Install Steps](install.md#steps) and [Requirements](install.md#requirements).
""",
    "docs/api/reference.md": """# API Reference

## Endpoints
Back to [index](../index.md). Broken: [auth](auth.md), [usage](../usage.md#nope).
""",
    "docs/page.html": """<html><body><h1 id="top">Page</h1><a href="index.md">docs</a>
<a href="#top">top</a> <a href="#bottom">bottom</a> <img src="img/missing.png">
<a href="https://example.org/page">ext</a></body></html>
""",
}

for path, body in FILES.items():
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(body)
print("wrote sample docs under docs/")
