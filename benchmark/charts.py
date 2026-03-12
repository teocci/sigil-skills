#!/usr/bin/env python3
"""Generate benchmark charts and HTML report from trace JSON files."""

import base64
import json
import os
import re
import sys
from datetime import datetime
from io import BytesIO
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import tiktoken

enc = tiktoken.get_encoding("cl100k_base")

# ── Style ─────────────────────────────────────────────────────────────────────
plt.rcParams.update({
    "font.family": "sans-serif",
    "grid.alpha": 0.3,
    "figure.dpi": 150,
})

# Approach → (line/bar color, steps color, line style)
APPROACH_STYLES = {
    "sigil":  {"color": "#2563eb", "steps_color": "#0891b2", "linestyle": "-",  "label": "sigil"},
    "native": {"color": "#f97316", "steps_color": "#16a34a", "linestyle": "--", "label": "native"},
    "hybrid": {"color": "#8b5cf6", "steps_color": "#a855f7", "linestyle": ":",  "label": "hybrid"},
}

ALL_APPROACHES = ["sigil", "native", "hybrid"]
TASK_IDS = [f"T{i}" for i in range(1, 6)]


# ── Token helpers ─────────────────────────────────────────────────────────────

def cumulative_tokens(trace):
    """Accumulate tiktoken counts across steps — simulates context window growth."""
    running = 0
    points = [0]
    for step in trace["steps"]:
        running += len(enc.encode(step["output_full"]))
        points.append(running)
    return points


def score_precision(trace_a, trace_b):
    """Fraction of trace_a's found symbols that trace_b also retrieved."""
    text_a = " ".join(s["output_full"] for s in trace_a["steps"])
    text_b = " ".join(s["output_full"] for s in trace_b["steps"])
    ground_truth = set(re.findall(r'\b[A-Z][A-Za-z0-9]{3,}\b', text_a))
    if not ground_truth:
        return 1.0
    found = sum(1 for sym in ground_truth if sym in text_b)
    return round(found / len(ground_truth), 3)


# ── Load traces ───────────────────────────────────────────────────────────────

def load_traces(results_dir):
    """Load all available traces, auto-detecting approaches.

    Returns:
        task_data: dict {task_id: {approach: trace_dict, ...}}
        approaches: sorted list of approach names found
    """
    results_dir = Path(results_dir)
    task_data = {}
    found_approaches = set()

    for i in range(1, 6):
        tid = f"T{i}"
        for approach in ALL_APPROACHES:
            path = results_dir / f"{tid}_{approach}_trace.json"
            if path.exists():
                with open(path, encoding="utf-8") as f:
                    trace = json.load(f)
                task_data.setdefault(tid, {})[approach] = trace
                found_approaches.add(approach)

    # Sort approaches in canonical order
    approaches = [a for a in ALL_APPROACHES if a in found_approaches]
    return task_data, approaches


# ── Chart 1: Cumulative context tokens (grid) ────────────────────────────────

def chart_cumulative(task_data, approaches, out_dir):
    n_tasks = len(task_data)
    cols = 3
    rows = (n_tasks + cols) // cols  # extra cell for legend
    fig, axes = plt.subplots(rows, cols, figsize=(14, 4 * rows))
    axes = axes.flatten()

    for idx, (tid, traces) in enumerate(sorted(task_data.items())):
        ax = axes[idx]
        title_parts = []
        for approach in approaches:
            if approach not in traces:
                continue
            pts = cumulative_tokens(traces[approach])
            style = APPROACH_STYLES[approach]
            ax.plot(range(len(pts)), pts, color=style["color"],
                    linewidth=2, linestyle=style["linestyle"], label=style["label"])
            title_parts.append(f"{approach}={pts[-1]:,}")
        ax.set_title(f"{tid}: {' vs '.join(title_parts)}", fontsize=9)
        ax.set_xlabel("Step")
        ax.set_ylabel("Cumulative tokens")
        ax.grid(True)

    # Legend in a trailing cell
    legend_idx = n_tasks
    for i in range(legend_idx, len(axes)):
        axes[i].axis("off")
    if legend_idx < len(axes):
        handles = [
            Line2D(
                [0],
                [0],
                color=APPROACH_STYLES[a]["color"],
                linewidth=2,
                linestyle=APPROACH_STYLES[a]["linestyle"],
                label=APPROACH_STYLES[a]["label"]
            )
            for a in approaches
        ]
        axes[legend_idx].legend(handles=handles, loc="center", fontsize=14)

    fig.suptitle("Cumulative Context Window Tokens per Task", fontsize=14, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "cumulative.png")
    plt.close(fig)


