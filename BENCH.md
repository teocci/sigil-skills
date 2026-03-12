# Plan: Sigil Benchmark — Claude Code Subagent Comparison

## Context

This benchmark quantifies sigil's effectiveness for AI agent developers by running
real Claude Code subagents on identical developer tasks — one using only sigil, one using
only native tools (Grep, Read, Glob, Bash), and one hybrid that freely chooses the best
tool for each step. The benchmark measures how many tokens each approach accumulates in
context and how precisely it finds what it needs.

---

## Thesis

> When given identical developer tasks, a Claude Code agent using sigil accumulates
> dramatically fewer context-window tokens and uses fewer tool calls than an agent
> using native tools (Grep, Read, Glob, Bash), without losing precision. A hybrid
> agent that freely selects between both toolsets reveals what an optimal strategy
> looks like.

---

## Architecture

```
/bench [--agents sigil,native,hybrid] [--tasks T1,T2,T3,T4,T5]
  → reads benchmark/tasks.py
  → generates unique run dir: benchmark/results/YYYYMMDD-<8char>/
  → symlinks benchmark/results/latest → new run dir
  → spawns up to 15 subagents in parallel (selected tasks × selected approaches)
       T{n}_sigil_agent  → {RUN_DIR}/T{n}_sigil_trace.json
       T{n}_native_agent → {RUN_DIR}/T{n}_native_trace.json
       T{n}_hybrid_agent → {RUN_DIR}/T{n}_hybrid_trace.json
  → after all complete: python benchmark/charts.py {RUN_DIR}
  → "✓ Benchmark complete — run {RUN_ID}. Open {RUN_DIR}/report.html"
```

**No external API. No Go binary. Claude Code + Python only.**

### Arguments

| Argument | Default | Description |
|----------|---------|-------------|
| `--agents` | `sigil,native,hybrid` | Comma-separated approach types to run |
| `--tasks` | `T1,T2,T3,T4,T5` | Comma-separated task IDs to include |

Examples:
- `/bench` — all 3 agents × 5 tasks = 15 subagents
- `/bench --agents hybrid` — hybrid only × 5 tasks = 5 subagents
- `/bench --agents sigil,native --tasks T1,T5` — 2 agents × 2 tasks = 4 subagents
- `/bench --tasks T3` — 3 agents × 1 task = 3 subagents

### Run isolation

Each invocation creates a unique directory under `benchmark/results/`:
```
benchmark/results/20260312-xK9mR3qp/
  T1_sigil_trace.json
  T1_native_trace.json
  T1_hybrid_trace.json
  ...
  cumulative.png
  final_tokens.png
  steps.png
  scatter.png
  report.html
```
A symlink `benchmark/results/latest` always points to the most recent run.

---

## Files

| File | Description |
|------|-------------|
| `benchmark/tasks.py` | T1–T5 task definitions |
| `.claude/commands/bench.md` | `/bench` slash command (orchestrator) |
| `benchmark/charts.py` | tiktoken counting, 4 charts, HTML report |
| `Makefile` | `bench-charts`, `bench-clean` targets |
| `.gitignore` | `benchmark/results/` excluded |

---

## Five Tasks (T1–T5)

Selected to cover 5 distinct navigation patterns. Each one clearly favors structured
symbol retrieval (sigil) over raw text search (native).

### benchmark/tasks.py

```python
TASKS = [
    {
        "id": "T1",
        "name": "Architectural overview",
        "complexity": 2,
        "prompt": (
            "I'm a new developer joining the project at d:/Teocci/Devs/go/go-sigil. "
            "Give me a thorough architectural overview: what language(s) are used, "
            "how many files and symbols exist, what are the main packages, "
            "and how do the top-level components interact with each other?"
        ),
    },
    {
        "id": "T2",
        "name": "Map the savings system",
        "complexity": 3,
        "prompt": (
            "In the codebase at d:/Teocci/Devs/go/go-sigil, investigate the token "
            "savings tracking system. Find all functions that record, store, and retrieve "
            "savings data. Trace the data flow from recording to persistence, and identify "
            "which components call the savings recording function."
        ),
    },
    {
        "id": "T3",
        "name": "Release diff summary",
        "complexity": 2,
        "prompt": (
            "The repository at d:/Teocci/Devs/go/go-sigil has a git tag v0.1.1. "
            "Summarize what changed between v0.1.1 and the current state: "
            "which Go functions and types were added, which were modified, "
            "and which were removed? Group changes by package."
        ),
    },
    {
        "id": "T4",
        "name": "Who calls Index()?",
        "complexity": 4,
        "prompt": (
            "In d:/Teocci/Devs/go/go-sigil, find the Index method on the Indexer type. "
            "Trace the complete call chain: who calls it directly, and who calls those "
            "callers? List each caller by name, type, and file."
        ),
    },
    {
        "id": "T5",
        "name": "Code review and next steps",
        "complexity": 4,
        "prompt": (
            "Review the codebase at d:/Teocci/Devs/go/go-sigil. "
            "Identify the 3 most impactful code quality issues or missing features. "
            "For each, explain the problem and suggest a concrete fix or implementation. "
            "Base your suggestions on what you can read in the code."
        ),
    },
]
```

