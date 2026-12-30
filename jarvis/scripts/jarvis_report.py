#!/usr/bin/env python3
"""Jarvis HTML Summary Generator & Telegram Delivery.

Builds a self-contained, responsive dark-theme HTML report from a run manifest JSON
(optionally enriched directly from a homeserver Kanban board) and delivers it as a
document attachment on Telegram via `hermes send`.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

PATH_PREFIX = os.path.expanduser("~/.local/bin") + ":/opt/homebrew/bin:" + os.environ.get("PATH", "")


def _esc(val: Any) -> str:
    return html.escape("" if val is None else str(val), quote=True)


def fetch_homeserver_board_tasks(slug: str, host: str = "homeserver") -> list[dict[str, Any]]:
    """Fetch live task list JSON from a homeserver Kanban board."""
    cmd = ["ssh", "-o", "BatchMode=yes", host, f"~/.local/bin/hermes kanban --board {slug} list --json"]
    proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=45)
    if proc.returncode != 0 or not proc.stdout.strip():
        return []
    return json.loads(proc.stdout)


def merge_manifest_with_board(manifest: dict[str, Any], board_tasks: list[dict[str, Any]]) -> dict[str, Any]:
    """Overlay live homeserver Kanban task statuses onto manifest tasks when available."""
    if not board_tasks:
        return manifest
    existing = {t.get("id"): t for t in manifest.get("tasks", []) if t.get("id")}
    merged: list[dict[str, Any]] = []
    seen: set[str] = set()
    for bt in board_tasks:
        tid = bt.get("id", "")
        seen.add(tid)
        base = dict(existing.get(tid, {}))
        base.setdefault("id", tid)
        base.setdefault("title", bt.get("title", tid))
        if bt.get("assignee") and not base.get("assignee"):
            base["assignee"] = bt["assignee"]
        base["status"] = bt.get("status", base.get("status", "unknown"))
        if bt.get("result") and not base.get("verification"):
            base["verification"] = bt["result"]
        merged.append(base)
    for t in manifest.get("tasks", []):
        if t.get("id") not in seen:
            merged.append(t)
    out = dict(manifest)
    out["tasks"] = merged
    return out


def _status_badge(status: str) -> str:
    s = (status or "unknown").lower()
    cls = "badge-muted"
    if s in ("done", "pass", "passed", "active", "ok"):
        cls = "badge-ok"
    elif s in ("running", "in_progress", "ready"):
        cls = "badge-info"
    elif s in ("blocked", "degraded", "warn", "triage"):
        cls = "badge-warn"
    elif s in ("fail", "failed", "crashed"):
        cls = "badge-fail"
    return f'<span class="badge {cls}">{_esc(status.upper())}</span>'


def render_html(manifest: dict[str, Any]) -> str:
    """Render a self-contained single-file HTML summary report."""
    title = manifest.get("campaign_name", "Jarvis Orchestration Summary")
    repo = manifest.get("repo", "-")
    branch = manifest.get("branch", "main")
    base_sha = manifest.get("base_sha", "-")
    head_sha = manifest.get("head_sha", "-")
    board = manifest.get("homeserver_board", {})
    board_slug = board.get("slug", "-")
    board_name = board.get("name", board_slug)
    exec_mode = manifest.get("execution_mode", "standard")
    started = manifest.get("started_at", "-")
    finished = manifest.get("finished_at", datetime.now().isoformat(timespec="seconds"))

    tasks = manifest.get("tasks", [])
    done_cnt = sum(1 for t in tasks if str(t.get("status", "")).lower() in ("done", "ok", "pass", "passed"))
    total_cnt = len(tasks)
    pct = round((done_cnt / total_cnt) * 100) if total_cnt else 100

    gates = manifest.get("verification_gates", [])
    gates_pass = sum(1 for g in gates if str(g.get("result", "")).lower() in ("pass", "passed", "ok"))
    lanes = manifest.get("lanes", [])
    visuals = manifest.get("visual_checks", [])
    notes = manifest.get("notes", "")

    lane_cards = []
    for l in lanes:
        lane_cards.append(
            f"""<div class="card lane-card">
  <div class="lane-top">
    <strong>{_esc(l.get('id', 'lane'))}</strong>
    {_status_badge(l.get('status', 'ACTIVE'))}
  </div>
  <div class="muted">{_esc(l.get('type', '-'))}</div>
  <div class="meta-row"><span>Model</span><code>{_esc(l.get('model', '-'))}</code></div>
  <div class="meta-row"><span>Tasks Done</span><strong>{_esc(l.get('tasks_completed', 0))}</strong></div>
