"""Report rendering: HTML (Jinja2) and JSON."""

from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

from tsmonitor.domain.models import MonitoringResult

TEMPLATE_DIR = Path(__file__).resolve().parents[3] / "templates"


def _serialize(obj: Any) -> Any:
    if is_dataclass(obj) and not isinstance(obj, type):
        return {k: _serialize(v) for k, v in asdict(obj).items()}
    if isinstance(obj, list):
        return [_serialize(v) for v in obj]
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    return obj


def to_json(result: MonitoringResult) -> str:
    return json.dumps(_serialize(result), indent=2, default=str)


def to_html(result: MonitoringResult, out_path: str | Path) -> Path:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=select_autoescape(["html"]),
    )
    template = env.get_template("report.html.j2")
    html = template.render(
        result=_serialize(result),
        generated_at=datetime.now(UTC).isoformat(timespec="seconds"),
    )
    out = Path(out_path)
    out.write_text(html, encoding="utf-8")
    return out
