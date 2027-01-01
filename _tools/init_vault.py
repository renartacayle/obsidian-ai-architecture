#!/usr/bin/env python3
"""1-command bootstrapper to customize this starter vault for your own projects."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
import yaml

VAULT = Path(os.environ.get("VAULT_DIR", Path(__file__).resolve().parent.parent)).resolve()
PROJECTS_DIR = VAULT / "10_PROJECTS"
DASHBOARD_PATH = VAULT / "Dashboard MOC.md"
VALIDATOR_PATH = VAULT / "_tools" / "validate_and_index.py"
CONFIG_PATH = VAULT / "_tools" / "vault_config.json"


def slugify(raw: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "-", raw.strip().lower()).strip("-_")
    return s


def titleize(slug: str) -> str:
    return " ".join(part.capitalize() for part in re.split(r"[-_]+", slug) if part)


def scaffold_project(slug: str, today: str) -> tuple[bool, str]:
    proj_dir = PROJECTS_DIR / slug
    arch_dir = proj_dir / "architecture"
    map_path = proj_dir / "00_MAP.md"
    arch_path = arch_dir / "overview.md"
    if map_path.exists():
        return False, f"Skipped existing project: {slug}"

    arch_dir.mkdir(parents=True, exist_ok=True)
    title = titleize(slug)

    map_fm = {
        "id": f"{slug}-map",
        "type": "domain-map",
        "domain": "projects",
        "status": "active",
        "summary": f"End-to-end flow map, hard invariants, and component index for {title}.",
        "updated": today,
        "source_of_truth": f"./services/{slug}",
        "depends_on": [f"10_PROJECTS/{slug}/architecture/overview.md"],
        "used_by": ["Dashboard MOC.md"],
        "tags": ["projects", "domain-map", slug],
    }
    map_body = (
        f"# {title} — Domain Map (`How It Works`)\n\n"
        "## 1. End-to-End Flow (`Source → Sink`)\n\n"
        "```text\nInput / Trigger\n    ↓\nValidation / Gate\n    ↓\nCore Process\n    ↓\nState / Output\n```\n\n"
        "## 2. Hard Invariants\n"
        f"- Verify live implementation details against `./services/{slug}` before changing behavior.\n\n"
        "## 3. Domain Component Index (Auto-Generated)\n\n"
        "<!-- AUTO_INDEX_START -->\n"
        "<!-- AUTO_INDEX_END -->\n\n"
        "## 4. Cross-Vault Navigation\n"
        "- *indexed on landing dashboard*: [[Dashboard MOC|Dashboard MOC]]\n"
    )
    map_path.write_text(
        f"---\n{yaml.safe_dump(map_fm, allow_unicode=True, sort_keys=False, width=1000).strip()}\n---\n\n{map_body}",
        encoding="utf-8",
    )

    arch_fm = {
        "id": f"{slug}-architecture-overview",
        "type": "architecture",
        "domain": "projects",
        "status": "active",
        "summary": f"Starter architecture overview for {title}: mechanism, contracts, failure modes, and links.",
        "updated": today,
        "source_of_truth": f"./services/{slug}",
        "depends_on": [f"10_PROJECTS/{slug}/00_MAP.md"],
        "used_by": [],
        "tags": ["projects", "architecture", slug],
    }
    arch_body = (
        f"# {title} — Architecture Overview\n\n"
        "## 1. How It Works\n"
        "Document the concrete execution path from trigger to output.\n\n"
        "## 2. Input / Output Contracts & State Ownership\n"
        "- **Input:** TBD\n"
        "- **Output:** TBD\n"
        "- **State Owner:** TBD\n\n"
        "## 3. Failure Modes & Mitigations\n"
        "- Document key edge cases and recovery rules.\n\n"
        "## 4. Typed Relationships\n"
        f"- *routed by*: [[10_PROJECTS/{slug}/00_MAP|{title} Domain Map]]\n"
    )
    arch_path.write_text(
        f"---\n{yaml.safe_dump(arch_fm, allow_unicode=True, sort_keys=False, width=1000).strip()}\n---\n\n{arch_body}",
        encoding="utf-8",
    )
    return True, f"Created project: 10_PROJECTS/{slug}/ (00_MAP.md + architecture/overview.md)"


def update_dashboard(new_slugs: list[str], remove_example: bool) -> None:
    if not DASHBOARD_PATH.exists():
        return
    text = DASHBOARD_PATH.read_text(encoding="utf-8", errors="replace")
    if not (text.startswith("---\n") or text.startswith("---\r\n")):
        return
    m = re.search(r"\r?\n---\s*(\r?\n|$)", text[4:])
    if not m:
        return
    fm = yaml.safe_load(text[4:4 + m.start()]) or {}
    body = text[4 + m.end():]

    deps = [str(d) for d in (fm.get("depends_on") or [])]
    if remove_example:
        deps = [d for d in deps if not d.startswith("10_PROJECTS/example-service/")]
        body = re.sub(r"^- \[\[10_PROJECTS/example-service/[^\]]+\]\]\n?", "", body, flags=re.M)

    for slug in new_slugs:
        rel_map = f"10_PROJECTS/{slug}/00_MAP.md"
        if rel_map not in deps:
            deps.append(rel_map)
        link_line = f"- [[10_PROJECTS/{slug}/00_MAP|{titleize(slug)} — Domain Map]]"
        if f"[[10_PROJECTS/{slug}/00_MAP|" not in body:
            anchor = "## Curated Entry Points\n\n"
            if anchor in body:
                body = body.replace(anchor, anchor + link_line + "\n", 1)
            else:
                body = link_line + "\n" + body

    fm["depends_on"] = deps
    fm["updated"] = datetime.now().strftime("%Y-%m-%d")
    fm_yaml = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=1000).strip()
    DASHBOARD_PATH.write_text(f"---\n{fm_yaml}\n---\n\n{body.lstrip()}", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Bootstrap custom projects in the 3-layer Obsidian vault")
    parser.add_argument("--projects", default="", help="Comma-separated project slugs (e.g. my-api,ml-pipeline)")
    parser.add_argument("--remove-example", action="store_true", help="Remove 10_PROJECTS/example-service/")
    parser.add_argument("--yes", action="store_true", help="Non-interactive mode")
    args = parser.parse_args()

    raw_projects = args.projects.strip()
    remove_example = args.remove_example
    if not raw_projects and not remove_example and not args.yes and sys.stdin.isatty():
        raw_projects = input("Enter comma-separated project slugs (e.g. my-api,web-app): ").strip()
        ans = input("Remove 10_PROJECTS/example-service/? [y/N]: ").strip().lower()
        remove_example = ans in ("y", "yes")

    slugs = []
    for part in raw_projects.split(","):
        if part.strip():
            s = slugify(part)
            if s and s not in slugs:
                slugs.append(s)

    if not slugs and not remove_example:
        print("Nothing to change. Pass --projects slug1,slug2 and/or --remove-example.")
        return 0

    if not CONFIG_PATH.exists():
        print(f"ERROR: Missing config at {CONFIG_PATH}", file=sys.stderr)
        return 1

    today = datetime.now().strftime("%Y-%m-%d")
    PROJECTS_DIR.mkdir(parents=True, exist_ok=True)

    if remove_example:
        ex_dir = PROJECTS_DIR / "example-service"
        if ex_dir.exists():
            shutil.rmtree(ex_dir)
            print("Removed 10_PROJECTS/example-service/")

    for slug in slugs:
        _, msg = scaffold_project(slug, today)
        print(msg)

    update_dashboard(slugs, remove_example=remove_example)

    env = dict(os.environ)
    env["VAULT_DIR"] = str(VAULT)
    subprocess.run([sys.executable, str(VALIDATOR_PATH), "--rebuild"], check=True, env=env)
    subprocess.run([sys.executable, str(VALIDATOR_PATH)], check=True, env=env)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