</div>"""
        )

    task_rows = []
    for t in tasks:
        files_html = ", ".join(f"<code>{_esc(f)}</code>" for f in t.get("files", [])) or "<span class='muted'>—</span>"
        sha = t.get("commit_sha") or "—"
        assignee = t.get("assignee") or t.get("profile") or "jarvis"
        st = str(t.get("status", "unknown")).lower()
        task_rows.append(
            f"""<tr data-status="{_esc(st)}">
  <td><code>{_esc(t.get('id', '—'))}</code></td>
  <td><strong>{_esc(t.get('title', 'Untitled'))}</strong><div class="files-sub">{files_html}</div></td>
  <td><code>{_esc(assignee)}</code></td>
  <td><code>{_esc(t.get('lane', '—'))}</code></td>
  <td>{_status_badge(t.get('status', 'unknown'))}</td>
  <td><code>{_esc(sha)}</code></td>
  <td>{_esc(t.get('verification', '—'))}</td>
</tr>"""
        )

    gate_rows = []
    for g in gates:
        gate_rows.append(
            f"""<tr>
  <td><strong>{_esc(g.get('gate', '-'))}</strong></td>
  <td><code>{_esc(g.get('command', '-'))}</code></td>
  <td>{_status_badge(g.get('result', '-'))}</td>
  <td>{_esc(g.get('details', ''))}</td>
</tr>"""
        )

    visual_rows = []
    for v in visuals:
        visual_rows.append(
            f"""<tr>
  <td><strong>{_esc(v.get('screen', '-'))}</strong></td>
  <td>{_esc(v.get('backend', '-'))}</td>
  <td>{_status_badge(v.get('verdict', '-'))}</td>
  <td>{_esc(v.get('notes', ''))}</td>
</tr>"""
        )

    lanes_section = (
        f'<section><h2>Execution Lanes</h2><div class="lanes-grid">{"".join(lane_cards)}</div></section>'
        if lane_cards else ""
    )
    gates_section = (
        f"""<section><h2>Build, Deploy & Test Verification</h2>
<div class="table-wrap"><table><thead><tr><th>Gate</th><th>Command</th><th>Result</th><th>Details</th></tr></thead>
<tbody>{"".join(gate_rows)}</tbody></table></div></section>"""
        if gate_rows else ""
    )
    visual_section = (
        f"""<section><h2>Visual & Pixel-Level Inspection</h2>