---

## Three Approaches

### Sigil agent (for task T{n})

```
You are running a benchmark. Complete this developer task using ONLY sigil.

TASK: {task_prompt}

RULES:
- Use ONLY the Bash tool to run sigil commands
- Useful sigil commands:
    sigil overview --json .
    sigil tree [scope] --depth 3 --json .
    sigil search <query> [--kind function|method|type|interface] --json .
    sigil outline <file_path> --json .
    sigil deps <symbol_id> --direction callers|calls|both --depth 2 --json .
    sigil diff --since v0.1.1 --json .
    sigil get <symbol_id> --json .
- Always pass --json and . (current dir) to sigil commands
- Do NOT use Grep, Read, or Glob tools

When done, write your trace to {RUN_DIR}/T{n}_sigil_trace.json:
{
  "task_id": "T{n}",
  "approach": "sigil",
  "steps": [
    {"step": 1, "tool": "Bash", "command": "sigil ...", "output_chars": <N>, "output_full": "<full stdout>"},
    ...
  ],
  "tool_call_count": <total bash calls>,
  "summary": "<your complete answer to the task>"
}
Create the output directory if needed.
```

### Native agent (for task T{n})

```
You are running a benchmark. Complete this developer task WITHOUT using sigil.

TASK: {task_prompt}

RULES:
- Use Grep, Read, Glob, and Bash (for git commands only)
- Grep to search file contents by regex
- Read to read full file contents
- Glob to list files matching a pattern
- Bash only for: git log, git diff, git show, git ls-files, git grep
- Do NOT run sigil under any circumstances

When done, write your trace to {RUN_DIR}/T{n}_native_trace.json:
{
  "task_id": "T{n}",
  "approach": "native",
  "steps": [
    {"step": 1, "tool": "Grep|Read|Glob|Bash", "command": "<query/path/cmd>", "output_chars": <N>, "output_full": "<full output>"},
    ...
  ],
  "tool_call_count": <total tool calls>,
  "summary": "<your complete answer to the task>"
}
Create the output directory if needed.
```

### Hybrid agent (for task T{n})

```
You are running a benchmark. Complete this developer task using whichever tools
you think are most efficient — you have access to BOTH sigil and native tools.

TASK: {task_prompt}

RULES:
- You have access to ALL of these tools:
  - Bash: sigil commands (sigil overview, tree, search, outline, deps, diff, get — always with --json and .)
  - Bash: git commands (git log, git diff, git show, git ls-files, git grep)
  - Grep: search file contents by regex
  - Read: read full file contents
  - Glob: list files matching a pattern
- Choose whichever tool you think will give the best answer with the least context window usage
- For each step, briefly note WHY you chose that tool over alternatives

When done, write your trace to {RUN_DIR}/T{n}_hybrid_trace.json:
{
  "task_id": "T{n}",
  "approach": "hybrid",
  "steps": [
    {"step": 1, "tool": "Bash|Grep|Read|Glob", "command": "...", "output_chars": <N>, "output_full": "<full output>", "reason": "<why this tool>"},
    ...
  ],
  "tool_call_count": <total tool calls>,
  "summary": "<your complete answer to the task>"
}
Create the output directory if needed.
```

---

## .claude/commands/bench.md

```markdown
---
description: Run the sigil context-window benchmark (spawns subagents, generates charts)
arguments:
  - name: agents
    description: "Comma-separated agent types to run: sigil,native,hybrid (default: all three)"
    required: false
  - name: tasks
    description: "Comma-separated task IDs to run: T1,T2,T3,T4,T5 (default: all)"
    required: false
---

Run the sigil effectiveness benchmark comparing context window usage.

## Steps

1. Read `benchmark/tasks.py` to get the 5 task definitions (T1–T5).

2. Parse arguments to determine selected agents and tasks (defaults: all).

3. Generate unique run directory (YYYYMMDD-<8char>) and symlink `latest`.

4. Spawn selected agent/task combinations in parallel — batch all Agent tool
   calls in a single message.

5. Wait for all agents to complete and write their trace files.

6. Run: `python benchmark/charts.py {RUN_DIR}`

7. Print: "✓ Benchmark complete — run {RUN_ID}. Open {RUN_DIR}/report.html"
```

---

## benchmark/charts.py

### Invocation

```bash
python benchmark/charts.py <results_dir>
```

Requires: `pip install matplotlib numpy tiktoken`

### Design

- **Auto-detects approaches** from trace filenames in the results directory
  (no hardcoded assumption about which approaches are present)
- Supports 2 or 3 approaches dynamically
- Colors: sigil `#2563eb`, native `#f97316`, hybrid `#8b5cf6`

### Token counting

