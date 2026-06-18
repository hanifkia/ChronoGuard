"""
Centralised colour definitions for the ts-monitor dashboard.
Import from here rather than hard-coding hex values in page files.
"""

from __future__ import annotations

# ── Reliability band colours ──────────────────────────────────────────────────
BAND_COLOURS: dict[str, str] = {
    "GREEN": "#2ecc71",
    "YELLOW": "#f1c40f",
    "ORANGE": "#e67e22",
    "RED": "#e74c3c",
}

BAND_BG_COLOURS: dict[str, str] = {
    "GREEN": "#eafaf1",
    "YELLOW": "#fef9e7",
    "ORANGE": "#fef5e4",
    "RED": "#fdedec",
}

BAND_EMOJIS: dict[str, str] = {
    "GREEN": "🟢",
    "YELLOW": "🟡",
    "ORANGE": "🟠",
    "RED": "🔴",
}

# ── Alert level colours ───────────────────────────────────────────────────────
ALERT_COLOURS: dict[str, str] = {
    "INFO": "#3498db",
    "WARNING": "#f39c12",
    "CRITICAL": "#e74c3c",
}

# ── Chart palette (categorical) ───────────────────────────────────────────────
CHART_PALETTE: list[str] = [
    "#3498db",  # blue
    "#e74c3c",  # red
    "#2ecc71",  # green
    "#f39c12",  # orange
    "#9b59b6",  # purple
    "#1abc9c",  # teal
    "#e67e22",  # dark orange
    "#34495e",  # dark grey
]

# ── Drift severity gradient ───────────────────────────────────────────────────
# Used for colouring PSI bin bars, severity axes, etc.
SEVERITY_LOW = "#2ecc71"  # green   — 0.0 – 0.33
SEVERITY_MEDIUM = "#f1c40f"  # yellow  — 0.33 – 0.66
SEVERITY_HIGH = "#e74c3c"  # red     — 0.66 – 1.0


def severity_colour(severity: float) -> str:
    """Return a hex colour matching a normalised severity value [0, 1]."""
    if severity < 0.33:
        return SEVERITY_LOW
    if severity < 0.66:
        return SEVERITY_MEDIUM
    return SEVERITY_HIGH


def band_colour(band: str) -> str:
    """Return the primary hex colour for a reliability band string."""
    return BAND_COLOURS.get(band.upper(), "#95a5a6")
