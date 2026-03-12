# Agent Skills Spec — sigil-skills

Authoring guide for contributors adding or modifying skills in this plugin.

---

## What Is a Sigil Skill?

A sigil skill is a `SKILL.md` file that teaches Claude Code a repeatable,
token-efficient workflow using the sigil CLI. Each skill maps to a set of sigil
commands and covers exactly one use-case scenario.

---

## Directory Layout

```
skills/
  <skill-name>/
    SKILL.md        ← the only file required
```

The skill directory name must match the `name` frontmatter field exactly
(lowercase, hyphens).

---

## Frontmatter Rules

Only two fields are required by Claude Code:

| Field | Rules |
|---|---|
| `name` | Lowercase, hyphens for spaces, matches directory name exactly |
| `description` | See Description Strategy section below |

Optional fields you MAY add (not read by Claude Code, useful as human documentation):

| Field | Example | Purpose |
|---|---|---|
| `sigil_version` | `">=1.0.0"` | Minimum sigil version required |
| `cli_commands` | `[overview, tree, search]` | Sigil commands used (for contributors) |

Never add fields that belong in `plugin.json`: no `author`, `version`, `license`.

---

## Description Strategy

The `description` field is the **only mechanism** Claude uses to decide whether to
invoke a skill. It is read as natural language — write it accordingly.

### Structure of an Effective Description

1. **Lead with the domain noun** — start with what the skill does
   - "Systematically exploring and mapping an unfamiliar codebase..."
   - "First-time setup and ongoing maintenance of a sigil index..."

2. **Explicit trigger clause** — cover 6-8 specific user phrasings
   - "Use this skill when a user asks 'what does this codebase do', 'how is this structured', 'walk me through this repo'..."

3. **Edge case clause** — catch adjacent triggers
   - "Also use when the user wants a high-level summary before reading any source files..."

4. **Commands coverage** — name which sigil commands are covered
   - "This skill covers: overview, tree, search, outline, and get commands."

5. **Preference directive** — combat Claude's undertriggering tendency
   - "Always prefer this skill over reading raw files when sigil is available."

### Anti-Patterns

- **Too short** — "Explore a codebase with sigil" misses most trigger cases
- **Too generic** — "Use sigil commands" triggers on everything or nothing
- **Missing phrasings** — users say "understand the repo", not "explore-codebase"
- **No preference directive** — Claude defaults to file reads without an explicit override

### Undertriggering Note

Claude has a tendency to not use skills when they would be useful. To combat this,
make descriptions pushy. Include "Always prefer this skill when..." and "Also use
when..." clauses. Err on the side of triggering.

---

## Workflow Section Rules

- Each step must have a bash code block with the **exact** sigil command
- Show the most common flag variants as additional code blocks, not inline text
- Every step must state what the command returns and an approximate **token budget**
- Steps must be ordered **broad → narrow**: overview/tree first, `get --id` last
- Avoid steps that say "optionally run X" — make the step conditional with context

---

## Token Budget Reference

Approximate token costs for a mid-size repo (~50,000 LOC). Larger repos cost more.

| Command | Typical Tokens |
|---|---|
| `sigil overview` | 150–300 |
| `sigil tree` | 200–600 |
| `sigil tree --counts` | 300–800 |
| `sigil search <query>` | 100–400 |
| `sigil outline <file>` | 100–500 |
| `sigil get --id <id>` | 50–300 |
| `sigil get --id <id> --context 3` | 100–400 |
| `sigil deps <id>` | 100–300 |
| `sigil diff --since HEAD~1` | 200–800 |
| `sigil status` | 50–150 |
| `sigil savings` | 50–100 |

---

## Tips Section Rules

Every skill **must** end with a Tips section. Include:

- Which command sequence costs the fewest tokens for the common case
- When NOT to use this skill (which skill to hand off to instead)
- The surgical retrieval reminder: prefer `get --id` over `get --file`
- Any flag combinations that are especially powerful for this workflow

---

## Versioning

After any skill change, bump `version` in `.claude-plugin/plugin.json`.
Claude Code uses the version field for cache invalidation — users won't receive
updates without a version bump.

```json
{
  "version": "1.0.1"
}
```

---

## Checklist for New Skills

Before opening a PR with a new skill, verify:

- [ ] Directory name matches `name` frontmatter exactly
- [ ] Description is a single dense paragraph (not bullets)
- [ ] Description has a trigger clause, edge-case clause, commands list, and preference directive
- [ ] Every workflow step has a bash code block with exact command
- [ ] Every step states what the command returns and its token budget
- [ ] Steps are ordered broad → narrow
- [ ] Tips section is present with handoff guidance
- [ ] `plugin.json` version is bumped
