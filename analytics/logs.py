from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from config import LOG_PATH


def append_session_log(record: dict[str, Any], path: Path = LOG_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    row = pd.DataFrame([record])
    row.to_csv(path, mode="a", header=not path.exists(), index=False)


def load_session_logs(path: Path = LOG_PATH) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def summarize_session_logs(path: Path = LOG_PATH) -> dict[str, Any]:
    dataframe = load_session_logs(path)
    if dataframe.empty:
        return {"runs": 0, "modes": {}, "latest": None}
    return {
        "runs": int(len(dataframe)),
        "modes": dataframe["mode"].value_counts().to_dict() if "mode" in dataframe.columns else {},
        "latest": dataframe.iloc[-1].to_dict(),
    }


def build_log_record(mode: str, **payload: Any) -> dict[str, Any]:
    return {"timestamp": datetime.now(timezone.utc).isoformat(), "mode": mode, **payload}

