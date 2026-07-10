import json
from types import SimpleNamespace

from hermes_feishu_card_actions.feishu import FeishuCardUpdater
from hermes_feishu_card_actions.events import CardAction


class Response:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self):
        return b'{"code":0,"msg":"success"}'


def test_updater_uses_patch_message_api_without_exposing_token():
    seen = {}

    def opener(request, timeout):
        seen["request"] = request
        seen["timeout"] = timeout
        return Response()

    updater = FeishuCardUpdater(token_provider=lambda: "secret-token", opener=opener)
    action = CardAction("done", "om_123", "oc_123", "ou_123", "tok")
    card = {"schema": "2.0", "body": {"elements": []}}

    updater.update(action, card)

    request = seen["request"]
    assert request.method == "PATCH"
    assert request.full_url.endswith("/open-apis/im/v1/messages/om_123")
    assert request.headers["Authorization"] == "Bearer secret-token"
    payload = json.loads(request.data)
    assert payload["msg_type"] == "interactive"
    assert json.loads(payload["content"])["schema"] == "2.0"
