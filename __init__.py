"""Hermes directory-plugin entry point."""
from __future__ import annotations

try:
    from .hermes_feishu_card_actions.runtime import create_hook
except ImportError:  # source-tree tests
    from hermes_feishu_card_actions.runtime import create_hook


def register(ctx) -> None:
    ctx.register_hook("pre_gateway_dispatch", create_hook())
