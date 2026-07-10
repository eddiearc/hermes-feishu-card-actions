from types import SimpleNamespace

from hermes_feishu_card_actions import parse_card_action


def test_parse_card_action_reads_official_feishu_sdk_shape():
    message_event = SimpleNamespace(
        raw_message=SimpleNamespace(
            event=SimpleNamespace(
                action=SimpleNamespace(
                    value={
                        "type": "hermes_checkin",
                        "version": 1,
                        "action": "done",
                        "kanban_task_id": "t_deadbeef",
                    }
                ),
                context=SimpleNamespace(
                    open_message_id="om_message",
                    open_chat_id="oc_chat",
                ),
                operator=SimpleNamespace(open_id="ou_operator"),
                token="callback-token",
            )
        )
    )

    parsed = parse_card_action(message_event)

    assert parsed is not None
    assert parsed.action == "done"
    assert parsed.message_id == "om_message"
    assert parsed.chat_id == "oc_chat"
    assert parsed.operator_id == "ou_operator"
    assert parsed.token == "callback-token"
    assert parsed.kanban_task_id == "t_deadbeef"
