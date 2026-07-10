# AGENTS.md

Build a standalone, installable Hermes Agent plugin for Feishu/Lark Schema 2.0 interactive check-in cards.

## Requirements

- Do not modify Hermes core.
- Plugin must install via `hermes plugins install owner/repo --enable`.
- Use Hermes' official `pre_gateway_dispatch` hook. Recognized card actions must return `{"action": "skip"}` so no LLM turn runs.
- Handle only namespaced payloads: `type=hermes_checkin`, `version=1`, action in `done|skip|snooze_10`.
- Parse the official Feishu SDK object shape from `MessageEvent.raw_message`: `event.action.value`, `event.context.open_message_id`, `event.context.open_chat_id`, `event.operator.open_id`, and token.
- Update the original card through the Feishu OpenAPI using Schema 2.0. Show final status, operator, and Asia/Shanghai time; remove action buttons after done/skip. Snooze may remain a recorded state but must be explicit if no scheduler integration exists.
- Optionally append a sanitized comment to a Hermes Kanban task when `kanban_task_id` is present. Never shell-interpolate untrusted values; validate task IDs and use argv subprocess calls.
- Persist idempotency keys under `$HERMES_HOME/state/` atomically; never log tokens or credentials.
- Run network/Kanban side effects on a background worker so the synchronous hook remains fast.
- Provide a reusable Schema 2.0 card builder that reminder scripts can import.
- Provide tests that do not call real Feishu or mutate real Hermes state.
- Use strict TDD: write each failing test first, run it to observe the expected failure, implement minimally, then rerun.
- Include README with install, enable, config, card payload contract, integration example, test command, update/remove instructions, and limitations.
- Include MIT license, `plugin.yaml`, `pyproject.toml`, and no secrets or personal IDs/defaults.

## Validation

- `python -m pytest -q`
- `python -m compileall .`
- isolated Hermes loader/install probe using a temporary HERMES_HOME if practical.