<div class="table-wrap"><table><thead><tr><th>Screen / Target</th><th>Backend</th><th>Verdict</th><th>Evidence & Pixel Metrics</th></tr></thead>
<tbody>{"".join(visual_rows)}</tbody></table></div></section>"""
        if visual_rows else ""
    )
    notes_section = (
        f'<section><h2>Orchestrator Notes</h2><div class="card notes-box">{_esc(notes)}</div></section>'
        if notes else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_esc(title)} — Jarvis Report</title>
<style>
  :root {{
    --bg: #080d14;
    --surface: #0f1723;
    --surface-2: #152030;
    --border: #223247;
    --text: #e6edf5;
    --muted: #8ca0b8;
    --accent: #10b981;
    --accent-2: #38bdf8;
    --warn: #f59e0b;
    --fail: #ef4444;
    --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 28px 18px 64px;
    background: radial-gradient(circle at top right, #0e2438 0%, var(--bg) 52%);
    color: var(--text); font-family: var(--sans); line-height: 1.5;
  }}
  .wrap {{ max-width: 1120px; margin: 0 auto; }}
  header.hero {{
    background: linear-gradient(135deg, rgba(16,185,129,0.12), rgba(56,189,248,0.08));
    border: 1px solid var(--border); border-radius: 16px; padding: 24px 26px; margin-bottom: 22px;
  }}
  .eyebrow {{
    font-size: 12px; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase;
    color: var(--accent); margin-bottom: 6px;
  }}
  h1 {{ margin: 0 0 8px; font-size: 26px; letter-spacing: -0.02em; }}
  .sub {{ color: var(--muted); font-size: 14px; display: flex; flex-wrap: wrap; gap: 14px; }}
  code {{
    font-family: var(--mono); font-size: 12px; background: rgba(255,255,255,0.06);
    padding: 2px 6px; border-radius: 5px; color: #c7e5ff;
  }}
  .kpi-grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
    gap: 14px; margin-bottom: 24px;
  }}
  .kpi {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px;
  }}
  .kpi-label {{ font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }}
  .kpi-val {{ font-size: 26px; font-weight: 700; margin-top: 4px; font-variant-numeric: tabular-nums; }}
  .progress-bar {{ height: 7px; background: var(--surface-2); border-radius: 999px; overflow: hidden; margin-top: 10px; }}
  .progress-fill {{ height: 100%; background: linear-gradient(90deg, var(--accent), var(--accent-2)); width: {pct}%; }}
  section {{ margin-bottom: 26px; }}
  h2 {{ font-size: 17px; margin: 0 0 12px; color: #f0f6fc; letter-spacing: -0.01em; }}
  .lanes-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }}
  .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 16px; }}
  .lane-top {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }}
  .meta-row {{ display: flex; justify-content: space-between; font-size: 13px; margin-top: 8px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.05); }}
  .toolbar {{ display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 12px; align-items: center; }}
  .toolbar input {{
    background: var(--surface); border: 1px solid var(--border); color: var(--text);
    padding: 8px 12px; border-radius: 8px; min-width: 220px; font-size: 13px;
  }}
  .filter-btn {{
    background: var(--surface); border: 1px solid var(--border); color: var(--muted);
    padding: 7px 12px; border-radius: 8px; font-size: 12px; cursor: pointer; font-weight: 600;
  }}
  .filter-btn.active {{ border-color: var(--accent); color: var(--text); background: rgba(16,185,129,0.14); }}
  .table-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 12px; background: var(--surface); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{ text-align: left; padding: 11px 14px; font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); background: var(--surface-2); border-bottom: 1px solid var(--border); }}
  td {{ padding: 12px 14px; border-bottom: 1px solid rgba(255,255,255,0.05); vertical-align: top; }}
  tr:last-child td {{ border-bottom: none; }}
  .files-sub {{ margin-top: 5px; font-size: 12px; line-height: 1.6; }}
  .muted {{ color: var(--muted); font-size: 13px; }}
  .badge {{
    display: inline-block; padding: 2px 8px; border-radius: 999px;
    font-size: 11px; font-weight: 700; letter-spacing: 0.04em;
  }}
  .badge-ok {{ background: rgba(16,185,129,0.18); color: #34d399; border: 1px solid rgba(16,185,129,0.35); }}
  .badge-info {{ background: rgba(56,189,248,0.18); color: #7dd3fc; border: 1px solid rgba(56,189,248,0.35); }}
  .badge-warn {{ background: rgba(245,158,11,0.18); color: #fbbf24; border: 1px solid rgba(245,158,11,0.35); }}
  .badge-fail {{ background: rgba(239,68,68,0.18); color: #f87171; border: 1px solid rgba(239,68,68,0.35); }}
  .badge-muted {{ background: rgba(140,160,184,0.16); color: var(--muted); border: 1px solid rgba(140,160,184,0.3); }}
  .notes-box {{ white-space: pre-wrap; font-size: 14px; }}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div class="eyebrow">Jarvis Agentic Orchestrator &middot; Campaign Report</div>
    <h1>{_esc(title)}</h1>
    <div class="sub">
      <span>Repo: <code>{_esc(repo)}</code></span>
      <span>Branch: <code>{_esc(branch)}</code></span>
      <span>SHA: <code>{_esc(base_sha)}</code> &rarr; <code>{_esc(head_sha)}</code></span>
      <span>Homeserver Board: <code>{_esc(board_slug)}</code> ({_esc(board_name)})</span>
      <span>Mode: <code>{_esc(exec_mode)}</code></span>
    </div>
  </header>

  <div class="kpi-grid">
    <div class="kpi">
      <div class="kpi-label">Tasks Completed</div>
      <div class="kpi-val">{done_cnt} / {total_cnt} ({pct}%)</div>
      <div class="progress-bar"><div class="progress-fill"></div></div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Verification Gates</div>
      <div class="kpi-val">{gates_pass} / {len(gates)}</div>
      <div class="muted">Independent post-exec checks</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Active / Total Lanes</div>
      <div class="kpi-val">{sum(1 for l in lanes if str(l.get('status','')).lower()=='active')} / {len(lanes) or 1}</div>
      <div class="muted">Started {_esc(started)}</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Visual QA Checks</div>
      <div class="kpi-val">{len(visuals)}</div>
      <div class="muted">Finished {_esc(finished)}</div>
    </div>
  </div>

  {lanes_section}

  <section>
    <h2>Kanban Tasks &amp; Deliverables</h2>
    <div class="toolbar">
      <input id="taskSearch" type="search" placeholder="Filter tasks by ID, title, file, or SHA...">
      <button class="filter-btn active" data-filter="all">All ({total_cnt})</button>
      <button class="filter-btn" data-filter="done">Done ({done_cnt})</button>
      <button class="filter-btn" data-filter="other">Pending / Blocked ({total_cnt - done_cnt})</button>
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr><th>Card ID</th><th>Task &amp; Files</th><th>Profile</th><th>Lane</th><th>Status</th><th>Commit</th><th>Verification Evidence</th></tr>
        </thead>
        <tbody id="taskBody">{"".join(task_rows)}</tbody>
      </table>
    </div>
  </section>

  {gates_section}
  {visual_section}
  {notes_section}
</div>
<script>
(() => {{
  const search = document.getElementById('taskSearch');
  const btns = document.querySelectorAll('.filter-btn');
  const rows = Array.from(document.querySelectorAll('#taskBody tr'));
  let mode = 'all';
  function apply() {{
    const q = (search.value || '').toLowerCase();
    rows.forEach(r => {{
      const st = r.getAttribute('data-status') || '';
      const isDone = ['done','ok','pass','passed'].includes(st);
      const matchMode = mode === 'all' || (mode === 'done' ? isDone : !isDone);
      const matchText = !q || r.innerText.toLowerCase().includes(q);
      r.style.display = (matchMode && matchText) ? '' : 'none';
    }});
  }}
  search.addEventListener('input', apply);
  btns.forEach(b => b.addEventListener('click', () => {{
    btns.forEach(x => x.classList.remove('active'));
    b.classList.add('active');
    mode = b.getAttribute('data-filter');
    apply();
  }}));
}})();
</script>
</body>
</html>
"""


