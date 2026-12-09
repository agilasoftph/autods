# autods-panel

Agent SDK project (`@grok/agent-sdk`). This file is
for coding agents editing the project. The served agent's prompt is
`bot/instructions.md`.

## Loop

```bash
agent-sdk validate --dir .
agent-sdk info --dir . --json
agent-sdk run --dir . --message "..."
agent-sdk eval --dir .
npm run check
```

Run the CLI under Node, never Bun.

## Layout

- `bot/instructions.md` is the chair's always-on prompt. Keep the round order there.
- `bot/subagents/{design,experience,quality}/` are the panel specialists. They return text. They do not own tools.
- `bot/extensions/cloud.ts` launches one cloud agent on `agilasoftph/autods` at `develop`. Eval sessions are refused.
- `bot/tools/record_decision.ts` stores the chair's decision in `ctx.host.kv`.
- `bot/skills/autods-domain/SKILL.md` is the module map the chair loads each round.
- `bot/tools/<name>.ts` is one tool per file. The filename is the tool name.
- `bot/lib/` is shared code. Never discovered.
- `evals/` is filesystem evals (`evals/evals.config.ts` required).
  Not `bot/evals/`. That path is ignored.
- `tsconfig.json` is plain JSON. `npm run check` typechecks only. tsx runs the bot, so nothing is compiled. The repo `check-json` hook rejects comments in this file.

## Do not

- Grow host TypeScript for formatting, classification, or reply composition.
  That stays in instructions/skills. Host code owns auth, idempotency,
  evidence seeding, and side-effect gates.
- Add npm deps on a first cut. Stick to what `@grok/agent-sdk` already ships.
- Point `serve` at a parent folder during bring-up. It mounts every sibling.

## Pointers

- Package loop: `node_modules/@grok/agent-sdk/AGENTS.md`
- Skills: `node_modules/@grok/agent-sdk/skills/` (`create-agent`, `deploy`, `evals`, `hillclimb`, `debug`)
- Docs: `npx @grok/agent-sdk docs`
- LLM docs index: `node_modules/@grok/agent-sdk/dist/docs/llms.txt`
