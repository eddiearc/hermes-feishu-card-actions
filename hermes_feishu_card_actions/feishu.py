"""Minimal Feishu OpenAPI client for updating the clicked card."""
from __future__ import annotations

import json
import os
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .events import CardAction


def _post_json(url: str, payload: dict[str, Any], *, headers: dict[str, str] | None = None) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8", **(headers or {})},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def _read_hermes_env() -> dict[str, str]:
    path = Path(os.getenv("HERMES_HOME", "~/.hermes")).expanduser() / ".env"
    values: dict[str, str] = {}
    try:
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    except OSError:
        pass
    return values


def tenant_token_from_env() -> str:
    file_env = _read_hermes_env()
    app_id = os.getenv("FEISHU_APP_ID") or os.getenv("LARK_APP_ID") or file_env.get("FEISHU_APP_ID") or file_env.get("LARK_APP_ID")
    app_secret = os.getenv("FEISHU_APP_SECRET") or os.getenv("LARK_APP_SECRET") or file_env.get("FEISHU_APP_SECRET") or file_env.get("LARK_APP_SECRET")
    if not app_id or not app_secret:
        raise RuntimeError("missing Feishu app credentials")
    result = _post_json(
        "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
        {"app_id": app_id, "app_secret": app_secret},
    )
    if result.get("code") != 0 or not result.get("tenant_access_token"):
        raise RuntimeError(f"Feishu token request failed: code={result.get('code')} msg={result.get('msg')}")
    return str(result["tenant_access_token"])


class FeishuCardUpdater:
    def __init__(
        self,
        *,
        token_provider: Callable[[], str] = tenant_token_from_env,
        opener: Callable[..., Any] = urllib.request.urlopen,
    ) -> None:
        self.token_provider = token_provider
        self.opener = opener

    def update(self, action: CardAction, card: dict[str, object]) -> None:
        payload = {
            "msg_type": "interactive",
            "content": json.dumps(card, ensure_ascii=False),
        }
        request = urllib.request.Request(
            f"https://open.feishu.cn/open-apis/im/v1/messages/{action.message_id}",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "Authorization": "Bearer " + self.token_provider(),
            },
            method="PATCH",
        )
        with self.opener(request, timeout=20) as response:
            result = json.loads(response.read().decode("utf-8"))
        if result.get("code") != 0:
            raise RuntimeError(f"Feishu card update failed: code={result.get('code')} msg={result.get('msg')}")
