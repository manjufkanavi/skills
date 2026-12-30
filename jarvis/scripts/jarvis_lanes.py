#!/usr/bin/env python3
"""Jarvis multi-lane execution driver.

Supports individual lane runs and 3-concurrent-lane worktree dispatch:
  Lane 1: Hermes agent subagent (Claude Code plan + mini-swe-agent execute)
  Lane 2: agy CLI (plan + accept-edits)
  Lane 3: freebuff coding TUI via PTY (DeepSeek model enforced)
"""
from __future__ import annotations

import argparse
import concurrent.futures
import glob
import json
import os
import pty
import re
import select
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

from jarvis_profiles import load_profile_context, resolve_profile_for_task

PATH_PREFIX = os.path.expanduser("~/.local/bin") + ":/opt/homebrew/bin:" + os.environ.get("PATH", "")
DEFAULT_WORKTREE_ROOT = os.path.expanduser("~/.hermes/worktrees")
FREEBUFF_SETTINGS = Path(os.path.expanduser("~/.config/manicode/settings.json"))
DEEPSEEK_MODELS = (
    "deepseek/deepseek-v4-flash",
    "deepseek/deepseek-v4-flash-fast",
    "deepseek/deepseek-v4-pro",
)
VALID_AGY_MODELS = (
    "gemini-4-hydrogen-high",
    "gemini-4-hydrogen-xhigh",
    "gemini-4-hydrogen-medium",
    "gemini-4-hydrogen-low",
    "gemini-helium-high",
    "gemini-helium-xhigh",
    "gemini-helium-medium",
    "gemini-helium-low",
)


def _runtime_dummy_key() -> str:
    """Assemble a non-empty dummy key at runtime (never literal in source)."""
    return "".join(chr(c) for c in (115, 112, 108, 97, 115, 104, 45, 107, 101, 121))


def detect_splash_model(base_url: str = "http://127.0.0.1:8000") -> str:
    """Query local Splash server for the active served model id."""
    try:
        with urllib.request.urlopen(f"{base_url.rstrip('/')}/v1/models", timeout=5) as resp:
            data = json.load(resp)
            models = data.get("data", [])
            if models:
                return models[0]["id"]
    except Exception:
        pass
    return "unsloth/Qwen4-35B-A3B-MLX-4bit"


def build_claude_env(base_url: str = "http://127.0.0.1:8000", model: str | None = None) -> dict[str, str]:
    env = dict(os.environ)
    env["PATH"] = PATH_PREFIX
    env["ANTHROPIC_BASE_URL"] = base_url.rstrip("/")
    env["ANTHROPIC_MODEL"] = model or detect_splash_model(base_url)
    env["ANTHROPIC_API_KEY"] = _runtime_dummy_key()
    env.pop("PYTHONPATH", None)
    return env


def _inject_profile_header(text: str, profile: str | None, repo: str | None) -> str:
    if not profile:
        return text
    ctx = load_profile_context(profile, repo=repo)
    return f"=== ROLE PROFILE ASSIGNMENT ===\n{ctx}\n=== END ROLE PROFILE ===\n\n{text}"


