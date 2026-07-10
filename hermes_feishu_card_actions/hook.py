"""Hermes ``pre_gateway_dispatch`` hook."""

from __future__ import annotations

from typing import Any, Protocol

from .events import CardAction, parse_card_action


class ActionSubmitter(Protocol):
    def submit(self, action: CardAction) -> bool | None: ...


def make_pre_gateway_dispatch(background_processor: ActionSubmitter):
    """Create a fast hook that delegates all side effects to a worker."""

    def pre_gateway_dispatch(*, event: Any, **_: Any) -> dict[str, str] | None:
        action = parse_card_action(event)
        if action is None:
            return None
        background_processor.submit(action)
        return {"action": "skip"}

    return pre_gateway_dispatch
