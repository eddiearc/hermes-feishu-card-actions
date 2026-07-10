from pathlib import Path

from hermes_feishu_card_actions.events import CardAction
from hermes_feishu_card_actions.processor import ActionProcessor, JsonDedupStore


class FakeUpdater:
    def __init__(self):
        self.calls = []

    def update(self, action, card):
        self.calls.append((action, card))


class FakeRecorder:
    def __init__(self):
        self.calls = []

    def record(self, action, status_text, occurred_at):
        self.calls.append((action, status_text, occurred_at))


def action(token="tok", state="done"):
    return CardAction(
        action=state,
        message_id="om_message",
        chat_id="oc_chat",
        operator_id="ou_operator",
        token=token,
        kanban_task_id="t_deadbeef",
        reminder_key="2026-07-10 12:00",
    )


def test_processor_updates_card_records_kanban_and_persists_dedup(tmp_path: Path):
    updater = FakeUpdater()
    recorder = FakeRecorder()
    store = JsonDedupStore(tmp_path / "dedup.json")
    processor = ActionProcessor(updater=updater, recorder=recorder, dedup=store)

    assert processor.process(action()) is True
    assert len(updater.calls) == 1
    assert updater.calls[0][1]["schema"] == "2.0"
    assert "已完成" in updater.calls[0][1]["body"]["elements"][0]["content"]
    assert len(recorder.calls) == 1

    # A fresh store instance proves the token was persisted, not just cached.
    again = ActionProcessor(
        updater=FakeUpdater(),
        recorder=FakeRecorder(),
        dedup=JsonDedupStore(tmp_path / "dedup.json"),
    )
    assert again.process(action()) is False


def test_processor_snooze_card_is_explicitly_record_only(tmp_path: Path):
    updater = FakeUpdater()
    processor = ActionProcessor(
        updater=updater,
        recorder=FakeRecorder(),
        dedup=JsonDedupStore(tmp_path / "dedup.json"),
    )

    assert processor.process(action(token="snooze", state="snooze_10")) is True
    content = updater.calls[0][1]["body"]["elements"][0]["content"]
    assert "已延后 10 分钟" in content
    assert "仅记录状态" in content
