"""Runtime wiring for the installable Hermes plugin."""
from __future__ import annotations

import logging
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from .events import CardAction
from .feishu import FeishuCardUpdater
from .hook import make_pre_gateway_dispatch
from .processor import ActionProcessor, JsonDedupStore, JsonSnoozeScheduler

logger = logging.getLogger(__name__)


class KanbanRecorder:
    def __init__(self, hermes_bin: str | None = None) -> None:
        self.hermes_bin = hermes_bin or shutil.which("hermes") or "hermes"

    def record(self, action: CardAction, status_text: str, occurred_at: datetime) -> None:
        if not action.kanban_task_id:
            return
        parts = [
            f"{status_text} 飞书卡片打卡",
            f"- 操作人：{action.operator_id}",
            f"- 操作时间：{occurred_at.isoformat()}",
        ]
        if action.reminder_key:
            parts.append(f"- 提醒：{action.reminder_key}")
        subprocess.run(
            [
                self.hermes_bin,
                "kanban",
                "comment",
                action.kanban_task_id,
                "--author",
                "feishu-card-actions",
                "\n".join(parts),
            ],
            check=True,
            timeout=20,
            capture_output=True,
            text=True,
        )


class BackgroundProcessor:
    def __init__(self, processor: ActionProcessor) -> None:
        self.processor = processor
        self.executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="feishu-card-actions")

    def submit(self, action: CardAction) -> bool:
        future = self.executor.submit(self.processor.process, action)
        future.add_done_callback(self._log_failure)
        return True

    @staticmethod
    def _log_failure(future) -> None:
        try:
            future.result()
        except Exception:
            logger.exception("Feishu card action processing failed")


def create_hook():
    hermes_home = Path(os.getenv("HERMES_HOME", "~/.hermes")).expanduser()
    processor = ActionProcessor(
        updater=FeishuCardUpdater(),
        recorder=KanbanRecorder(),
        dedup=JsonDedupStore(hermes_home / "state" / "feishu-card-actions.json"),
        snooze_scheduler=JsonSnoozeScheduler(
            hermes_home / "state" / "pushup_break_reminder_state.json"
        ),
    )
    return make_pre_gateway_dispatch(BackgroundProcessor(processor))
