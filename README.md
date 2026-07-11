# Hermes Feishu Card Actions

Installable Hermes Agent plugin for Feishu/Lark Schema 2.0 check-in cards.
It uses Hermes' official Feishu adapter and `pre_gateway_dispatch` hook; it does not patch Hermes core or register a second Feishu callback.

## Features

- Reusable Schema 2.0 card builder with `@所有人` support.
- Namespaced callback contract: `type=hermes_checkin`, `version=1`.
- Handles `done`, `skip`, and `snooze_10` without an LLM turn.
- Updates the original Feishu card with operator and Beijing time.
- Optional Hermes Kanban comment via a validated `t_<8 hex>` task ID.
- Persistent callback-token deduplication under `$HERMES_HOME/state/`.

## Install

```bash
hermes plugins install eddiearc/hermes-feishu-card-actions --enable
hermes gateway restart
```

The plugin reuses `FEISHU_APP_ID` and `FEISHU_APP_SECRET` already configured for Hermes' official Feishu adapter.

Update/remove:

```bash
hermes plugins update feishu-card-actions
hermes plugins remove feishu-card-actions
```

## Build a card

```python
from hermes_feishu_card_actions import build_checkin_card

card = build_checkin_card(
    title="课间俯卧撑提醒",
    prompt="**下午第 1/3 组俯卧撑**\n做完请选择结果。",
    mention_all=True,
    reminder_key="2026-07-10 14:30",
    kanban_task_id="t_deadbeef",
)
```

Send it as a Feishu `interactive` message. Schema 2.0 buttons use `behaviors: [{"type": "callback", "value": ...}]`.

## Callback behavior

The official Hermes Feishu adapter receives `card.action.trigger` and creates a `MessageEvent`. This plugin parses `MessageEvent.raw_message`, queues side effects on a worker, and returns `{"action": "skip"}` so no agent/LLM response is generated.

`done` and `skip` replace the original card and remove its buttons. `snooze_10` records a follow-up in `$HERMES_HOME/state/pushup_break_reminder_state.json`; the five-minute reminder watchdog sends it once its ten-minute due time is reached (normally within 0–5 minutes after the exact due time).

## Tests

```bash
python -m pytest -q
python -m compileall .
git diff --check
```

Tests use fake Feishu transports and temporary state files; they do not use live credentials or mutate a real Hermes profile.

## Security

- Only the `hermes_checkin` v1 namespace is handled.
- Callback fields and Kanban IDs are validated.
- Subprocesses use argv, not shell interpolation.
- Tokens and app secrets are never logged or stored by the plugin.

## License

MIT