def _root_hermes_env() -> dict[str, str]:
    """Run `hermes send` against the root ~/.hermes home (holds TELEGRAM_BOT_TOKEN & directory)."""
    env = dict(os.environ)
    env["PATH"] = PATH_PREFIX
    env["HERMES_HOME"] = os.path.expanduser("~/.hermes")
    return env


def _discover_telegram_target() -> str:
    env_target = os.environ.get("JARVIS_TELEGRAM_TARGET")
    if env_target:
        return env_target

    chan_dir = Path(os.path.expanduser("~/.hermes/channel_directory.json"))
    if chan_dir.is_file():
        try:
            data = json.loads(chan_dir.read_text())
            tg_entries = data.get("platforms", {}).get("telegram", [])
            if tg_entries and tg_entries[0].get("id"):
                return f"telegram:{tg_entries[0]['id']}"
        except Exception:
            pass

    res = subprocess.run(
        ["hermes", "send", "--list", "telegram", "--json"],
        env=_root_hermes_env(),
        capture_output=True,
        text=True,
        timeout=20,
    )
    if res.returncode == 0 and res.stdout.strip():
        try:
            tg_entries = json.loads(res.stdout).get("platforms", {}).get("telegram", [])
            if tg_entries and tg_entries[0].get("id"):
                return f"telegram:{tg_entries[0]['id']}"
        except Exception:
            pass
    return "telegram"


