# Plan: Sigil Skills — Claude Code Plugin

## Context

Sigil has a complete CLI (15 commands) and MCP server. The next step is packaging
optimized CLI workflows as **Claude Code skills** — a dedicated `teocci/sigil-skills`
repository structured as a Claude Code plugin, following `anthropics/skills`.
Focus: CLI only for now (MCP revisited later).

---

## Repository: `teocci/sigil-skills` (new GitHub repo)

---

## File Structure

**Critical rule from Claude Code docs:** Only `plugin.json` goes inside `.claude-plugin/`.
All other directories (`skills/`, `commands/`, etc.) live at the **repo root**, not inside
`.claude-plugin/`.

```
sigil-skills/
  .claude-plugin/
    plugin.json               ← plugin manifest (name, version, description)
  skills/
    explore-codebase/
      SKILL.md
    index-setup/
      SKILL.md
    pre-refactor/
      SKILL.md
    debug-callgraph/
      SKILL.md
    code-review/
      SKILL.md
    onboarding/
      SKILL.md
  template/
    SKILL.md                  ← blank skill template for contributors
  spec/
    AGENT_SKILLS_SPEC.md      ← authoring guide
  README.md
  LICENSE
  .gitignore
```

---

## Plugin Manifest (`.claude-plugin/plugin.json`)

```json
{
  "name": "sigil-skills",
  "version": "1.0.0",
  "description": "Optimized CLI workflows for the sigil codebase intelligence tool",
  "author": {
    "name": "Teocci",
    "email": ""
  },
  "homepage": "https://github.com/teocci/sigil-skills",
  "repository": "https://github.com/teocci/sigil-skills",
  "license": "MIT",
  "keywords": ["sigil", "codebase", "intelligence", "cli", "workflows"],
  "skills": ["./skills/"]
}
```

---

## Skill File Format (`skills/<name>/SKILL.md`)

```yaml
---
name: explore-codebase
description: >
  Systematically explore an unfamiliar codebase using the sigil CLI.
  Use when starting on a new repo, onboarding, or needing a structured
  overview before making changes.
sigil_version: ">=1.0.0"
cli_commands: [overview, tree, search, outline, get]
---

# Explore an Unfamiliar Codebase

## When to Use
- Starting work on a new repository
- Onboarding to an existing project
- Needing context before making changes

## Prerequisites
Repo must be indexed: `sigil index .` (one-time setup — see `index-setup` skill)

## Workflow

### Step 1 — High-level picture
```bash
sigil overview
```
Returns language breakdown, package count, symbol totals, enrichment status.
Token budget: ~200 tokens.

### Step 2 — File tree with symbol density
```bash
sigil tree --counts
```
Identifies which packages are largest/most complex.
Token budget: ~400 tokens.

### Step 3 — Locate entry points
```bash
sigil search main --kind function
```
Finds main() functions and public entry points.

### Step 4 — Inspect a specific file
```bash
sigil outline internal/service/indexer.go
```
Lists all symbols in the file without reading full source.

### Step 5 — Retrieve targeted source
```bash
sigil get --id <symbol_id> --context 3
```
Fetches only the symbol you need with 3 lines of context.

## Tips
- Always start with `overview` + `tree` before `search` — costs <600 tokens total
- Use `outline` instead of reading full files — 10x more token-efficient
- Prefer `get --id` over `get --file` for surgical retrieval
```

---

## 6 Core Skills (CLI-only)

| Skill | CLI commands | Goal |
|---|---|---|
| `explore-codebase` | `overview`, `tree`, `search`, `outline`, `get` | Understand a new repo from scratch |
| `index-setup` | `index`, `sync`, `status`, `savings` | First-time indexing + enrichment |
| `pre-refactor` | `outline`, `deps`, `search`, `get` | Gather context before changing code |
| `debug-callgraph` | `deps`, `get`, `search` | Trace calls to understand a bug |
| `code-review` | `diff`, `outline`, `deps`, `get` | Assist a PR review |
| `onboarding` | `overview`, `tree`, `outline`, `search`, `get` | New-developer orientation |

---

## Publishing Flow

### Phase 1 — Local development
```bash
# Test the plugin locally while authoring
claude --plugin-dir ./sigil-skills
```

### Phase 2 — Publish to GitHub
```bash
git init && git add . && git commit -m "Initial release v1.0.0"
git remote add origin https://github.com/teocci/sigil-skills
git push -u origin main
git tag v1.0.0 && git push origin v1.0.0
```

### Phase 3 — Users install via Claude Code
Two install paths available once the repo is public:

**Path A — Direct GitHub install (immediate, no review needed):**
```bash
claude plugin install github:teocci/sigil-skills
```

**Path B — Official Anthropic marketplace (discoverability + `/plugin install sigil-skills`):**
Submit at: `https://claude.ai/settings/plugins/submit`
After approval: `claude plugin add sigil-skills`

### Phase 4 — Versioning
Bump `version` in `.claude-plugin/plugin.json` with every release.
Claude Code uses this for cache invalidation — users won't get updates without a version bump.

---

## Link in Main Repo

Add to `go-sigil/README.md`:
```markdown
## Skills (Claude Code Plugin)
Install optimized sigil workflows for AI agents:
```bash
claude plugin install github:teocci/sigil-skills
```
```

---

## Files to Create

| File | Notes |
|---|---|
| `.claude-plugin/plugin.json` | Plugin manifest |
| `skills/explore-codebase/SKILL.md` | Core exploration workflow |
| `skills/index-setup/SKILL.md` | First-time setup |
| `skills/pre-refactor/SKILL.md` | Pre-refactor context |
| `skills/debug-callgraph/SKILL.md` | Call graph debugging |
| `skills/code-review/SKILL.md` | PR review assistance |
| `skills/onboarding/SKILL.md` | New developer orientation |
| `template/SKILL.md` | Blank template for contributors |
| `spec/AGENT_SKILLS_SPEC.md` | Authoring guide + conventions |
| `README.md` | Skill index, install instructions, quick-pick table |
| `LICENSE` | MIT |
| `.gitignore` | Standard |

---

## Verification

1. `claude --plugin-dir ./sigil-skills` loads the plugin without errors
2. Each skill appears in Claude Code's skill picker
3. Each skill's `cli_commands` list matches actual `sigil --help` subcommands
4. Each workflow can be followed start-to-finish on a freshly indexed repo
5. Confirm token counts in Tips sections are accurate (run them, measure)
