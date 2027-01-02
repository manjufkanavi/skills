#!/usr/bin/env python3
"""Shared Hermes profile discovery, role routing, and persona context loader for Jarvis."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

PROFILES_DIR = Path(os.path.expanduser("~/.hermes/profiles"))

ROLE_ALIASES: dict[str, tuple[str, ...]] = {
    "ux-qa": ("ux-qa", "ux_qa", "ux qa", "visual-qa", "visual qa", "pixel audit", "agy vision"),
    "ux": ("ux", "ux-research", "ux-designer", "ux_designer", "design", "wireframe", "usability", "prototype", "a11y", "heuristic"),
    "ui": ("ui", "ui-dev", "ui-developer", "flutter", "widget", "component", "css", "tailwind", "screen", "layout"),
    "frontend": ("frontend", "react", "vite", "next", "nextjs", "web-ui"),
    "backend": ("backend", "api", "fastapi", "postgres", "sql", "alembic", "migration", "endpoint", "auth", "router", "service"),
    "qa": ("qa", "test", "testing", "pytest", "playwright", "appium", "e2e", "bdd", "allure", "sast", "regression"),
    "devops": ("devops", "deploy", "docker", "compose", "ci", "cd", "gitea", "ansible", "nginx", "tunnel", "openbao", "emulator", "infra"),
    "security": ("security", "secops", "idor", "jwt", "rbac", "threat", "cve", "audit", "vulnerability"),
    "docs": ("docs", "documentation", "diataxis", "readme", "runbook", "guide"),
    "pm": ("pm", "product", "product-manager", "prd", "backlog", "roadmap", "rice", "jtbd"),
    "marketing": ("marketing", "aso", "play-store", "positioning", "launch", "copy", "promo"),
    "architect": ("architect", "architecture", "adr", "c4", "contract", "system-design", "topology"),
    "jarvis": ("jarvis", "orchestrator", "coordinator"),
}


def list_local_profiles() -> dict[str, dict[str, Any]]:
    """Scan ~/.hermes/profiles/* and return metadata + description + SOUL path."""
    profiles: dict[str, dict[str, Any]] = {}
    if not PROFILES_DIR.is_dir():
        return profiles

    for entry in sorted(PROFILES_DIR.iterdir()):
        if not entry.is_dir() or entry.name.startswith("."):
            continue
        soul_path = entry / "SOUL.md"
        prof_yaml = entry / "profile.yaml"
        desc = ""
        if prof_yaml.is_file():
            raw = prof_yaml.read_text(errors="replace")
            m = re.search(r"description:\s*(.+?)(?:\ndescription_auto:|\Z)", raw, re.DOTALL)
            if m:
                desc = " ".join(line.strip().strip("'\"") for line in m.group(1).splitlines())
        if not desc and soul_path.is_file():
            raw_soul = soul_path.read_text(errors="replace")
            m = re.search(r"^description:\s*(.+)$", raw_soul, re.MULTILINE)
            if m:
                desc = m.group(1).strip().strip("'\"")
        profiles[entry.name] = {
            "name": entry.name,
            "path": str(entry),
            "description": desc,
            "has_soul": soul_path.is_file(),
            "soul_path": str(soul_path) if soul_path.is_file() else None,
        }
    return profiles


def infer_project_prefix(repo: str | None = None, profiles: dict[str, dict[str, Any]] | None = None) -> str | None:
    """Infer profile prefix such as 'splitaro' or 'iacgenie' from repo path or .agent/README.md."""
    catalog = profiles if profiles is not None else list_local_profiles()
    prefixes = sorted({name.split("-", 1)[0] for name in catalog if "-" in name}, key=len, reverse=True)
    if repo:
        repo_lower = Path(repo).name.lower()
        for pref in prefixes:
            if pref in repo_lower:
                return pref
        agent_readme = Path(repo) / ".agent" / "README.md"
        if agent_readme.is_file():
            txt = agent_readme.read_text(errors="replace").lower()
            for pref in prefixes:
                if f"{pref}-" in txt:
                    return pref
    return None


def resolve_profile_for_task(
    explicit_profile: str | None = None,
    role_hint: str | None = None,
    title: str = "",
    body: str = "",
    files: list[str] | None = None,
    repo: str | None = None,
    default_profile: str = "jarvis",
) -> str:
    """Resolve the best matching existing Hermes profile for a task."""
    catalog = list_local_profiles()
    if explicit_profile and explicit_profile in catalog:
        return explicit_profile

    prefix = infer_project_prefix(repo, catalog)
    # 1. Explicit short role or non-exact profile name (e.g. "ux", "ux-design", "backend")
    candidates_text = " ".join(filter(None, [explicit_profile, role_hint, title, body, " ".join(files or [])])).lower()

    def _pick_by_role(role: str) -> str | None:
        role_candidates: list[str] = []
        if role == "pm" and prefix == "iacgenie":
            role_candidates.append("iacgenie-product")
        if prefix:
            role_candidates.append(f"{prefix}-{role}")
        for name in catalog:
            if name.endswith(f"-{role}") or name == role:
                role_candidates.append(name)
        for cand in role_candidates:
            if cand in catalog:
                return cand
        return None

    # Check explicit/role_hint first with higher priority than general text
    if explicit_profile or role_hint:
        probe = " ".join(filter(None, [explicit_profile, role_hint])).lower()
        for role, kws in ROLE_ALIASES.items():
            if any(re.search(rf"\b{re.escape(kw)}\b", probe) for kw in kws):
                found = _pick_by_role(role)
                if found:
                    return found

    # 2. Score all roles against title + body + files
    scores: list[tuple[int, str]] = []
    for role, kws in ROLE_ALIASES.items():
        if role == "jarvis":
            continue
        score = sum(1 for kw in kws if re.search(rf"\b{re.escape(kw)}\b", candidates_text))
        if score > 0:
            scores.append((score, role))
    scores.sort(reverse=True)
    for _, role in scores:
        found = _pick_by_role(role)
        if found:
            return found

    return default_profile if default_profile in catalog else "default"


def load_profile_context(profile: str, repo: str | None = None, max_chars: int = 3500) -> str:
    """Build an actionable role-context block from the profile's SOUL.md and repo persona."""
    catalog = list_local_profiles()
    info = catalog.get(profile)
    if not info:
        return f"ACTIVE HERMES PROFILE: {profile} (not found locally; proceed as Jarvis orchestrator)."

    lines = [
        f"ACTIVE HERMES PROFILE: {profile}",
    ]
    if info.get("description"):
        lines.append(f"PROFILE DESCRIPTION: {info['description']}")

    soul_text = ""
    if info.get("soul_path"):
        soul_text = Path(info["soul_path"]).read_text(errors="replace").strip()

    # Locate referenced persona file inside repo/.agent/personas/ if mentioned or matching role
    persona_snippet = ""
    if repo:
        repo_path = Path(repo)
        persona_candidates: list[Path] = []
        m = re.search(r"(\.agent/personas/[^\s`'\")]+)", soul_text)
        if m:
            persona_candidates.append(repo_path / m.group(1))
        role_slug = profile.split("-", 1)[1] if "-" in profile else profile
        personas_dir = repo_path / ".agent" / "personas"
        if personas_dir.is_dir():
            for p in sorted(personas_dir.iterdir()):
                if role_slug in p.name.lower():
                    if p.is_file():
                        persona_candidates.append(p)
                    elif p.is_dir() and (p / "persona.md").is_file():
                        persona_candidates.append(p / "persona.md")
        for cand in persona_candidates:
            if cand.is_file():
                persona_snippet = f"REPO PERSONA ({cand}):\n{cand.read_text(errors='replace')[:1800]}"
                break

    if soul_text:
        lines.append("PROFILE SOUL.MD:\n" + soul_text[:1500])
    if persona_snippet:
        lines.append(persona_snippet)

    combined = "\n\n".join(lines)
    return combined[:max_chars]


def _cli_main() -> int:
    import argparse

    p = argparse.ArgumentParser(description="Discover and resolve Hermes profiles for Jarvis tasks")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="List local Hermes profiles and descriptions")
    rs = sub.add_parser("resolve", help="Resolve best Hermes profile for a task")
    rs.add_argument("--explicit")
    rs.add_argument("--role")
    rs.add_argument("--title", default="")
    rs.add_argument("--body", default="")
    rs.add_argument("--repo")
    args = p.parse_args()

    if args.cmd == "list":
        print(json.dumps(list_local_profiles(), indent=2))
        return 0
    chosen = resolve_profile_for_task(
        explicit_profile=args.explicit,
        role_hint=args.role,
        title=args.title,
        body=args.body,
        repo=args.repo,
    )
    print(json.dumps({
        "profile": chosen,
        "context_preview": load_profile_context(chosen, repo=args.repo, max_chars=800),
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(_cli_main())
