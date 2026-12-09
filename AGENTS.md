# Engine ownership

Use the Quant Dev skill for strategy, accounting, execution, and performance work. Its installed entrypoint is ~/.codex/skills/quant-dev/SKILL.md.

This repository owns the quantlab_engine public Python package. Keep HTTP handling, credentials, persistent run storage, and UI code in their owning repositories. Preserve chronological signal availability and existing results when a task does not change strategy semantics.

Run `python -m pytest` in the engine environment. Public contract changes need a backend integration test and a Web Dev handoff with parameter units, validation, defaults, and result fields. The sibling repositories are quantlab-backend and quantlab-frontend during local development.
