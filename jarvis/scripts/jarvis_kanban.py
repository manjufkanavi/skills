#!/usr/bin/env python3
"""Jarvis Kanban manager: create/sync/complete boards & tasks on homeserver over SSH.

Every remote mutation runs via clean argument lists or a single atomic Python script
over stdin (avoiding shell-quoting traps and the 60s gateway dispatcher race).
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

from jarvis_profiles import list_local_profiles, resolve_profile_for_task

DEFAULT_HOST = os.environ.get("JARVIS_KANBAN_HOST", "homeserver")
REMOTE_HERMES = os.environ.get("JARVIS_REMOTE_HERMES", "~/.local/bin/hermes")


def run_kanban_cmd(
    args: list[str],
    board: str | None = None,
    host: str = DEFAULT_HOST,
    stdin_text: str | None = None,
    timeout: int = 60,
) -> subprocess.CompletedProcess[str]:
    """Execute a `hermes kanban` command locally or on homeserver."""
    base_cmd = [REMOTE_HERMES if host != "local" else "hermes", "kanban"]
    if board:
        base_cmd.extend(["--board", board])
    base_cmd.extend(args)

    if host == "local":
        return subprocess.run(
            base_cmd,
            input=stdin_text,
            text=True,
            capture_output=True,
            timeout=timeout,
        )

    remote_str = " ".join(shlex.quote(tok) if not tok.startswith("~/") else tok for tok in base_cmd)
    return subprocess.run(
        ["ssh", "-o", "BatchMode=yes", host, remote_str],
        input=stdin_text if stdin_text is not None else "",
        text=True,
        capture_output=True,
        timeout=timeout,
    )


def run_remote_python(
    script: str,
    payload: dict[str, Any],
    host: str = DEFAULT_HOST,
    timeout: int = 120,
) -> dict[str, Any]:
    """Run a self-contained Python script on target host passing JSON via env/tempfile."""
    encoded = json.dumps(payload)
    wrapper = (
        "import json, os, sys\n"
        f"PAYLOAD = json.loads({encoded!r})\n"
        + script
    )
    if host == "local":
        proc = subprocess.run(
            [sys.executable, "-"],
            input=wrapper,
            text=True,
            capture_output=True,
            timeout=timeout,
        )
    else:
        proc = subprocess.run(
            ["ssh", "-o", "BatchMode=yes", host, "python3 -"],
            input=wrapper,
            text=True,
            capture_output=True,
            timeout=timeout,
        )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Remote kanban script failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    out = proc.stdout.strip().splitlines()
    for line in reversed(out):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            return json.loads(line)
    raise RuntimeError(f"Expected JSON output from remote script, got:\n{proc.stdout}")


BOOTSTRAP_SCRIPT = r"""
import re
import subprocess
import tempfile

hermes = os.path.expanduser(PAYLOAD["hermes_bin"])
slug = PAYLOAD["slug"]
display_name = PAYLOAD["name"]
tasks = PAYLOAD["tasks"]
replace = PAYLOAD.get("replace", False)

def run_k(args, board=None):
    cmd = [hermes, "kanban"]
    if board:
        cmd.extend(["--board", board])
    cmd.extend(args)
    return subprocess.run(cmd, capture_output=True, text=True, timeout=60)

boards_out = run_k(["boards", "list"]).stdout
existing_slugs = set()
for line in boards_out.splitlines():
    parts = line.replace("●", " ").split()
    if parts and parts[0] not in ("SLUG", "Current", "Switch"):
        existing_slugs.add(parts[0])

if slug in existing_slugs and replace:
    res = run_k(["boards", "delete", slug, "--delete"])
    if res.returncode != 0:
        raise SystemExit(f"Failed deleting board {slug}: {res.stderr}")
    existing_slugs.remove(slug)

if slug not in existing_slugs:
    res = run_k(["boards", "create", slug])
    if res.returncode != 0:
        raise SystemExit(f"Failed creating board {slug}: {res.stdout} {res.stderr}")

if display_name:
    res = run_k(["boards", "rename", slug, display_name])
    if res.returncode != 0:
        raise SystemExit(f"Failed renaming board {slug}: {res.stdout} {res.stderr}")

