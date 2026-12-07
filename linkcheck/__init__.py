"""linkcheck - find broken links and anchors in Markdown and HTML docs."""
from .scanner import scan, Link

__version__ = "1.0.0"
__all__ = ["scan", "Link"]
