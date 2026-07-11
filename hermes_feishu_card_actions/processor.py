"""Background-safe card action processing, idempotency, and result cards."""
from __future__ import annotations

import fcntl
import json
import os
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Protocol
from zoneinfo import ZoneInfo

from .events import CardAction

TZ = ZoneInfo("Asia/Shanghai")


class CardUpdater(Protocol):
    def update(self, action: CardAction, card: dict[str, object]) -> None: ...


class ActionRecorder(Protocol):
    def record(self, action: CardAction, status_text: str, occurred_at: datetime) -> None: ...


class SnoozeScheduler(Protocol):
    def schedule(self, action: CardAction, occurred_at: datetime, minutes: int) -> None: ...


class JsonDedupStore:
    """Small persistent token set written atomically under HERMES_HOME."""

    def __init__(self, path: Path, *, max_entries: int = 500) -> None:
        self.path = path
        self.max_entries = max_entries
        self._lock = threading.Lock()

    def claim(self, token: str) -> bool:
        with self._lock:
            tokens: list[str] = []
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict) and isinstance(raw.get("tokens"), list):
                    tokens = [str(x) for x in raw["tokens"] if isinstance(x, str)]
            except (OSError, ValueError, TypeError):
                pass
            if token in tokens:
                return False
            tokens.append(token)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp = self.path.with_suffix(self.path.suffix + ".tmp")
            temp.write_text(
                json.dumps({"tokens": tokens[-self.max_entries :]}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            os.replace(temp, self.path)
            return True


class JsonSnoozeScheduler:
    """Append a follow-up to the reminder watchdog's JSON state safely."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.lock_path = path.with_suffix(path.suffix + ".lock")

    def schedule(self, action: CardAction, occurred_at: datetime, minutes: int) -> None:
        due_at = occurred_at.astimezone(TZ) + timedelta(minutes=minutes)
        item = {
            "source_key": action.reminder_key or action.token,
            "due_at": due_at.isoformat(timespec="seconds"),
            "label": "延后提醒：补做 1 组俯卧撑",
            "slot": "snooze",
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.lock_path.open("a+", encoding="utf-8") as lock_file:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
            state: dict[str, object] = {}
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    state = loaded
            except (OSError, ValueError, TypeError):
                pass
            existing = state.get("snoozed")
            snoozed = list(existing) if isinstance(existing, list) else []
            snoozed.append(item)
            state["snoozed"] = snoozed
            temp = self.path.with_suffix(self.path.suffix + ".tmp")
            temp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temp, self.path)
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


_STATUS = {
    "done": ("✅ 已完成", "green"),
    "skip": ("↩️ 已跳过", "grey"),
    "snooze_10": ("⏰ 已延后 10 分钟，会再次提醒", "orange"),
}


def build_resolved_card(action: CardAction, occurred_at: datetime) -> dict[str, object]:
    status, template = _STATUS[action.action]
    lines = [
        status,
        f"操作人：`{action.operator_id}`",
        f"时间：{occurred_at.astimezone(TZ).strftime('%Y-%m-%d %H:%M:%S')}（北京时间）",
    ]
    if action.reminder_key:
        lines.insert(1, f"提醒：{action.reminder_key}")
    return {
        "schema": "2.0",
        "config": {"update_multi": True},
        "header": {
            "title": {"tag": "plain_text", "content": "打卡结果"},
            "template": template,
        },
        "body": {"elements": [{"tag": "markdown", "content": "\n".join(lines)}]},
    }


class ActionProcessor:
    def __init__(
        self,
        *,
        updater: CardUpdater,
        recorder: ActionRecorder,
        dedup: JsonDedupStore,
        snooze_scheduler: SnoozeScheduler | None = None,
    ) -> None:
        self.updater = updater
        self.recorder = recorder
        self.dedup = dedup
        self.snooze_scheduler = snooze_scheduler

    def process(self, action: CardAction) -> bool:
        if not self.dedup.claim(action.token):
            return False
        occurred_at = datetime.now(TZ)
        status_text = _STATUS[action.action][0]
        if action.action == "snooze_10":
            if self.snooze_scheduler is None:
                raise RuntimeError("snooze requested but no scheduler is configured")
            self.snooze_scheduler.schedule(action, occurred_at, 10)
        self.updater.update(action, build_resolved_card(action, occurred_at))
        self.recorder.record(action, status_text, occurred_at)
        return True
