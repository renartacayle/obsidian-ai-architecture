#!/usr/bin/env python3
"""Distillation queue manager (90_INBOX + promote-tagged chats -> Layer 1)."""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
import yaml

VAULT = Path(os.environ.get("VAULT_DIR", Path(__file__).resolve().parent.parent)).resolve()
CONFIG_PATH = VAULT / "_tools" / "vault_config.json"
INBOX_DIR = VAULT / "90_INBOX"
QUEUE_FILE = INBOX_DIR / "00_DISTILL_QUEUE.md"
RAW_DIR = VAULT / "95_RAW_CONVERSATIONS"
RAW_INDEX = RAW_DIR / "00_CONVERSATIONS_INDEX.md"
ARCHIVE_DIR = VAULT / "99_ARCHIVE" / "distilled_inbox"


def load_layer1_dirs() -> tuple[str, ...]:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        return tuple(json.load(f)["layer1_dirs"])


def parse_note(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    if not (text.startswith("---\n") or text.startswith("---\r\n")):
        return {}, text
    m = re.search(r"\r?\n---\s*(\r?\n|$)", text[4:])
    if not m:
        return {}, text
    try:
        fm = yaml.safe_load(text[4:4 + m.start()]) or {}
        if not isinstance(fm, dict):
            fm = {}
    except Exception:
        fm = {}
    return fm, text[4 + m.end():]


def extract_title(fm: dict, body: str, fallback: str) -> str:
    if fm.get("summary"):
        return str(fm["summary"]).strip()[:100]
    for ln in body.splitlines():
        s = ln.strip()
        if s.startswith("# "):
            return s[2:].strip()[:100]
    return fallback


def scan_queue() -> list[dict]:
    items: list[dict] = []
    if INBOX_DIR.exists():
        for p in sorted(INBOX_DIR.glob("*.md")):
            if p.name == QUEUE_FILE.name:
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
            fm, body = parse_note(p)
            items.append({
                "rel": str(p.relative_to(VAULT)),
                "kind": "inbox",
                "target_domain": str(fm.get("target_domain") or fm.get("domain") or "meta"),
                "lines": len(text.splitlines()),
                "kb": round(p.stat().st_size / 1024, 1),
                "preview": extract_title(fm, body, p.stem),
                "updated": str(fm.get("updated") or datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d")),
            })
    if RAW_DIR.exists():
        for p in sorted(RAW_DIR.glob("*.md")):
            if p.name == RAW_INDEX.name or p.name == "README.md":
                continue
            fm, body = parse_note(p)
            tags = [str(t).lower() for t in (fm.get("tags") or [])]
            if "promote" in tags and "promoted" not in tags:
                text = p.read_text(encoding="utf-8", errors="replace")
                items.append({
                    "rel": str(p.relative_to(VAULT)),
                    "kind": "promoted-chat",
                    "target_domain": str(fm.get("category") or "general"),
                    "lines": len(text.splitlines()),
                    "kb": round(p.stat().st_size / 1024, 1),
                    "preview": extract_title(fm, body, p.stem),
                    "updated": str(fm.get("updated") or fm.get("date") or "unknown"),
                })
    return items


def esc(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ").strip()


def cmd_list() -> int:
    items = scan_queue()
    inbox_items = [i for i in items if i["kind"] == "inbox"]
    chat_items = [i for i in items if i["kind"] == "promoted-chat"]
    now_date = datetime.now().strftime("%Y-%m-%d")

    fm = yaml.safe_dump(
        {
            "id": "distill-queue-index",
            "type": "inbox",
            "domain": "meta",
            "status": "active",
            "summary": "Auto-generated queue of 90_INBOX notes and promote-tagged chats awaiting distillation into Layer 1.",
            "updated": now_date,
            "tags": ["inbox", "distill-queue"],
        },
        allow_unicode=True,
        sort_keys=False,
        width=1000,
    ).strip()

    lines = [
        f"---\n{fm}\n---",
        "",
        "# Distillation Queue (`90_INBOX` & Promoted Chats → Layer 1)",
        "",
        f"- **Updated:** `{now_date}`",
        f"- **Queued Total:** `{len(items)}` (`inbox`: `{len(inbox_items)}`, `promoted-chat`: `{len(chat_items)}`)",
        "",
        "## Workflow",
        "1. Generate a token-budgeted context packet: `python3 _tools/distill_queue.py bundle --domain <domain>`",
        "2. Create or update canonical Layer-1 notes using templates from `80_TEMPLATES/`.",
        "3. Archive processed items: `python3 _tools/distill_queue.py mark-done <source_rel_path> --into <canonical_rel_path>`",
        "",
        "## Queued Items",
        "",
    ]

    if not items:
        lines.append("*(Queue empty — no unprocessed notes in `90_INBOX/` or `promote`-tagged chats in `95_RAW_CONVERSATIONS/`.)*")
    else:
        lines.extend([
            "| Path | Kind | Target Domain | Lines | KB | Summary / Title | `updated` |",
            "| :--- | :---: | :---: | :---: | :---: | :--- | :---: |",
        ])
        for it in items:
            lines.append(
                f"| `{it['rel']}` | `{it['kind']}` | `{it['target_domain']}` | {it['lines']} | {it['kb']} | {esc(it['preview'])} | `{it['updated']}` |"
            )

    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    QUEUE_FILE.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"[DISTILL-QUEUE] total={len(items)} inbox={len(inbox_items)} promoted_chat={len(chat_items)} -> {QUEUE_FILE.relative_to(VAULT)}")
    return 0


def cmd_bundle(domain: str | None, max_chars: int) -> int:
    layer1_dirs = load_layer1_dirs()
    chunks: list[str] = []
    used = 0

    def add(section: str) -> bool:
        nonlocal used
        if used + len(section) > max_chars:
            remaining = max_chars - used
            if remaining > 200:
                chunks.append(section[:remaining] + "\n\n[... bundle truncated at --max-chars ...]\n")
                used = max_chars
            return False
        chunks.append(section)
        used += len(section)
        return True

    sys_map = VAULT / "00_SYSTEM_MAP.md"
    if sys_map.exists():
        txt = sys_map.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"<!-- AUTO_SYSTEM_MAP_START -->([\s\S]*?)<!-- AUTO_SYSTEM_MAP_END -->", txt)
        if m:
            add("## Active Domains (`00_SYSTEM_MAP.md`)\n" + m.group(1).strip() + "\n\n")

    summary_lines = [f"## Existing Active Layer-1 Notes (domain={domain or 'all'})\n"]
    for top in layer1_dirs:
        dp = VAULT / top
        if not dp.exists():
            continue
        for p in sorted(dp.rglob("*.md")):
            fm, _ = parse_note(p)
            if fm.get("status") != "active":
                continue
            if domain and str(fm.get("domain") or "").lower() != domain.lower():
                continue
            rel = p.relative_to(VAULT)
            summary_lines.append(
                f"- `{rel}` | id=`{fm.get('id')}` | type=`{fm.get('type')}` | updated=`{fm.get('updated')}` — {fm.get('summary', '')}"
            )
    add("\n".join(summary_lines) + "\n\n")

    items = scan_queue()
    if domain:
        filtered = [i for i in items if i["target_domain"].lower() in (domain.lower(), "meta", "general")]
        if filtered:
            items = filtered

    add(f"## Queued Items ({len(items)})\n\n")
    for it in items:
        p = VAULT / it["rel"]
        content = p.read_text(encoding="utf-8", errors="replace").strip()
        if not add(f"### [{it['kind']}] `{it['rel']}` ({it['kb']} KB)\n\n{content}\n\n---\n\n"):
            break

    print("".join(chunks).rstrip())
    return 0


def cmd_mark_done(src_rel: str, into_rel: str) -> int:
    layer1_dirs = load_layer1_dirs()
    src = (VAULT / src_rel).resolve()
    dst_canonical = (VAULT / into_rel).resolve()
    try:
        src_r = src.relative_to(VAULT)
        into_r = dst_canonical.relative_to(VAULT)
    except ValueError:
        print("ERROR: paths must stay inside the vault directory", file=sys.stderr)
        return 1

    if not src.is_file():
        print(f"ERROR: source file not found: {src_r}", file=sys.stderr)
        return 1
    if not dst_canonical.is_file() or not str(into_r).startswith(layer1_dirs):
        print(f"ERROR: --into target must be an existing Layer-1 file: {into_r}", file=sys.stderr)
        return 1

    fm, body = parse_note(src)
    today = datetime.now().strftime("%Y-%m-%d")

    if str(src_r).startswith("90_INBOX/") and src.name != QUEUE_FILE.name:
        fm["status"] = "archived"
        fm["distilled_into"] = str(into_r)
        fm["updated"] = today
        fm_yaml = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=1000).strip()
        ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
        out_path = ARCHIVE_DIR / src.name
        out_path.write_text(f"---\n{fm_yaml}\n---\n\n{body.lstrip()}", encoding="utf-8")
        src.unlink()
        print(f"[MARK-DONE] Moved {src_r} -> {out_path.relative_to(VAULT)} (distilled_into={into_r})")
    elif str(src_r).startswith("95_RAW_CONVERSATIONS/") and src.name not in (RAW_INDEX.name, "README.md"):
        tags = [str(t) for t in (fm.get("tags") or [])]
        new_tags = [t for t in tags if t.lower() != "promote"]
        if "promoted" not in [t.lower() for t in new_tags]:
            new_tags.append("promoted")
        fm["tags"] = new_tags
        fm["distilled_into"] = str(into_r)
        fm["updated"] = today
        fm_yaml = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=1000).strip()
        src.write_text(f"---\n{fm_yaml}\n---\n\n{body.lstrip()}", encoding="utf-8")
        print(f"[MARK-DONE] Updated tags on {src_r}: promote -> promoted (distilled_into={into_r})")
    else:
        print(f"ERROR: source must be inside 90_INBOX/ or 95_RAW_CONVERSATIONS/: {src_r}", file=sys.stderr)
        return 1

    cmd_list()
    subprocess.run([sys.executable, str(VAULT / "_tools" / "validate_and_index.py"), "--rebuild"], check=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Inbox & promoted-chat distillation queue manager")
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("list", help="Scan queue and write 90_INBOX/00_DISTILL_QUEUE.md")

    p_bundle = sub.add_parser("bundle", help="Print token-budgeted distillation packet")
    p_bundle.add_argument("--domain", default=None, help="Filter active Layer-1 notes by domain")
    p_bundle.add_argument("--max-chars", type=int, default=24000, help="Maximum packet character budget")

    p_done = sub.add_parser("mark-done", help="Mark source item distilled into a canonical Layer-1 note")
    p_done.add_argument("source", help="Vault-relative source path in 90_INBOX/ or 95_RAW_CONVERSATIONS/")
    p_done.add_argument("--into", required=True, help="Vault-relative target canonical Layer-1 path")

    args = parser.parse_args()
    if args.cmd in (None, "list"):
        return cmd_list()
    if args.cmd == "bundle":
        return cmd_bundle(args.domain, args.max_chars)
    if args.cmd == "mark-done":
        return cmd_mark_done(args.source, args.into)
    parser.error(f"Unknown command: {args.cmd}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
