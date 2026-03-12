#!/usr/bin/env python3
"""
Parse a Claude agent task output file (JSONL) and backfill a benchmark trace JSON
with actual output_chars and output_full values.

Usage:
    # Backfill an existing trace file in-place:
    python benchmark/extract_trace.py <output.jsonl> <trace.json>

    # Print extracted steps without modifying a trace:
    python benchmark/extract_trace.py <output.jsonl>
"""
import json
import sys
from pathlib import Path


def _input_to_command(tool_name: str, inp: dict) -> str:
    """Convert a tool input dict to a human-readable command string."""
    if tool_name == "Bash":
        return inp.get("command", "")
    if tool_name == "Grep":
        parts = [inp.get("pattern", "")]
        if "path" in inp:
            parts.append(inp["path"])
        elif "glob" in inp:
            parts.append(inp["glob"])
        return "  ".join(parts)
    if tool_name == "Read":
        cmd = inp.get("file_path", "")
        if "offset" in inp or "limit" in inp:
            cmd += f"  (lines {inp.get('offset', 1)}–{inp.get('offset', 1) + inp.get('limit', 0)})"
        return cmd
    if tool_name == "Glob":
        cmd = inp.get("pattern", "")
        if "path" in inp:
            cmd += f"  in {inp['path']}"
        return cmd
    if tool_name == "Write":
        return f"write {inp.get('file_path', '')}"
    if tool_name == "Edit":
        return f"edit {inp.get('file_path', '')}"
    return json.dumps(inp)


def _extract_result_text(content) -> str:
    """Normalise a tool_result content field to a plain string."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                parts.append(block.get("text", ""))
            else:
                parts.append(str(block))
        return "\n".join(parts)
    return str(content)


def extract_steps(jsonl_path: str) -> list[dict]:
    """
    Parse a JSONL agent output file and return an ordered list of step dicts:
      {step, tool, command, output_chars, output_full}
    """
    call_order: list[str] = []          # insertion-ordered tool_use ids
    calls: dict[str, dict] = {}         # id -> {name, input}
    results: dict[str, str] = {}        # id -> output text

    with open(jsonl_path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue

            msg = event.get("message", {})
            content = msg.get("content", [])
            if not isinstance(content, list):
                continue

            for block in content:
                if not isinstance(block, dict):
                    continue
                btype = block.get("type")

                if btype == "tool_use":
                    tid = block["id"]
                    calls[tid] = {"name": block["name"], "input": block.get("input", {})}
                    call_order.append(tid)

                elif btype == "tool_result":
                    tid = block.get("tool_use_id", "")
                    results[tid] = _extract_result_text(block.get("content", ""))

    steps = []
    for i, tid in enumerate(call_order, start=1):
        call = calls[tid]
        output = results.get(tid, "")
        steps.append(
            {
                "step": i,
                "tool": call["name"],
                "command": _input_to_command(call["name"], call["input"]),
                "output_chars": len(output),
                "output_full": output,
            }
        )
    return steps


def merge_into_trace(steps: list[dict], trace_path: str) -> None:
    """
    Merge extracted steps into an existing trace JSON file, overwriting
    output_chars and output_full (and command when it was a placeholder),
    then write the file back in-place.
    """
    with open(trace_path, "r", encoding="utf-8") as fh:
        trace = json.load(fh)

    existing = trace.get("steps", [])
    merged = []

    for i, extracted in enumerate(steps):
        if i < len(existing):
            step = existing[i].copy()
            step["output_chars"] = extracted["output_chars"]
            step["output_full"] = extracted["output_full"]
            # Replace placeholder command with actual one
            current_cmd = step.get("command", "")
            if not current_cmd or current_cmd in ("(see agent output)", "write T2_native_trace.json",
                                                    "write T2_hybrid_trace.json", "write T2_sigil_trace.json"):
                step["command"] = extracted["command"]
        else:
            step = extracted
        merged.append(step)

    trace["steps"] = merged
    trace["tool_call_count"] = len(merged)

    with open(trace_path, "w", encoding="utf-8") as fh:
        json.dump(trace, fh, indent=2, ensure_ascii=False)

    print(f"Updated {trace_path}  ({len(merged)} steps)")


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    jsonl_path = sys.argv[1]
    steps = extract_steps(jsonl_path)

    if len(sys.argv) >= 3:
        merge_into_trace(steps, sys.argv[2])
    else:
        for s in steps:
            cmd = s["command"][:80].replace("\n", "\\n")
            print(f"  step {s['step']:>2}  {s['tool']:<6}  {s['output_chars']:>6} chars  {cmd}")


if __name__ == "__main__":
    main()
