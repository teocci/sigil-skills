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

2. **Parse arguments.** Extract filtering options from `$ARGUMENTS`:
   - `--agents <list>` — comma-separated agent types to run. Valid values: `sigil`, `native`, `hybrid`. Default: `sigil,native,hybrid`.
   - `--tasks <list>` — comma-separated task IDs. Valid values: `T1`–`T5`. Default: `T1,T2,T3,T4,T5`.
   - Examples:
     - `/bench` → all 3 agents × all 5 tasks = 15 subagents
     - `/bench --agents hybrid` → hybrid only × all 5 tasks = 5 subagents
     - `/bench --agents sigil,native --tasks T1,T5` → 2 agents × 2 tasks = 4 subagents
     - `/bench --tasks T3` → all 3 agents × T3 = 3 subagents

3. **Create a unique run directory.** Generate an 8-character alphanumeric ID
   and create the run directory:
   ```bash
   RUN_ID="$(date +%Y%m%d)-$(head -c 6 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 8)"
   mkdir -p "benchmark/results/${RUN_ID}"
   ```
   Store `RUN_DIR=benchmark/results/${RUN_ID}` for use in all subsequent steps.
   Then create (or update) a `latest` symlink:
   ```bash
   ln -sfn "${RUN_ID}" benchmark/results/latest
   ```

4. For each selected task and each selected agent type, spawn ONE subagent.
   Batch ALL agents in a single message with multiple Agent tool calls to
   maximize parallelism. Use the prompt templates below, substituting
   `{task_prompt}` from tasks.py and `{n}` from the task ID.

   After spawning, immediately write `{RUN_DIR}/agents.json` with the agent IDs
   and their expected trace files:
   ```json
   {
     "T{n}_sigil":  {"agent_id": "<id>", "trace": "T{n}_sigil_trace.json"},
     "T{n}_native": {"agent_id": "<id>", "trace": "T{n}_native_trace.json"},
     "T{n}_hybrid": {"agent_id": "<id>", "trace": "T{n}_hybrid_trace.json"}
   }
   ```

### Sigil agent prompt template (for task T{n})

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

### Native agent prompt template (for task T{n})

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

### Hybrid agent prompt template (for task T{n})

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

5. Wait for all agents to complete. Each task notification includes an `output-file` path —
   this is the JSONL transcript of that agent's execution.

   After each agent completes (or after all are done), backfill its trace file with actual
   output data by running for every (output_file, trace_file) pair:
   ```bash
   PYTHON="$([ -f .venv/Scripts/python ] && echo .venv/Scripts/python || echo .venv/bin/python)"
   $PYTHON benchmark/extract_trace.py "<output_file>" "{RUN_DIR}/T{n}_{approach}_trace.json"
   ```
   If the agent successfully wrote its own trace, `extract_trace.py` still runs to ensure
   `output_chars` and `output_full` are populated correctly.

   If the agent did NOT write a trace (Write tool was denied), the orchestrator must first
   write a skeleton trace from the notification summary before calling `extract_trace.py`.

6. Run:
   ```bash
   PYTHON="$([ -f .venv/Scripts/python ] && echo .venv/Scripts/python || echo .venv/bin/python)"
   $PYTHON benchmark/charts.py {RUN_DIR}
   ```

7. Print: "✓ Benchmark complete — run {RUN_ID}. Open {RUN_DIR}/report.html to view results."