```python
import tiktoken, json, re, os, base64
from pathlib import Path

enc = tiktoken.get_encoding("cl100k_base")

def cumulative_tokens(trace):
    """Accumulate tiktoken counts across steps — simulates context window growth."""
    running = 0
    points = [0]
    for step in trace["steps"]:
        running += len(enc.encode(step["output_full"]))
        points.append(running)
    return points  # len = steps + 1

def score_precision(trace_a, trace_b):
    """Fraction of trace_a's found symbols that trace_b also retrieved."""
    text_a = " ".join(s["output_full"] for s in trace_a["steps"])
    text_b = " ".join(s["output_full"] for s in trace_b["steps"])
    ground_truth = set(re.findall(r'\b[A-Z][A-Za-z0-9]{3,}\b', text_a))
    if not ground_truth:
        return 1.0
    found = sum(1 for sym in ground_truth if sym in text_b)
    return round(found / len(ground_truth), 3)
```

### Four charts

**Chart 1 — `cumulative.png` (HEADLINE)**
Dynamic grid of subplots (one per task + shared legend panel).
Each subplot: X = step index, Y = cumulative context tokens.
Sigil = solid blue, native = dashed orange, hybrid = dotted purple.
Title per subplot: task name + final token counts per approach.

**Chart 2 — `final_tokens.png`**
Horizontal grouped bars. Y = task ID. X = final cumulative tokens.
N bars per task (one per detected approach).
Percentage reduction vs native label on each non-native bar.

**Chart 3 — `steps.png`**
Grouped vertical bars. X = task. Y = `tool_call_count`.
N bars per task. Value labels on top of each bar.

**Chart 4 — `scatter.png`**
X = token reduction vs native (%). Y = precision (0–1).
One bubble per task per non-native approach. Bubble size = complexity × 400.
Sigil bubbles in blue, hybrid bubbles in purple.
Reference lines: x=50, y=0.8. Annotation "← sweet spot".

All charts: `dpi=150`, `grid.alpha=0.3`, `font.family="sans-serif"`.

### HTML report (report.html)

Self-contained single file (charts embedded as base64 data URIs). Structure:

```
1. Header: "Sigil Context Window Efficiency Benchmark"
2. Meta bar: corpus, run date, tiktoken model, approaches, tool call totals
3. Methodology:
   - Thesis (updated to include hybrid)
   - Why cumulative context tokens matter for LLM agents
   - How precision is computed
4. Summary table (dynamic columns based on detected approaches):
   Task | {Approach} Calls | {Approach} Tokens | {Approach} Reduction | {Approach} Precision
5. 2×2 chart grid
6. Per-task <details> sections:
   - Task prompt
   - Steps for each approach (with "reason" field for hybrid)
7. Auto-generated conclusion:
   Per-approach summary: reduction %, precision, tool call savings vs native
```

---

## Makefile additions

Append after `clean` target:

```makefile
# ── Benchmark ─────────────────────────────────────────────────────────────────
BENCH_DIR   := benchmark
RESULTS_DIR := $(BENCH_DIR)/results

.PHONY: bench-charts bench-clean

## bench-charts: regenerate charts + HTML from latest trace JSON files
bench-charts:
	python $(BENCH_DIR)/charts.py $(RESULTS_DIR)/latest

## bench-clean: remove all benchmark results
bench-clean:
	rm -rf $(RESULTS_DIR)
```

The primary benchmark entry point is `/bench` (Claude Code slash command), not a make target,
because it requires spawning real AI subagents.

---

## .gitignore addition

```
benchmark/results/
```

---

## Verification

```bash
# Full benchmark (spawns up to 15 subagents)
/bench

# Hybrid-only on specific tasks
/bench --agents hybrid --tasks T1,T3

# Original 2-approach benchmark
/bench --agents sigil,native

# Regenerate charts from latest run (no new agent runs)
make bench-charts

# Open report
start benchmark/results/latest/report.html  # Windows

# Sanity check: trace files should exist in a dated directory
ls benchmark/results/latest/
# T1_sigil_trace.json  T1_native_trace.json  T1_hybrid_trace.json
# T2_sigil_trace.json  T2_native_trace.json  T2_hybrid_trace.json
# ... (up to 15 files)
# report.html  cumulative.png  final_tokens.png  steps.png  scatter.png
```

**Expected outcomes:**
- T1 (overview): sigil ~600 tokens, native ~3000, hybrid picks sigil-first strategy
- T2 (savings map): sigil ~800 tokens, native ~5000, hybrid mixes deps + targeted reads
- T3 (diff): sigil ~500 tokens, native ~8000 (full diff), hybrid uses sigil diff
- T4 (call graph): sigil ~700 tokens, native ~4000, hybrid uses deps then verifies with read
- T5 (code review): sigil ~1000 tokens, native ~8000, hybrid combines sigil overview + selective reads

**Headline:** "Sigil reduces accumulated context by ~80% on average while maintaining
~95% symbol precision. Hybrid agents converge on sigil-first strategies, confirming that
structured symbol retrieval is the dominant approach for code navigation tasks."

---

## Implementation Order

1. `benchmark/tasks.py` — 5 task definitions (done)
2. `.claude/commands/bench.md` — slash command orchestrator with arguments + hybrid (done)
3. `benchmark/charts.py` — multi-approach token counting + 4 charts + HTML (done)
4. `Makefile` — updated targets
5. `.gitignore` — 1 line
