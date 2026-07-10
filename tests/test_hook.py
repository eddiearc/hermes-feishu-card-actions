from types import SimpleNamespace
from unittest.mock import Mock

from hermes_feishu_card_actions import make_pre_gateway_dispatch


def test_pre_gateway_dispatch_skips_and_schedules_background_processor():
    event = SimpleNamespace(
        raw_message=SimpleNamespace(
            event=SimpleNamespace(
                action=SimpleNamespace(
                    value={
                        "type": "hermes_checkin",
                        "version": 1,
                        "action": "skip",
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
    background_processor = Mock()
    hook = make_pre_gateway_dispatch(background_processor)

    result = hook(event=event, gateway=object(), session_store=object())

    assert result == {"action": "skip"}
    queued_action = background_processor.submit.call_args.args[0]
    assert queued_action.action == "skip"
    assert queued_action.token == "callback-token"