# ── Chart 2: Final token comparison (horizontal bars) ────────────────────────

def chart_final_tokens(task_data, approaches, out_dir):
    task_ids = sorted(task_data.keys())
    n_approaches = len(approaches)
    fig, ax = plt.subplots(figsize=(10, max(5, len(task_ids) * 1.2)))

    y = np.arange(len(task_ids))
    height = 0.8 / n_approaches

    finals = {}  # approach → list of final token counts
    for approach in approaches:
        finals[approach] = [
            cumulative_tokens(task_data[tid][approach])[-1]
            if approach in task_data[tid] else 0
            for tid in task_ids
        ]

    for i, approach in enumerate(approaches):
        offset = (i - (n_approaches - 1) / 2) * height
        style = APPROACH_STYLES[approach]
        ax.barh(y + offset, finals[approach], height,
                color=style["color"], label=style["label"])

    # Add reduction % annotations (each approach vs native, if native exists)
    if "native" in approaches:
        for i_task, tid in enumerate(task_ids):
            native_val = finals.get("native", [0] * len(task_ids))[i_task]
            if native_val == 0:
                continue
            max_val = max(finals[a][i_task] for a in approaches)
            for approach in approaches:
                if approach == "native":
                    continue
                val = finals[approach][i_task]
                pct = (1 - val / native_val) * 100
                approach_idx = approaches.index(approach)
                offset = (approach_idx - (n_approaches - 1) / 2) * height
                pct_str = f"\u2212{pct:.0f}%" if pct >= 0 else f"+{abs(pct):.0f}%"
                ax.text(max_val + 200, y[i_task] + offset,
                        pct_str, va="center", fontweight="bold", fontsize=9)

    ax.set_yticks(y)
    ax.set_yticklabels(task_ids)
    ax.set_xlabel("Final cumulative tokens")
    ax.set_title("Final Token Count by Approach", fontweight="bold")
    ax.legend()
    ax.grid(True, axis="x")
    fig.tight_layout()
    fig.savefig(out_dir / "final_tokens.png")
    plt.close(fig)


# ── Chart 3: Tool call counts (vertical bars) ────────────────────────────────

def chart_steps(task_data, approaches, out_dir):
    task_ids = sorted(task_data.keys())
    n_approaches = len(approaches)
    fig, ax = plt.subplots(figsize=(max(9, len(task_ids) * 2), 5))

    x = np.arange(len(task_ids))
    width = 0.8 / n_approaches

    for i, approach in enumerate(approaches):
        offset = (i - (n_approaches - 1) / 2) * width
        style = APPROACH_STYLES[approach]
        calls = [
            task_data[tid][approach]["tool_call_count"]
            if approach in task_data[tid] else 0
            for tid in task_ids
        ]
        bars = ax.bar(x + offset, calls, width,
                      color=style["steps_color"], label=style["label"])
        for bar in bars:
            h = bar.get_height()
            if h > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, h + 0.2,
                        str(int(h)), ha="center", va="bottom", fontsize=10)

    ax.set_xticks(x)
    ax.set_xticklabels(task_ids)
    ax.set_ylabel("Tool calls")
    ax.set_title("Tool Call Count by Approach", fontweight="bold")
    ax.legend()
    ax.grid(True, axis="y")
    fig.tight_layout()
    fig.savefig(out_dir / "steps.png")
    plt.close(fig)


# ── Chart 4: Precision vs reduction scatter ──────────────────────────────────

