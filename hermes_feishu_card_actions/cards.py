"""Reusable Feishu/Lark Schema 2.0 card builders."""

from __future__ import annotations


_ACTIONS = (
    ("done", "✅ 已完成", "primary"),
    ("skip", "↩️ 跳过", "default"),
    ("snooze_10", "⏰ 延后 10 分钟", "default"),
)


def build_checkin_card(
    *,
    title: str,
    prompt: str,
    kanban_task_id: str | None = None,
    reminder_key: str | None = None,
    mention_all: bool = False,
) -> dict[str, object]:
    """Build a namespaced check-in card using Feishu Card JSON Schema 2.0."""

    rendered_prompt = f"<at id=all></at>\n{prompt}" if mention_all else prompt
    elements: list[dict[str, object]] = [{"tag": "markdown", "content": rendered_prompt}]
    for action, label, button_type in _ACTIONS:
        value: dict[str, object] = {
            "type": "hermes_checkin",
            "version": 1,
            "action": action,
        }
        if kanban_task_id is not None:
            value["kanban_task_id"] = kanban_task_id
        if reminder_key is not None:
            value["reminder_key"] = reminder_key
        elements.append(
            {
                "tag": "button",
                "text": {"tag": "plain_text", "content": label},
                "type": button_type,
                "behaviors": [{"type": "callback", "value": value}],
            }
        )

    return {
        "schema": "2.0",
        "config": {"update_multi": True},
        "header": {
            "title": {"tag": "plain_text", "content": title},
            "template": "blue",
        },
        "body": {"elements": elements},
    }