cards_map = {}
created = []
for idx, t in enumerate(tasks):
    key = t.get("key") or f"task_{idx+1}"
    title = t["title"]
    body = t.get("body", "")
    priority = str(t.get("priority", 2))
    args = ["create", title, "--priority", priority, "--initial-status", "blocked", "--json"]
    if t.get("assignee"):
        args.extend(["--assignee", t["assignee"]])
    if t.get("workspace"):
        args.extend(["--workspace", t["workspace"]])
    if t.get("branch"):
        args.extend(["--branch", t["branch"]])
    if t.get("max_runtime"):
        args.extend(["--max-runtime", str(t["max_runtime"])])
    if t.get("idempotency_key"):
        args.extend(["--idempotency-key", t["idempotency_key"]])
    for sk in t.get("skills", []):
        args.extend(["--skill", sk])

    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as tf:
        tf.write(body)
        body_path = tf.name
    try:
        args.extend(["--body-file", body_path])
        res = run_k(args, board=slug)
    finally:
        try:
            os.unlink(body_path)
        except OSError:
            pass

    if res.returncode != 0:
        raise SystemExit(f"Failed creating task {key} ({title}): {res.stdout} {res.stderr}")

    tid = None
    out = res.stdout.strip()
    try:
        parsed = json.loads(out)
        tid = parsed.get("id") or parsed.get("task_id")
    except Exception:
        pass
    if not tid:
        m = re.search(r"\b(t_[0-9a-fA-F]+)\b", out)
        if m:
            tid = m.group(1)
    if not tid:
        raise SystemExit(f"Could not parse task id for {key}: {out}")
    cards_map[key] = tid
    created.append({"key": key, "id": tid, "title": title})

links = []
for idx, t in enumerate(tasks):
    key = t.get("key") or f"task_{idx+1}"
    child_id = cards_map[key]
    for pkey in t.get("parents", []):
        parent_id = cards_map.get(pkey, pkey)
        res = run_k(["link", parent_id, child_id], board=slug)
        if res.returncode != 0:
            raise SystemExit(f"Failed linking {parent_id} -> {child_id}: {res.stdout} {res.stderr}")
        links.append([parent_id, child_id])

