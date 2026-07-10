from hermes_feishu_card_actions import build_checkin_card


def test_build_checkin_card_uses_schema_2_callback_behaviors():
    card = build_checkin_card(
        title="Daily check-in",
        prompt="Did you finish the task?",
        kanban_task_id="t_deadbeef",
        reminder_key="2026-07-10 12:00",
        mention_all=True,
    )

    assert card["schema"] == "2.0"
    assert card["body"]["elements"][0]["content"].startswith("<at id=all></at>")
    assert "action" not in {element["tag"] for element in card["body"]["elements"]}

    buttons = [
        element
        for element in card["body"]["elements"]
        if element["tag"] == "button"
    ]
    assert len(buttons) == 3
    assert [button["behaviors"][0]["value"]["action"] for button in buttons] == [
        "done",
        "skip",
        "snooze_10",
    ]
    assert all(
        button["behaviors"]
        == [
            {
                "type": "callback",
                "value": {
                    "type": "hermes_checkin",
                    "version": 1,
                    "action": button["behaviors"][0]["value"]["action"],
                    "kanban_task_id": "t_deadbeef",
                    "reminder_key": "2026-07-10 12:00",
                },
            }
        ]
        for button in buttons
    )