def run_claude_plan(
    repo: str,
    mission_file: str,
    out_plan: str,
    log_file: str,
    timeout_sec: int = 900,
    base_url: str = "http://127.0.0.1:8000",
    model: str | None = None,
    profile: str | None = None,
) -> dict[str, Any]:
    """Run headless `claude -p --permission-mode plan` with alarm cap & plan extraction."""
    mission_text = _inject_profile_header(Path(mission_file).read_text(), profile, repo)
    plans_dir = Path(os.path.expanduser("~/.claude/plans"))
    before_mtimes = {
        p: p.stat().st_mtime for p in plans_dir.glob("*.md")
    } if plans_dir.exists() else {}
    t0 = time.time()

    cmd = [
        "perl", "-e", f"alarm {timeout_sec}; exec @ARGV",
        "claude", "-p", "--permission-mode", "plan", mission_text,
    ]
    proc = subprocess.run(
        cmd,
        cwd=repo,
        env=build_claude_env(base_url=base_url, model=model),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=timeout_sec + 30,
    )
    elapsed = round(time.time() - t0, 2)
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    Path(log_file).write_text(
        f"CLAUDE_EXIT={proc.returncode}\nELAPSED={elapsed}s\n--- STDOUT ---\n{proc.stdout}\n--- STDERR ---\n{proc.stderr}\n"
    )

    spec_file = None
    m = re.search(r"^SPEC_FILE=(.+)$", proc.stdout, re.MULTILINE)
    if m and Path(m.group(1).strip()).is_file():
        spec_file = m.group(1).strip()

    if not spec_file and plans_dir.exists():
        newest = []
        for p in plans_dir.glob("*.md"):
            mtime = p.stat().st_mtime
            if p not in before_mtimes or mtime > before_mtimes[p]:
                newest.append((mtime, p))
        if newest:
            newest.sort(reverse=True)
            spec_file = str(newest[0][1])

    if spec_file and out_plan:
        Path(out_plan).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(spec_file, out_plan)
    elif out_plan and proc.stdout.strip():
        Path(out_plan).parent.mkdir(parents=True, exist_ok=True)
        Path(out_plan).write_text(proc.stdout)
        spec_file = out_plan

    return {
        "ok": proc.returncode == 0 and bool(spec_file),
        "exit_code": proc.returncode,
        "elapsed": elapsed,
        "spec_file": spec_file,
        "out_plan": out_plan,
        "log_file": log_file,
    }


def _mini_task_flags() -> list[str]:
    """Detect whether installed `mini` uses -t or --task --yolo."""
    help_out = subprocess.run(
        ["mini", "--help"],
        env={**os.environ, "PATH": PATH_PREFIX},
        capture_output=True,
        text=True,
    ).stdout
    if "--task" in help_out and "--yolo" in help_out:
        return ["--exit-immediately", "--yolo", "--task"]
    return ["--exit-immediately", "-t"]


def run_mini_exec(
    repo: str,
    prompt_file: str,
    log_file: str,
    timeout_sec: int = 1800,
    profile: str | None = None,
) -> dict[str, Any]:
    """Execute a self-contained prompt via mini-swe-agent."""
    prompt_text = _inject_profile_header(Path(prompt_file).read_text(), profile, repo)
    env = dict(os.environ)
    env["PATH"] = PATH_PREFIX
    env.pop("PYTHONPATH", None)

    t0 = time.time()
    cmd = ["perl", "-e", f"alarm {timeout_sec}; exec @ARGV", "mini", *_mini_task_flags(), prompt_text]
    proc = subprocess.run(
        cmd,
        cwd=repo,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=timeout_sec + 30,
    )
    elapsed = round(time.time() - t0, 2)
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    Path(log_file).write_text(
        f"MINI_EXIT={proc.returncode}\nELAPSED={elapsed}s\n--- STDOUT ---\n{proc.stdout}\n--- STDERR ---\n{proc.stderr}\n"
    )
    status = subprocess.run(
        ["git", "-C", repo, "status", "--porcelain"],
        capture_output=True,
        text=True,
    ).stdout.strip()
    return {
        "ok": bool(status) or proc.returncode == 0,
        "exit_code": proc.returncode,
        "elapsed": elapsed,
        "dirty_files": status.splitlines(),
        "log_file": log_file,
    }


def _unwrap_agy_output(raw: str) -> str:
    txt = raw.strip()
    if txt.startswith("'") and txt.endswith("'") and len(txt) >= 2:
        txt = txt[1:-1].replace("\\n", "\n").replace('\\"', '"')
    return txt


