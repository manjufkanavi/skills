#!/usr/bin/env python3
"""Supervised kanban batch driver: run mini-swe-agent per card, verify, commit, push, complete.

USAGE: python3 mini-batch-driver.py <repo_root> <batch_spec.json> <results_out.json>

Batch spec: list of {kanban_id, title, prompt, verify:[{cmd,cwd?,timeout?}], commit, summary, timeout?}
Per card: mini one-shot -> dirty-tree assert -> verify gates -> git add -A/commit/push ->
ls-remote push verification -> hermes kanban complete --summary.
Halts the whole batch on first failure; results persist incrementally.

PREREQUISITES (checked before first card):
  * mini on PATH (~/.local/bin); harness smoke test recently PASSED
  * repo worktree CLEAN — absorb/quarantine any displaced-worker WIP first
    (git add -A would otherwise sweep it into card #1's commit)
  * cards stay BLOCKED/todo — never unblock (gateway dispatcher races ready cards)
Adapt MINI/HERMES paths and the spec format to your setup; dry-run against a
throwaway spec (one trivial card) before pointing it at a real board.
"""
import json, os, subprocess, sys, time

MINI = os.path.expanduser("~/.local/bin/mini")
HERMES = os.path.expanduser("~/.local/bin/hermes")
os.environ["PATH"] = os.path.expanduser("~/.local/bin:") + os.environ["PATH"]


def sh(args, cwd, timeout=900):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def main():
    repo, spec_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    batch = json.load(open(spec_path))
    git = lambda *a, t=300: sh(["git", *a], repo, timeout=t)  # noqa: E731

    _, st = git("status", "--porcelain")
    if st.strip():
        print("REFUSED: worktree not clean — absorb/quarantine WIP first", flush=True)
        sys.exit(2)

    results = []
    for i, task in enumerate(batch):
        rec = {"idx": i, "kanban_id": task.get("kanban_id"), "title": task["title"]}
        t0 = time.time()
        print(f"[{time.strftime('%H:%M:%S')}] START {task['title']}", flush=True)

        try:
            proc = subprocess.run(
                [MINI, "--exit-immediately", "-t", task["prompt"]],
                cwd=repo, capture_output=True, text=True,
                timeout=task.get("timeout", 1500),
            )
            rec["mini_rc"] = proc.returncode
            rec["mini_tail"] = (proc.stdout or "")[-1500:]
        except subprocess.TimeoutExpired:
            rec["mini_rc"], rec["mini_tail"] = "TIMEOUT", "mini exceeded task timeout"
        rec["mini_secs"] = round(time.time() - t0, 1)

        _, dirty = git("status", "--porcelain")
        rec["dirty_after_mini"] = bool(dirty.strip())
        if not rec["dirty_after_mini"]:
            rec["verdict"] = "HALT-no-changes-produced"
            results.append(rec); json.dump(results, open(out_path, "w"), indent=2)
            print(f"[{time.strftime('%H:%M:%S')}] HALT {rec['verdict']} (inspect manually)", flush=True)
            return

        all_ok = True
        verd = []
        for v in task.get("verify", []):
            cwd = os.path.expanduser(v.get("cwd", repo)).replace("~", repo) if v.get("cwd") else repo
            rc, out = sh(["bash", "-c", v["cmd"]], cwd, timeout=v.get("timeout", 900))
            verd.append({"cmd": v["cmd"], "rc": rc, "tail": out[-900:]})
            all_ok &= rc == 0
        rec["verify"] = verd
        if not all_ok:
            rec["verdict"] = "HALT-verify-failed"
            results.append(rec); json.dump(results, open(out_path, "w"), indent=2)
            print(f"[{time.strftime('%H:%M:%S')}] HALT {rec['verdict']}", flush=True)
            return

        git("add", "-A")
        rc, out = git("commit", "-m", task["commit"])
        if rc != 0:
            rec.update(verdict="HALT-commit-failed", commit_out=out[-600:])
            results.append(rec); json.dump(results, open(out_path, "w"), indent=2)
            print(f"[{time.strftime('%H:%M:%S')}] HALT {rec['verdict']}", flush=True)
            return
        _, sha = git("rev-parse", "HEAD")
        rec["commit"] = sha.strip()

        git("push", "origin", "HEAD:main", t=300)
        time.sleep(2)
        _, ls = git("ls-remote", "origin", "main", t=120)
        rec["push_verified"] = ls.split()[0] == rec["commit"] if ls.split() else False
        if not rec["push_verified"]:
            rec["verdict"] = "HALT-push-not-landed"
            results.append(rec); json.dump(results, open(out_path, "w"), indent=2)
            print(f"[{time.strftime('%H:%M:%S')}] HALT {rec['verdict']}", flush=True)
            return

        if task.get("kanban_id"):
            summary = task.get("summary", "") + f" | commit {rec['commit'][:8]} pushed+verified"
            rc, out = sh([HERMES, "kanban", "complete", task["kanban_id"], "--summary", summary], repo, timeout=120)
            rec["kanban_rc"], rec["kanban_out"] = rc, out[-400:]
        rec["verdict"] = "OK"
        results.append(rec); json.dump(results, open(out_path, "w"), indent=2)
        print(f"[{time.strftime('%H:%M:%S')}] OK {task['title']} commit={rec['commit'][:8]} secs={rec['mini_secs']}", flush=True)

    print(f"[{time.strftime('%H:%M:%S')}] BATCH COMPLETE ({len(results)}/{len(batch)})", flush=True)


if __name__ == "__main__":
    main()