verify = run_k(["list", "--json"], board=slug)
listed = json.loads(verify.stdout) if verify.returncode == 0 and verify.stdout.strip() else []
print(json.dumps({
    "ok": True,
    "board_slug": slug,
    "board_name": display_name,
    "created_count": len(created),
    "board_task_count": len(listed),
    "cards_map": cards_map,
    "links": links,
}))
"""


def cmd_discover_profiles(args: argparse.Namespace) -> int:
    local = list_local_profiles()
    remote_res = run_kanban_cmd(["assignees", "--json"], host=args.host)
    remote = []
    if remote_res.returncode == 0 and remote_res.stdout.strip():
        try:
            remote = json.loads(remote_res.stdout)
        except Exception:
            remote = []
    print(json.dumps({
        "local_profiles": local,
        "remote_host": args.host,
        "remote_assignees": remote,
    }, indent=2))
    return 0


def cmd_bootstrap(args: argparse.Namespace) -> int:
    tasks = json.loads(Path(args.tasks_json).read_text())
    if not isinstance(tasks, list):
        raise ValueError("tasks JSON must be a list of task objects")
    enriched_tasks: list[dict[str, Any]] = []
    for t in tasks:
        item = dict(t)
        resolved = resolve_profile_for_task(
            explicit_profile=item.get("assignee") or item.get("profile"),
            role_hint=item.get("role"),
            title=item.get("title", ""),
            body=item.get("body", ""),
            files=item.get("files"),
            repo=args.repo,
            default_profile=args.default_assignee,
        )
        item["assignee"] = resolved
        enriched_tasks.append(item)

    payload = {
        "hermes_bin": REMOTE_HERMES if args.host != "local" else "hermes",
        "slug": args.slug,
        "name": args.name,
        "tasks": enriched_tasks,
        "replace": args.replace,
    }
    res = run_remote_python(BOOTSTRAP_SCRIPT, payload, host=args.host, timeout=180)
    res["assignments"] = {
        (t.get("key") or f"task_{i+1}"): t["assignee"]
        for i, t in enumerate(enriched_tasks)
    }
    if args.out_map:
        out_path = Path(args.out_map)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps(res, indent=2))
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    kargs = ["list", "--json"] if args.json else ["list"]
    if args.assignee:
        kargs.extend(["--assignee", args.assignee])
    res = run_kanban_cmd(kargs, board=args.slug, host=args.host)
    if res.returncode != 0:
        print(res.stderr or res.stdout, file=sys.stderr)
        return res.returncode
    if args.out:
        Path(args.out).write_text(res.stdout)
    print(res.stdout, end="" if res.stdout.endswith("\n") else "\n")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    res = run_kanban_cmd(["stats"], board=args.slug, host=args.host)
    print(res.stdout)
    if res.stderr:
        print(res.stderr, file=sys.stderr)
    return res.returncode


def cmd_complete(args: argparse.Namespace) -> int:
    if args.unlink_parents:
        listed = run_kanban_cmd(["list", "--json"], board=args.slug, host=args.host)
        if listed.returncode == 0 and listed.stdout.strip():
            # Try unlinking explicit parents if provided; CLI errors list parents when blocked
            pass
    for parent_id in args.unlink:
        run_kanban_cmd(["unlink", args.id, parent_id], board=args.slug, host=args.host)

    res = run_kanban_cmd(
        ["complete", args.id, "--force", "--summary", args.summary],
        board=args.slug,
        host=args.host,
    )
    print(res.stdout)
    if res.returncode != 0:
        print(res.stderr, file=sys.stderr)
    return res.returncode


def cmd_block_state(args: argparse.Namespace, action: str) -> int:
    if action == "block":
        kargs = ["block", args.id, args.reason]
    else:
        kargs = ["unblock", args.id]
    res = run_kanban_cmd(kargs, board=args.slug, host=args.host)
    print(res.stdout)
    if res.returncode != 0:
        print(res.stderr, file=sys.stderr)
    return res.returncode


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Manage Jarvis Kanban boards on homeserver")
    p.add_argument("--host", default=DEFAULT_HOST, help="SSH host (default: homeserver; use 'local' for Mac)")
    sub = p.add_subparsers(dest="cmd", required=True)

    dp = sub.add_parser("discover-profiles", help="Discover local Hermes profiles and remote Kanban assignees")

    b = sub.add_parser("bootstrap", help="Create fresh board and atomically load profile-assigned blocked tasks + links")
    b.add_argument("--slug", required=True)
    b.add_argument("--name", required=True)
    b.add_argument("--tasks-json", required=True, help="JSON list of {key,title,body,assignee/role,priority,parents,...}")
    b.add_argument("--repo", help="Target repo path to infer project profile prefix (e.g. splitaro/iacgenie)")
    b.add_argument("--default-assignee", default="jarvis", help="Fallback Hermes profile when no specialist matches")
    b.add_argument("--out-map", help="Write resulting cards_map JSON here")
    b.add_argument("--replace", action="store_true", help="Delete existing board with same slug first")

    ls = sub.add_parser("list", help="List tasks on a board")
    ls.add_argument("--slug", required=True)
    ls.add_argument("--assignee")
    ls.add_argument("--json", action="store_true")
    ls.add_argument("--out", help="Save output to local file")

    st = sub.add_parser("stats", help="Show board statistics")
    st.add_argument("--slug", required=True)

    cp = sub.add_parser("complete", help="Complete a task with --force and evidence --summary")
    cp.add_argument("--slug", required=True)
    cp.add_argument("--id", required=True)
    cp.add_argument("--summary", required=True)
    cp.add_argument("--unlink", action="append", default=[], help="Parent task ID to unlink before completing")
    cp.add_argument("--unlink-parents", action="store_true")

    bl = sub.add_parser("block", help="Block a task")
    bl.add_argument("--slug", required=True)
    bl.add_argument("--id", required=True)
    bl.add_argument("--reason", required=True)

    ub = sub.add_parser("unblock", help="Unblock a task")
    ub.add_argument("--slug", required=True)
    ub.add_argument("--id", required=True)
    return p


def main() -> int:
    args = build_parser().parse_args()
    if args.cmd == "discover-profiles":
        return cmd_discover_profiles(args)
    if args.cmd == "bootstrap":
        return cmd_bootstrap(args)
    if args.cmd == "list":
        return cmd_list(args)
    if args.cmd == "stats":
        return cmd_stats(args)
    if args.cmd == "complete":
        return cmd_complete(args)
    if args.cmd == "block":
        return cmd_block_state(args, "block")
    if args.cmd == "unblock":
        return cmd_block_state(args, "unblock")
    return 2


if __name__ == "__main__":
    sys.exit(main())
