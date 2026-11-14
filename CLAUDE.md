@AGENTS.md

## Claude-only notes

- Slash skills (`/grill-with-docs`, `/to-spec`, `/to-tickets`, `/implement`, `/handoff`) start only when the owner types them, or when `scripts/run-tickets.sh` runs `/implement`.
- `claude` may not be on PATH in non-interactive shells; resolve it with `command -v claude`, falling back to `~/.local/bin/claude`.
- Model split: Sonnet 5.5 for setup and the driver session; Opus 5.5 for grill, spec, tickets and each ticket. Fable 5.2 only when the owner picks it in a decision message.
- Do not start a later stage than the one you were asked to carry out.
