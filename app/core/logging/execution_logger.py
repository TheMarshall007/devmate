from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


LOG_DIR = Path("logs/executions")


def _ensure_log_dir() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)


def _timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%dT%H-%M-%S-%f")


def create_execution_log_file() -> Path:
    _ensure_log_dir()
    return LOG_DIR / f"{_timestamp()}.jsonl"


def append_log_event(log_file: Path, event_type: str, payload: dict[str, Any]) -> None:
    record = {
        "timestamp": datetime.now().isoformat(),
        "type": event_type,
        "payload": payload,
    }

    with log_file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")