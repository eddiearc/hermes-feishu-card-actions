"""Parsing for Feishu card-action events exposed by Hermes."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import re
from typing import Any


VALID_ACTIONS = frozenset({"done", "skip", "snooze_10"})
_KANBAN_TASK_ID = re.compile(r"t_[0-9a-f]{8}\Z")


@dataclass(frozen=True, slots=True)
class CardAction:
    action: str
    message_id: str
    chat_id: str
    operator_id: str
    token: str
    kanban_task_id: str | None = None
    reminder_key: str | None = None


def is_checkin_value(value: Any) -> bool:
    """Return whether a callback value belongs to this plugin's v1 namespace."""

    return (
        isinstance(value, Mapping)
        and value.get("type") == "hermes_checkin"
        and type(value.get("version")) is int
        and value.get("version") == 1
        and value.get("action") in VALID_ACTIONS
    )


def parse_card_action(message_event: Any) -> CardAction | None:
    """Parse Hermes ``MessageEvent.raw_message`` in the official SDK shape."""

    raw_message = getattr(message_event, "raw_message", None)
    event = getattr(raw_message, "event", None)
    action_object = getattr(event, "action", None)
    value = getattr(action_object, "value", None)
    if not is_checkin_value(value):
        return None
    assert isinstance(value, Mapping)

    context = getattr(event, "context", None)
    operator = getattr(event, "operator", None)
    fields = {
        "message_id": getattr(context, "open_message_id", None),
        "chat_id": getattr(context, "open_chat_id", None),
        "operator_id": getattr(operator, "open_id", None),
        "token": getattr(event, "token", None),
    }
    if not all(isinstance(item, str) and item for item in fields.values()):
        return None

    task_id = value.get("kanban_task_id")
    if not isinstance(task_id, str) or _KANBAN_TASK_ID.fullmatch(task_id) is None:
        task_id = None

    reminder_key = value.get("reminder_key")
    if not isinstance(reminder_key, str) or not reminder_key.strip() or len(reminder_key) > 128:
        reminder_key = None

    return CardAction(
        action=value["action"],
        message_id=fields["message_id"],
        chat_id=fields["chat_id"],
        operator_id=fields["operator_id"],
        token=fields["token"],
        kanban_task_id=task_id,
        reminder_key=reminder_key,
    )
