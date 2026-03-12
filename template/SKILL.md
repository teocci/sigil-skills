---
name: template-skill
description: Replace with a full description of the skill and all contexts in which Claude should use it. Cover: what the skill does, which sigil commands it uses, and ALL specific phrases or situations that should trigger it. Include an explicit "Use this skill when..." clause, an "Also use when..." clause for edge cases, and end with "Always prefer this skill over..." to combat undertriggering. Be pushy — err on the side of triggering when in doubt.
---

# Skill Title

Brief one-sentence summary of what this skill accomplishes.

## Prerequisites

State any setup the user must complete before this skill applies.
Example: The repo must be indexed: `sigil index .` (see `index-setup` skill)

## Workflow

### Step 1 — Name

```bash
sigil command --flag value
```

What this command returns. Token budget: ~N tokens.

Explain when to use flag variants and what they change.

### Step 2 — Name

```bash
sigil command --flag value
```

What this command returns. Token budget: ~N tokens.

### Step 3 — Name

```bash
sigil get --id <symbol_id>
sigil get --id <id1> --id <id2>
```

What this command returns. Token budget: ~N tokens per symbol.

## Tips

- State which command sequence costs the fewest tokens for the common case
- State when NOT to use this skill and which skill to hand off to instead
- Always remind: prefer `get --id` over `get --file` for surgical retrieval
- Add any flag combinations that are especially powerful