def chart_scatter(task_data, approaches, out_dir):
    """Scatter: token reduction % vs precision for each non-native approach."""
    if "native" not in approaches:
        return  # Need native as baseline

    fig, ax = plt.subplots(figsize=(8, 6))

    for approach in approaches:
        if approach == "native":
            continue
        style = APPROACH_STYLES[approach]
        for tid in sorted(task_data.keys()):
            traces = task_data[tid]
            if approach not in traces or "native" not in traces:
                continue
            s_final = cumulative_tokens(traces[approach])[-1]
            n_final = cumulative_tokens(traces["native"])[-1]
            reduction = (1 - s_final / n_final) * 100 if n_final > 0 else 0
            precision = score_precision(traces[approach], traces["native"])
            complexity = traces[approach].get("complexity", 3) or 3
            ax.scatter(reduction, precision, s=complexity * 400,
                       color=style["color"], alpha=0.7, edgecolors="white")
            ax.annotate(f"{tid} ({approach})", (reduction, precision),
                        textcoords="offset points", xytext=(10, 5),
                        fontsize=9, fontweight="bold", color=style["color"])

    ax.axvline(50, color="gray", linestyle="--", alpha=0.5)
    ax.axhline(0.8, color="gray", linestyle="--", alpha=0.5)
    ax.annotate("\u2190 sweet spot", xy=(75, 0.95), fontsize=11, color="gray")
    ax.set_xlabel("Token reduction vs native (%)")
    ax.set_ylabel("Precision (0\u20131)")
    ax.set_title("Precision vs Token Reduction", fontweight="bold")
    all_reductions = [
        (1 - cumulative_tokens(task_data[tid][a])[-1] / cumulative_tokens(task_data[tid]["native"])[-1]) * 100
        for a in approaches if a != "native"
        for tid in task_data if a in task_data[tid] and "native" in task_data[tid]
    ]
    x_min = min(-5, min(all_reductions) - 10) if all_reductions else -5
    ax.set_xlim(x_min, 105)
    ax.set_ylim(0, 1.05)
    ax.grid(True)
    fig.tight_layout()
    fig.savefig(out_dir / "scatter.png")
    plt.close(fig)


# ── HTML report ───────────────────────────────────────────────────────────────

def img_to_data_uri(path):
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return f"data:image/png;base64,{b64}"


