"""
Fonts and print CSS bundled with generated documents.

The backend image ships only DejaVu fonts, so BC Sans (SIL OFL 1.1, see
assets/fonts/LICENSE_OFL.txt) is bundled here. Fonts are inlined as data:
URLs so WeasyPrint's URL fetcher can stay limited to data: and never read
files or call the network.
"""

import base64
import hashlib
from functools import lru_cache
from pathlib import Path

ASSETS_DIR = Path(__file__).parent / "assets"

# (file, font-style, font-weight)
_BC_SANS_FACES = (
    ("BCSans-Regular.woff2", "normal", 400),
    ("BCSans-Italic.woff2", "italic", 400),
    ("BCSans-Bold.woff2", "normal", 700),
    ("BCSans-BoldItalic.woff2", "italic", 700),
)


@lru_cache(maxsize=1)
def font_face_css() -> str:
    rules = []
    for file_name, style, weight in _BC_SANS_FACES:
        data = base64.b64encode((ASSETS_DIR / "fonts" / file_name).read_bytes())
        rules.append(
            "@font-face {"
            ' font-family: "BC Sans";'
            f" font-style: {style}; font-weight: {weight};"
            f' src: url("data:font/woff2;base64,{data.decode()}") format("woff2");'
            " }"
        )
    return "\n".join(rules)


@lru_cache(maxsize=1)
def print_css() -> str:
    return (ASSETS_DIR / "css" / "print.css").read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def assets_version() -> str:
    """SHA-256 over the print CSS and fonts, recorded with each rendered file."""
    digest = hashlib.sha256(print_css().encode())
    for file_name, _, _ in _BC_SANS_FACES:
        digest.update((ASSETS_DIR / "fonts" / file_name).read_bytes())
    return digest.hexdigest()
