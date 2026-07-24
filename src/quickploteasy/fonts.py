"""Register the vendored Inter typeface with matplotlib.

quickploteasy ships static instances of Inter (SIL Open Font License) so its output
looks the same everywhere without depending on system fonts. Registration is
idempotent and best-effort: if the font files are missing for any reason we
silently fall back to whatever sans-serif matplotlib can find.
"""

from __future__ import annotations

from pathlib import Path

_FONT_DIR = Path(__file__).parent / "assets" / "fonts"
_registered: bool | None = None

# Preference order: Inter first, then clean system fallbacks, never DejaVu first.
SANS_STACK = ["Inter", "Liberation Sans", "Arial", "Helvetica", "DejaVu Sans"]


def register() -> bool:
    """Register bundled fonts with matplotlib. Returns True if Inter is usable."""
    global _registered
    if _registered is not None:
        return _registered

    ok = False
    try:
        from matplotlib import font_manager

        for ttf in sorted(_FONT_DIR.glob("*.ttf")):
            font_manager.fontManager.addfont(str(ttf))
        names = {f.name for f in font_manager.fontManager.ttflist}
        ok = "Inter" in names
    except Exception:  # pragma: no cover - defensive
        ok = False

    _registered = ok
    return ok


def has_inter() -> bool:
    """True if Inter is registered and available."""
    return register()