def generate_report(task_data, approaches, out_dir):
    task_ids = sorted(task_data.keys())
    has_native = "native" in approaches

    # Compute per-task metrics
    rows = []
    totals = {a: {"tokens": 0, "calls": 0} for a in approaches}

    for tid in task_ids:
        traces = task_data[tid]
        row = {"task": tid}
        for approach in approaches:
            if approach in traces:
                t = traces[approach]
                final = cumulative_tokens(t)[-1]
                calls = t["tool_call_count"]
                row[f"{approach}_calls"] = calls
                row[f"{approach}_tokens"] = final
                row[f"{approach}_trace"] = t
                totals[approach]["tokens"] += final
                totals[approach]["calls"] += calls
            else:
                row[f"{approach}_calls"] = "-"
                row[f"{approach}_tokens"] = "-"
                row[f"{approach}_trace"] = None

        # Reduction & precision vs native
        if has_native and "native" in traces:
            n_final = row["native_tokens"]
            for approach in approaches:
                if approach == "native":
                    continue
                if isinstance(row.get(f"{approach}_tokens"), int) and n_final > 0:
                    row[f"{approach}_reduction"] = (1 - row[f"{approach}_tokens"] / n_final) * 100
                    row[f"{approach}_precision"] = score_precision(traces[approach], traces["native"])
                else:
                    row[f"{approach}_reduction"] = "-"
                    row[f"{approach}_precision"] = "-"
        rows.append(row)

    # Build summary table header
    th_cells = "<th>Task</th>"
    for approach in approaches:
        th_cells += f"<th>{approach.capitalize()} Calls</th><th>{approach.capitalize()} Tokens</th>"
        if approach != "native" and has_native:
            th_cells += f"<th>{approach.capitalize()} Reduction</th><th>{approach.capitalize()} Precision</th>"

    # Build summary table rows
    summary_rows = ""
    for r in rows:
        summary_rows += "\n        <tr>"
        summary_rows += f"<td>{r['task']}</td>"
        for approach in approaches:
            calls_val = r.get(f"{approach}_calls", "-")
            tokens_val = r.get(f"{approach}_tokens", "-")
            calls_str = str(calls_val) if calls_val != "-" else "-"
            tokens_str = f"{tokens_val:,}" if isinstance(tokens_val, int) else "-"
            summary_rows += f"<td>{calls_str}</td><td>{tokens_str}</td>"
            if approach != "native" and has_native:
                red = r.get(f"{approach}_reduction", "-")
                prec = r.get(f"{approach}_precision", "-")
                red_str = (f"\u2212{red:.0f}%" if red >= 0 else f"+{abs(red):.0f}%") if isinstance(red, (int, float)) else "-"
                prec_str = f"{prec:.1%}" if isinstance(prec, (int, float)) else "-"
                summary_rows += f"<td>{red_str}</td><td>{prec_str}</td>"
        summary_rows += "</tr>"

    # Build per-task details
    details_sections = ""
    for r in rows:
        detail_parts = ""
        for approach in approaches:
            trace = r.get(f"{approach}_trace")
            if trace is None:
                continue
            steps_html = ""
            for s in trace["steps"]:
                reason = f" — <em>{s['reason']}</em>" if "reason" in s else ""
                steps_html += f"<li><b>{s['tool']}</b>: <code>{s['command']}</code> — {s['output_chars']} chars{reason}</li>\n"
            calls = r.get(f"{approach}_calls", "?")
            detail_parts += f"""
        <h4>{approach.capitalize()} steps ({calls} calls)</h4>
        <ol>{steps_html}</ol>"""

        # Summary line
        summary_parts = []
        for approach in approaches:
            if approach == "native" or not has_native:
                continue
            red = r.get(f"{approach}_reduction", "-")
            prec = r.get(f"{approach}_precision", "-")
            if isinstance(red, (int, float)):
                summary_parts.append(f"{approach}: \u2212{red:.0f}% tokens, {prec:.1%} precision")

        summary_line = " | ".join(summary_parts) if summary_parts else r["task"]

        details_sections += f"""
    <details>
        <summary><b>{r['task']}</b> — {summary_line}</summary>
        <h4>Task prompt</h4>
        <p>{(r.get(f'{approaches[0]}_trace') or {}).get('summary', 'N/A')[:200]}...</p>
        {detail_parts}
    </details>"""

    # Conclusion
    conclusion_parts = []
    if has_native and totals["native"]["tokens"] > 0:
        for approach in approaches:
            if approach == "native":
                continue
            if totals[approach]["tokens"] > 0:
                avg_red = (1 - totals[approach]["tokens"] / totals["native"]["tokens"]) * 100
                avg_prec_vals = [
                    r[f"{approach}_precision"] for r in rows
                    if isinstance(r.get(f"{approach}_precision"), (int, float))
                ]
                avg_prec = np.mean(avg_prec_vals) if avg_prec_vals else 0
                call_diff = totals["native"]["calls"] - totals[approach]["calls"]
                if avg_red >= 0:
                    change_str = f"reduced context by <b>\u2212{avg_red:.0f}%</b>"
                else:
                    change_str = f"increased context by <b>+{abs(avg_red):.0f}%</b>"
                call_str = f"{abs(call_diff)} {'fewer' if call_diff >= 0 else 'more'}"
                conclusion_parts.append(
                    f"<b>{approach.capitalize()}</b> {change_str} "
                    f"with <b>{avg_prec:.0%}</b> precision, "
                    f"using <b>{call_str}</b> tool calls than native."
                )

    conclusion_html = "<br>".join(conclusion_parts) if conclusion_parts else "Benchmark complete."

    # Tool call summary
    call_summary = " / ".join(f"{a} {totals[a]['calls']}" for a in approaches if totals[a]["calls"] > 0)

    # Chart data URIs
    charts = {}
    for name in ["cumulative", "final_tokens", "steps", "scatter"]:
        p = out_dir / f"{name}.png"
        if p.exists():
            charts[name] = img_to_data_uri(p)

    # Methodology text
    approach_list = ", ".join(approaches)
    methodology = f"""<p><b>Approaches tested:</b> {approach_list}</p>
<p><b>Thesis:</b> When given identical developer tasks, an agent using sigil accumulates
dramatically fewer context-window tokens and uses fewer tool calls than an agent using native tools
(Grep, Read, Glob, Bash), without losing precision. The hybrid approach tests whether an AI
that freely chooses between both toolsets can find an even better balance.</p>
<p><b>Why cumulative context tokens matter:</b> LLM agents accumulate tool output in their context window.
Every extra token of irrelevant file content displaces useful reasoning capacity. Sigil returns only
structured symbol metadata, keeping the context window lean.</p>
<p><b>Precision metric:</b> We extract capitalized identifiers (\u22654 chars) from each approach's output as ground
truth symbols. Precision = fraction of those symbols also found in native's output.</p>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Sigil Context Window Efficiency Benchmark</title>
<style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
           max-width: 1100px; margin: 2rem auto; padding: 0 1rem; color: #1e293b; }}
    h1 {{ color: #1e40af; border-bottom: 3px solid #2563eb; padding-bottom: 0.5rem; }}
    h2 {{ color: #334155; margin-top: 2rem; }}
    table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; }}
    th, td {{ border: 1px solid #cbd5e1; padding: 0.5rem 0.75rem; text-align: center; }}
    th {{ background: #f1f5f9; font-weight: 600; }}
    tr:nth-child(even) {{ background: #f8fafc; }}
    .chart-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; margin: 1.5rem 0; }}
    .chart-grid img {{ width: 100%; border: 1px solid #e2e8f0; border-radius: 8px; }}
    details {{ margin: 0.75rem 0; padding: 0.75rem; border: 1px solid #e2e8f0; border-radius: 6px; }}
    summary {{ cursor: pointer; font-size: 1.05rem; }}
    code {{ background: #f1f5f9; padding: 0.15rem 0.4rem; border-radius: 4px; font-size: 0.9rem; }}
    .meta {{ background: #f8fafc; padding: 1rem; border-radius: 8px; margin: 1rem 0; }}
    .conclusion {{ background: #eff6ff; border-left: 4px solid #2563eb; padding: 1rem 1.25rem;
                   border-radius: 0 8px 8px 0; margin: 2rem 0; font-size: 1.05rem; }}
</style>
</head>
<body>
<h1>Sigil Context Window Efficiency Benchmark</h1>

<div class="meta">
    <b>Corpus:</b> go-sigil &nbsp;|&nbsp;
    <b>Run date:</b> {datetime.now().strftime("%Y-%m-%d %H:%M")} &nbsp;|&nbsp;
    <b>Tiktoken model:</b> cl100k_base &nbsp;|&nbsp;
    <b>Tasks:</b> {len(task_ids)} &nbsp;|&nbsp;
    <b>Approaches:</b> {approach_list} &nbsp;|&nbsp;
    <b>Tool calls:</b> {call_summary}
</div>

<h2>Methodology</h2>
{methodology}

<h2>Summary</h2>
<table>
    <thead>
        <tr>{th_cells}</tr>
    </thead>
    <tbody>{summary_rows}
    </tbody>
</table>

<h2>Charts</h2>
<div class="chart-grid">
    <img src="{charts.get('cumulative', '')}" alt="Cumulative tokens">
    <img src="{charts.get('final_tokens', '')}" alt="Final token comparison">
    <img src="{charts.get('steps', '')}" alt="Tool call counts">
    <img src="{charts.get('scatter', '')}" alt="Precision vs reduction">
</div>

<h2>Per-Task Details</h2>
{details_sections}

<div class="conclusion">
    {conclusion_html}
</div>

</body>
</html>"""

    with open(out_dir / "report.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Report written to {out_dir / 'report.html'}")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print("Usage: python benchmark/charts.py <results_dir>")
        sys.exit(1)

    results_dir = Path(sys.argv[1])
    if not results_dir.exists():
        print(f"Error: {results_dir} does not exist")
        sys.exit(1)

    task_data, approaches = load_traces(results_dir)
    if not task_data:
        print("No trace files found. Run /bench first.")
        sys.exit(1)

    print(f"Loaded {len(task_data)} tasks with approaches: {', '.join(approaches)}")

    chart_cumulative(task_data, approaches, results_dir)
    print("  cumulative.png")
    chart_final_tokens(task_data, approaches, results_dir)
    print("  final_tokens.png")
    chart_steps(task_data, approaches, results_dir)
    print("  steps.png")
    chart_scatter(task_data, approaches, results_dir)
    print("  scatter.png")

    generate_report(task_data, approaches, results_dir)
    print("Done.")


if __name__ == "__main__":
    main()