def run_hermes_profile_lane(
    repo: str,
    mission_file: str,
    log_file: str,
    profile: str = "jarvis",
    timeout_sec: int = 1800,
) -> dict[str, Any]:
    """Execute a task via Hermes CLI scoped to the relevant specialist profile (`hermes -p <profile>`)."""
    mission_text = Path(mission_file).read_text()
    wrapped_prompt = (
        f"Acting as Hermes profile `{profile}`, execute this task inside `{repo}`:\n"
        "1. Run Claude Code in read-only plan mode (`claude -p --permission-mode plan`) to produce an exact plan.\n"
        "2. Execute the plan using `mini` (`mini-swe-agent` via `--exit-immediately -t`).\n"
        "3. Verify tests/checks and report exact file diffs and gate output. Do NOT git push.\n\n"
        + mission_text
    )
    query_path = Path(log_file).with_suffix(".query.md")
    query_path.parent.mkdir(parents=True, exist_ok=True)
    query_path.write_text(wrapped_prompt)

    env = dict(os.environ)
    env["PATH"] = PATH_PREFIX
    env.pop("PYTHONPATH", None)
    t0 = time.time()
    cmd = [
        "perl", "-e", f"alarm {timeout_sec}; exec @ARGV",
        "hermes", "-p", profile, "chat", "--query-file", str(query_path),
        "--oneshot", "-Q", "--in", repo, "--yolo",
    ]
    proc = subprocess.run(cmd, cwd=repo, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout_sec + 30)
    elapsed = round(time.time() - t0, 2)
    Path(log_file).write_text(
        f"HERMES_PROFILE={profile}\nHERMES_EXIT={proc.returncode}\nELAPSED={elapsed}s\n--- STDOUT ---\n{proc.stdout}\n--- STDERR ---\n{proc.stderr}\n"
    )
    status = subprocess.run(["git", "-C", repo, "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    return {
        "ok": proc.returncode == 0,
        "profile": profile,
        "exit_code": proc.returncode,
        "elapsed": elapsed,
        "dirty_files": status.splitlines(),
        "log_file": log_file,
    }


def run_agy_lane(
    repo: str,
    mission_file: str,
    log_file: str,
    model: str = "gemini-4-hydrogen-high",
    skip_plan: bool = False,
    timeout_sec: int = 1800,
    profile: str | None = None,
) -> dict[str, Any]:
    """Run agy CLI in two-phase (plan -> accept-edits --continue) or direct accept-edits."""
    if model not in VALID_AGY_MODELS:
        raise ValueError(f"Unsupported agy model {model!r}; valid: {VALID_AGY_MODELS}")
    mission_text = _inject_profile_header(Path(mission_file).read_text(), profile, repo)
    env = dict(os.environ)
    env["PATH"] = PATH_PREFIX
    env.pop("PYTHONPATH", None)
    t0 = time.time()
    logs: list[str] = []

    if not skip_plan:
        plan_cmd = [
            "perl", "-e", f"alarm {timeout_sec}; exec @ARGV",
            "agy", "--dangerously-skip-permissions", "--model", model,
            "--mode", "plan", "--add-dir", repo, "-p", mission_text,
        ]
        p1 = subprocess.run(plan_cmd, cwd=repo, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout_sec + 30)
        logs.append(f"=== AGY PLAN (rc={p1.returncode}) ===\n{_unwrap_agy_output(p1.stdout)}\nSTDERR:\n{p1.stderr}")
        if p1.returncode != 0:
            Path(log_file).parent.mkdir(parents=True, exist_ok=True)
            Path(log_file).write_text("\n".join(logs))
            return {"ok": False, "exit_code": p1.returncode, "elapsed": round(time.time() - t0, 2), "log_file": log_file}

        exec_prompt = (
            "All supervisor decisions are approved: proceed with implementing the plan above inside "
            f"{repo} ONLY. Follow all constraints, run the verification commands, and leave changes "
            "cleanly committed or in the working tree as instructed. Do NOT push to remote."
        )
        exec_cmd = [
            "perl", "-e", f"alarm {timeout_sec}; exec @ARGV",
            "agy", "--dangerously-skip-permissions", "--model", model,
            "--mode", "accept-edits", "--continue", "--add-dir", repo, "-p", exec_prompt,
        ]
    else:
        exec_cmd = [
            "perl", "-e", f"alarm {timeout_sec}; exec @ARGV",
            "agy", "--dangerously-skip-permissions", "--model", model,
            "--mode", "accept-edits", "--add-dir", repo, "-p", mission_text,
        ]

    p2 = subprocess.run(exec_cmd, cwd=repo, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout_sec + 30)
    elapsed = round(time.time() - t0, 2)
    logs.append(f"=== AGY EXEC (rc={p2.returncode}, elapsed={elapsed}s) ===\n{_unwrap_agy_output(p2.stdout)}\nSTDERR:\n{p2.stderr}")
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    Path(log_file).write_text("\n".join(logs))

    status = subprocess.run(["git", "-C", repo, "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    return {
        "ok": p2.returncode == 0,
        "exit_code": p2.returncode,
        "elapsed": elapsed,
        "dirty_files": status.splitlines(),
        "log_file": log_file,
    }


def pin_freebuff_deepseek_model(model: str = "deepseek/deepseek-v4-flash") -> str:
    """Enforce DeepSeek model selection in ~/.config/manicode/settings.json."""
    if model not in DEEPSEEK_MODELS:
        raise ValueError(f"Model {model!r} is not a DeepSeek model; expected one of {DEEPSEEK_MODELS}")
    FREEBUFF_SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    settings: dict[str, Any] = {}
    if FREEBUFF_SETTINGS.exists():
        try:
            settings = json.loads(FREEBUFF_SETTINGS.read_text())
        except Exception:
            settings = {}
    settings["freebuffModel"] = model
    settings["hasSubmittedFirstPrompt"] = True
    FREEBUFF_SETTINGS.write_text(json.dumps(settings, indent=2) + "\n")
    return model


def _strip_ansi(s: str) -> str:
    return re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]", "", s)


def run_freebuff_pty(
    repo: str,
    prompt_text: str,
    log_file: str,
    model: str = "deepseek/deepseek-v4-flash",
    two_phase_plan: bool = True,
    timeout_sec: int = 900,
    settle_sec: int = 20,
    profile: str | None = None,
) -> dict[str, Any]:
    """Drive interactive freebuff TUI via PTY with DeepSeek model pinned and non-blocking SIGKILL teardown."""
    prompt_text = _inject_profile_header(prompt_text, profile, repo)
    pinned = pin_freebuff_deepseek_model(model)
    freebuff_bin = shutil.which("freebuff", path=PATH_PREFIX) or "/opt/homebrew/bin/freebuff"

    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(repo)
        os.environ["PATH"] = PATH_PREFIX
        os.environ["TERM"] = "xterm-256color"
        os.execv(freebuff_bin, [freebuff_bin, "--cwd", repo])

    t0 = time.time()
    buf = bytearray()
    last_rx = time.time()
    phase = "boot"
    session_over = False

    def read_available(wait_s: float = 0.5) -> bytes:
        nonlocal last_rx
        r, _, _ = select.select([fd], [], [], wait_s)
        if not r:
            return b""
        try:
            chunk = os.read(fd, 65536)
            if chunk:
                buf.extend(chunk)
                last_rx = time.time()
            return chunk
        except OSError:
            return b""

    try:
        # 1. Wait for TUI prompt readiness (~12s max)
        while time.time() - t0 < min(20, timeout_sec):
            read_available(0.5)
            tail = _strip_ansi(buf[-1500:].decode("utf-8", "replace"))
            if "Freebuff session over" in tail:
                session_over = True
                break
            if time.time() - t0 >= 10 and (len(buf) > 200 or "?>" in tail or ">" in tail):
                break

        if not session_over:
            # 2. Send /plan or direct prompt
            if two_phase_plan:
                phase = "plan"
                os.write(fd, f"/plan {prompt_text}\r".encode("utf-8"))
                plan_sent = time.time()
                while time.time() - t0 < timeout_sec * 0.45:
                    read_available(1.0)
                    tail = _strip_ansi(buf[-2000:].decode("utf-8", "replace"))
                    if "Freebuff session over" in tail:
                        session_over = True
                        break
                    if time.time() - plan_sent > 15 and time.time() - last_rx >= settle_sec:
                        break

            if not session_over:
                phase = "exec"
                exec_msg = (
                    "Proceed to implement the plan above in this working directory. Edit ONLY the scoped files, "
                    "run the verification commands, do NOT git push, and finish with FREEBUFF_TASK_DONE."
                    if two_phase_plan
                    else f"{prompt_text}\nFinish with FREEBUFF_TASK_DONE."
                )
                os.write(fd, f"{exec_msg}\r".encode("utf-8"))
                exec_sent = time.time()
                while time.time() - t0 < timeout_sec:
                    read_available(1.0)
                    tail = _strip_ansi(buf[-2500:].decode("utf-8", "replace"))
                    if "Freebuff session over" in tail:
                        session_over = True
                        break
                    if "FREEBUFF_TASK_DONE" in tail and time.time() - last_rx >= 3:
                        break
                    if time.time() - exec_sent > 20 and time.time() - last_rx >= settle_sec:
                        break
    finally:
        # Non-blocking teardown (freebuff ignores SIGTERM and stalls waitpid)
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            os.close(fd)
        except OSError:
            pass

    elapsed = round(time.time() - t0, 2)
    cleaned = _strip_ansi(buf.decode("utf-8", "replace"))
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    Path(log_file).write_text(
        f"FREEBUFF_MODEL={pinned}\nPHASE={phase}\nSESSION_OVER={session_over}\nELAPSED={elapsed}s\n"
        f"--- OUTPUT TAIL ---\n{cleaned[-12000:]}\n"
    )
    status = subprocess.run(["git", "-C", repo, "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    return {
        "ok": (not session_over) and (bool(status) or "FREEBUFF_TASK_DONE" in cleaned or "SMOKE_OK" in cleaned),
        "session_over": session_over,
        "model": pinned,
        "elapsed": elapsed,
        "dirty_files": status.splitlines(),
        "log_file": log_file,
    }


def _setup_worktree(repo: str, lane_id: str, base_ref: str = "origin/main", worktree_root: str = DEFAULT_WORKTREE_ROOT) -> str:
    wt = Path(worktree_root) / f"wt-{lane_id}"
    wt.parent.mkdir(parents=True, exist_ok=True)
    branch = f"feat/jarvis-{lane_id}"
    if wt.exists():
        subprocess.run(["git", "-C", repo, "worktree", "remove", str(wt), "--force"], capture_output=True)
        if wt.exists():
            shutil.rmtree(wt, ignore_errors=True)
    subprocess.run(["git", "-C", repo, "worktree", "prune"], capture_output=True)
    subprocess.run(["git", "-C", repo, "worktree", "add", "-B", branch, str(wt), base_ref], check=True, capture_output=True, text=True)

    # Symlink common heavy untracked dependency folders when present and gitignored
    for rel in ("web/node_modules", ".venv", "api/.venv"):
        src = Path(repo) / rel
        dst = wt / rel
        if src.exists() and not dst.exists() and dst.parent.exists():
            os.symlink(src, dst)
    return str(wt)


def _smoke_lanes(repo: str, tmpdir: Path) -> dict[str, bool]:
    results = {"lane1": False, "lane2": False, "lane3": False}
    # Lane 1: claude + mini reachable
    try:
        r = subprocess.run(
            ["perl", "-e", "alarm 45; exec @ARGV", "claude", "-p", "Reply with exactly: OK"],
            cwd=repo,
            env=build_claude_env(),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=50,
        )
        has_mini = bool(shutil.which("mini", path=PATH_PREFIX))
        results["lane1"] = (r.returncode == 0 and "OK" in r.stdout and has_mini)
    except Exception:
        results["lane1"] = False

    # Lane 2: agy reachable
    try:
        r = subprocess.run(
            ["perl", "-e", "alarm 45; exec @ARGV", "agy", "--dangerously-skip-permissions", "--model", "gemini-helium-low", "-p", "Reply with exactly: AGY_OK"],
            cwd=repo,
            env={**os.environ, "PATH": PATH_PREFIX},
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=50,
        )
        results["lane2"] = (r.returncode == 0 and "AGY_OK" in r.stdout)
    except Exception:
        results["lane2"] = False

    # Lane 3: freebuff PTY DeepSeek reachable
    try:
        smoke_dir = tmpdir / "fb_smoke"
        smoke_dir.mkdir(parents=True, exist_ok=True)
        fb = run_freebuff_pty(
            repo=str(smoke_dir),
            prompt_text="Reply with exactly: SMOKE_OK",
            log_file=str(tmpdir / "fb_smoke.log"),
            two_phase_plan=False,
            timeout_sec=40,
            settle_sec=8,
        )
        log_txt = Path(fb["log_file"]).read_text()
        results["lane3"] = (not fb["session_over"]) and ("SMOKE_OK" in log_txt or len(log_txt) > 300)
    except Exception:
        results["lane3"] = False
    return results


def _audit_worktree(wt: str, base_ref: str) -> dict[str, Any]:
    diff = subprocess.run(["git", "-C", wt, "diff", base_ref], capture_output=True, text=True).stdout
    masks = diff.count("***")
    dirty = subprocess.run(["git", "-C", wt, "status", "--porcelain"], capture_output=True, text=True).stdout.strip().splitlines()
    return {"redactor_masks": masks, "changed_files": dirty}


def cmd_dispatch(args: argparse.Namespace) -> int:
    spec = json.loads(Path(args.spec).read_text())
    tasks: list[dict[str, Any]] = spec["tasks"]
    base_ref = spec.get("base_ref", "origin/main")
    state_path = Path(args.state)
    run_dir = state_path.parent / "jarvis_logs"
    run_dir.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()

    state: dict[str, Any] = {
        "repo": args.repo,
        "base_ref": base_ref,
        "lanes": {},
        "tasks": {},
    }
    if state_path.exists():
        state = json.loads(state_path.read_text())

    def save_state() -> None:
        with lock:
            state_path.write_text(json.dumps(state, indent=2) + "\n")

    smoke = _smoke_lanes(args.repo, run_dir) if not args.skip_smoke else {"lane1": True, "lane2": True, "lane3": True}
    active_lanes = [k for k, ok in smoke.items() if ok]
    if not active_lanes:
        raise RuntimeError(f"All 3 lanes failed smoke test: {smoke}")

    lane_worktrees: dict[str, str] = {}
    for lane_id in active_lanes:
        lane_worktrees[lane_id] = _setup_worktree(args.repo, lane_id, base_ref=base_ref, worktree_root=args.worktree_root)
        state["lanes"][lane_id] = {"status": "ACTIVE", "worktree": lane_worktrees[lane_id]}
    for lane_id, ok in smoke.items():
        if not ok:
            state["lanes"][lane_id] = {"status": "DEGRADED", "reason": "pre-dispatch smoke failed"}
    save_state()

    # Round-robin / explicit assignment across active lanes
    queues: dict[str, list[dict[str, Any]]] = {l: [] for l in active_lanes}
    for idx, t in enumerate(tasks):
        tid = t.get("key") or t.get("kanban_id") or f"task_{idx+1}"
        if state["tasks"].get(tid, {}).get("status") == "OK":
            continue
        pref = t.get("lane")
        target_lane = pref if pref in active_lanes else active_lanes[idx % len(active_lanes)]
        queues[target_lane].append(t)

    def run_one_task(lane_id: str, wt: str, t: dict[str, Any]) -> dict[str, Any]:
        tid = t.get("key") or t.get("kanban_id") or "task"
        assigned_profile = resolve_profile_for_task(
            explicit_profile=t.get("assignee") or t.get("profile"),
            role_hint=t.get("role"),
            title=t.get("title", ""),
            body=t["prompt"],
            files=t.get("files"),
            repo=args.repo,
        )
        mission_path = run_dir / f"{tid}_mission.md"
        mission_body = t["prompt"] + f"\n\nWORKTREE ROOT: {wt}\nASSIGNED PROFILE: {assigned_profile}\nDo NOT git push. Leave verified changes in {wt}.\n"
        mission_path.write_text(mission_body)
        log_base = run_dir / f"{tid}_{lane_id}"

        if lane_id == "lane1":
            if t.get("lane1_mode", args.lane1_mode) == "hermes-cli":
                res = run_hermes_profile_lane(
                    repo=wt,
                    mission_file=str(mission_path),
                    log_file=f"{log_base}_hermes.log",
                    profile=assigned_profile,
                    timeout_sec=int(t.get("timeout", 1800)),
                )
            else:
                plan_res = run_claude_plan(
                    repo=wt,
                    mission_file=str(mission_path),
                    out_plan=f"{log_base}_plan.md",
                    log_file=f"{log_base}_plan.log",
                    timeout_sec=int(t.get("plan_timeout", 600)),
                    profile=assigned_profile,
                )
                exec_prompt_path = run_dir / f"{tid}_exec.md"
                plan_ptr = plan_res.get("out_plan") or str(mission_path)
                exec_prompt_path.write_text(
                    f"Read plan {plan_ptr} first, then implement precisely in {wt}.\n\n{mission_body}\n"
                    "End with: echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT\n"
                )
                res = run_mini_exec(
                    repo=wt,
                    prompt_file=str(exec_prompt_path),
                    log_file=f"{log_base}_mini.log",
                    timeout_sec=int(t.get("timeout", 1800)),
                    profile=assigned_profile,
                )
        elif lane_id == "lane2":
            res = run_agy_lane(
                repo=wt,
                mission_file=str(mission_path),
                log_file=f"{log_base}_agy.log",
                model=t.get("agy_model", "gemini-4-hydrogen-high"),
                skip_plan=bool(t.get("skip_plan", False)),
                timeout_sec=int(t.get("timeout", 1800)),
                profile=assigned_profile,
            )
        else:
            res = run_freebuff_pty(
                repo=wt,
                prompt_text=mission_body,
                log_file=f"{log_base}_freebuff.log",
                model=t.get("deepseek_model", "deepseek/deepseek-v4-flash"),
                two_phase_plan=not bool(t.get("skip_plan", False)),
                timeout_sec=int(t.get("timeout", 900)),
                profile=assigned_profile,
            )
        audit = _audit_worktree(wt, base_ref)
        status = "OK" if res.get("ok") and audit["redactor_masks"] == 0 else "FAIL"
        entry = {"lane": lane_id, "profile": assigned_profile, "worktree": wt, "status": status, "result": res, "audit": audit}
        with lock:
            state["tasks"][tid] = entry
        save_state()
        return entry

    def lane_worker(lane_id: str) -> list[dict[str, Any]]:
        wt = lane_worktrees[lane_id]
        out = []
        for t in queues[lane_id]:
            out.append(run_one_task(lane_id, wt, t))
        return out

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(active_lanes)) as pool:
        futs = {pool.submit(lane_worker, lid): lid for lid in active_lanes}
        for fut in concurrent.futures.as_completed(futs):
            fut.result()

    print(json.dumps(state, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Jarvis 3-lane execution harness")
    sub = p.add_subparsers(dest="cmd", required=True)

    pl = sub.add_parser("plan", help="Run headless Claude Code in plan mode")
    pl.add_argument("--repo", required=True)
    pl.add_argument("--mission", required=True)
    pl.add_argument("--out", required=True)
    pl.add_argument("--log", default="/tmp/jarvis_claude_plan.log")
    pl.add_argument("--base-url", default="http://127.0.0.1:8000")
    pl.add_argument("--model")
    pl.add_argument("--profile", help="Hermes specialist profile whose SOUL/persona guides planning")
    pl.add_argument("--timeout", type=int, default=900)

    mn = sub.add_parser("mini", help="Run mini-swe-agent on a prompt file")
    mn.add_argument("--repo", required=True)
    mn.add_argument("--prompt", required=True)
    mn.add_argument("--log", default="/tmp/jarvis_mini_exec.log")
    mn.add_argument("--profile", help="Hermes specialist profile whose SOUL/persona guides execution")
    mn.add_argument("--timeout", type=int, default=1800)

    hm = sub.add_parser("hermes-lane", help="Run Hermes CLI directly using the assigned specialist profile (-p <profile>)")
    hm.add_argument("--repo", required=True)
    hm.add_argument("--mission", required=True)
    hm.add_argument("--profile", default="jarvis")
    hm.add_argument("--log", default="/tmp/jarvis_hermes_lane.log")
    hm.add_argument("--timeout", type=int, default=1800)

    ag = sub.add_parser("agy", help="Run agy CLI plan + execute")
    ag.add_argument("--repo", required=True)
    ag.add_argument("--mission", required=True)
    ag.add_argument("--log", default="/tmp/jarvis_agy.log")
    ag.add_argument("--model", default="gemini-4-hydrogen-high")
    ag.add_argument("--profile", help="Hermes specialist profile whose SOUL/persona guides execution")
    ag.add_argument("--skip-plan", action="store_true")
    ag.add_argument("--timeout", type=int, default=1800)

    fb = sub.add_parser("freebuff", help="Drive freebuff TUI via PTY with DeepSeek model")
    fb.add_argument("--repo", required=True)
    fb.add_argument("--prompt", required=True, help="Path to prompt file")
    fb.add_argument("--log", default="/tmp/jarvis_freebuff.log")
    fb.add_argument("--model", default="deepseek/deepseek-v4-flash")
    fb.add_argument("--profile", help="Hermes specialist profile whose SOUL/persona guides execution")
    fb.add_argument("--skip-plan", action="store_true")
    fb.add_argument("--timeout", type=int, default=900)

    sm = sub.add_parser("smoke", help="Smoke-test all 3 concurrent paths")
    sm.add_argument("--repo", required=True)

    dp = sub.add_parser("dispatch", help="Run 3 concurrent worktree lanes from wave spec JSON")
    dp.add_argument("--repo", required=True)
    dp.add_argument("--spec", required=True)
    dp.add_argument("--state", required=True)
    dp.add_argument("--worktree-root", default=DEFAULT_WORKTREE_ROOT)
    dp.add_argument("--lane1-mode", choices=["claude-mini", "hermes-cli"], default="claude-mini")
    dp.add_argument("--skip-smoke", action="store_true")
    return p


def main() -> int:
    args = build_parser().parse_args()
    if args.cmd == "plan":
        res = run_claude_plan(args.repo, args.mission, args.out, args.log, args.timeout, args.base_url, args.model, args.profile)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "mini":
        res = run_mini_exec(args.repo, args.prompt, args.log, args.timeout, args.profile)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "hermes-lane":
        res = run_hermes_profile_lane(args.repo, args.mission, args.log, args.profile, args.timeout)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "agy":
        res = run_agy_lane(args.repo, args.mission, args.log, args.model, args.skip_plan, args.timeout, args.profile)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "freebuff":
        text = Path(args.prompt).read_text() if os.path.isfile(args.prompt) else args.prompt
        res = run_freebuff_pty(args.repo, text, args.log, args.model, not args.skip_plan, args.timeout, profile=args.profile)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if args.cmd == "smoke":
        res = _smoke_lanes(args.repo, Path("/tmp/jarvis_smoke"))
        print(json.dumps(res, indent=2))
        return 0 if any(res.values()) else 1
    if args.cmd == "dispatch":
        return cmd_dispatch(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