def deliver_telegram(html_path: str, caption: str, target: str | None = None) -> dict[str, Any]:
    """Send self-contained HTML report as a Telegram file attachment via `hermes send`."""
    abs_path = os.path.abspath(html_path)
    if not os.path.isfile(abs_path):
        raise FileNotFoundError(f"HTML report not found: {abs_path}")
    dest = target or _discover_telegram_target()
    env = _root_hermes_env()

    r_media = subprocess.run(
        ["hermes", "send", "--to", dest, f"MEDIA:{abs_path}"],
        env=env,
        capture_output=True,
        text=True,
        timeout=45,
    )
    r_text = None
    if caption.strip():
        r_text = subprocess.run(
            ["hermes", "send", "--to", dest, caption.strip()],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
    return {
        "target": dest,
        "media_rc": r_media.returncode,
        "media_stdout": r_media.stdout.strip(),
        "media_stderr": r_media.stderr.strip(),
        "caption_rc": r_text.returncode if r_text else None,
    }


def main() -> int:
    p = argparse.ArgumentParser(description="Generate Jarvis HTML report and send to Telegram")
    p.add_argument("--manifest", required=True, help="Path to run manifest JSON")
    p.add_argument("--out", required=True, help="Output path for self-contained HTML file")
    p.add_argument("--homeserver-board", help="Optional homeserver Kanban board slug to sync live task statuses")
    p.add_argument("--ssh-host", default="homeserver")
    p.add_argument("--send-telegram", action="store_true")
    p.add_argument("--telegram-target", help="Explicit target e.g. telegram:<chat_id>")
    args = p.parse_args()

    manifest = json.loads(Path(args.manifest).read_text())
    if args.homeserver_board:
        board_tasks = fetch_homeserver_board_tasks(args.homeserver_board, host=args.ssh_host)
        manifest = merge_manifest_with_board(manifest, board_tasks)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_html(manifest), encoding="utf-8")

    result: dict[str, Any] = {"html_path": str(out_path.resolve()), "bytes": out_path.stat().st_size}
    if args.send_telegram:
        tasks = manifest.get("tasks", [])
        done_cnt = sum(1 for t in tasks if str(t.get("status", "")).lower() in ("done", "ok", "pass", "passed"))
        caption = (
            f"Jarvis finished: {manifest.get('campaign_name', 'Campaign')}\n"
            f"Tasks: {done_cnt}/{len(tasks)} done | Board: {manifest.get('homeserver_board', {}).get('slug', '-')} | "
            f"SHA: {manifest.get('head_sha', '-')}"
        )
        result["telegram"] = deliver_telegram(str(out_path), caption, target=args.telegram_target)

    print(json.dumps(result, indent=2))
    if args.send_telegram and result["telegram"]["media_rc"] != 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
