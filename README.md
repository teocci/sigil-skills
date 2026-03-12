# sigil-skills

Claude Code skills for [sigil](https://github.com/teocci/go-sigil) — token-efficient
codebase intelligence. Each skill teaches Claude an optimized workflow using the sigil
CLI, delivering the same understanding as reading raw files at a fraction of the
token cost (typical reduction: 70–97% per query).

## Install

```bash
/plugin install github:teocci/sigil-skills
```

## Requirements

- [sigil](https://github.com/teocci/go-sigil) installed and available in `PATH`
- Repo indexed at least once: `sigil index .` (the `index-setup` skill walks you
  through this)
- Supported languages: Go, TypeScript, JavaScript, Python

## Skills

| Skill | sigil Commands | Use When |
|---|---|---|
| `explore-codebase` | overview, tree, search, outline, get | Starting on a new or unfamiliar repo |
| `index-setup` | index, sync, status, env, cache, savings | First-time setup or index troubleshooting |
| `pre-refactor` | search, outline, deps, get | Before changing, renaming, or deleting code |
| `debug-callgraph` | search, deps, get | Tracing how execution reaches a suspicious symbol |
| `code-review` | diff, outline, deps, get | Reviewing a PR or commit at the symbol level |
| `onboarding` | overview, tree, search, outline, get | Orienting a new developer to a codebase |

## Quick Pick

| I want to... | Skill |
|---|---|
| Understand a repo I've never seen | `explore-codebase` |
| Set up sigil for the first time | `index-setup` |
| Know what would break before a change | `pre-refactor` |
| Trace how a bug gets called | `debug-callgraph` |
| Review a PR efficiently | `code-review` |
| Onboard a new developer | `onboarding` |

## Token Cost Comparison

| Task | Without sigil | With sigil |
|---|---|---|
| Understand a 400-line file | ~4,000 tokens | ~300 tokens (outline) |
| Find a function by name | ~2,000+ tokens (grep + read) | ~200 tokens (search) |
| Check who calls a function | ~10,000+ tokens (read all files) | ~300 tokens (deps) |
| Review a PR | ~8,000 tokens (full diff) | ~800 tokens (symbol diff) |

## How Skills Are Triggered

Claude automatically invokes skills based on their descriptions. You do not need to
name a skill explicitly. Just describe what you want:

- "Walk me through this codebase" → `explore-codebase`
- "What would break if I rename this function?" → `pre-refactor`
- "How does execution reach this error?" → `debug-callgraph`
- "Help me review this PR" → `code-review`

## Benchmark Claude Code
The `/bench` slash command instructs Claude Code to spawn the agents at runtime using the Agent tool. The agent prompt templates in `BENCH.md` are the instructions — Claude Code reads them and creates the 10 subagents dynamically when you run `/bench`.

There are no separate agent definition files needed. The architecture is:

  1. User runs `/bench` → Claude Code loads `BENCH.md`
  2. Claude Code reads `benchmark/tasks.py` → gets the 5 task prompts
  3. Claude Code spawns 10 Agent tool calls → using the prompt templates from `BENCH.md`, filling in each task's {task_id} and {task_prompt}
  4. Each subagent writes its trace JSON → `benchmark/results/T{n}_{approach}_trace.json`
  5. Claude Code runs `python benchmark/charts.py` → generates the report

## Contributing

See [spec/AGENT_SKILLS_SPEC.md](spec/AGENT_SKILLS_SPEC.md) for authoring guidelines
and the token budget reference table.

Use [template/SKILL.md](template/SKILL.md) as a starting point for new skills.

After any change, bump `version` in [.claude-plugin/plugin.json](.claude-plugin/plugin.json).

## License

MIT — see [LICENSE](LICENSE).
