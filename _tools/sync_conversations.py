#!/usr/bin/env python3
"""Filtered, bloat-guarded JSONL chat transcript sync -> 95_RAW_CONVERSATIONS (+ Git recovery)."""
import argparse
import json
import os
import re
import subprocess
from collections import Counter
from datetime import datetime
from pathlib import Path
import yaml

VAULT_DIR = Path(os.environ.get("VAULT_DIR", Path(__file__).resolve().parent.parent)).resolve()
CONFIG_PATH = VAULT_DIR / "_tools" / "vault_config.json"
TRANSCRIPTS_DIR = Path(os.environ.get("CHAT_TRANSCRIPTS_DIR", Path.home() / ".gemini" / "antigravity" / "brain"))
OUT_DIR = VAULT_DIR / "95_RAW_CONVERSATIONS"
INDEX_PATH = OUT_DIR / "00_CONVERSATIONS_INDEX.md"
STATE_PATH = VAULT_DIR / "_tools" / ".sync_state.json"

MARKER_START = "<!-- AUTO_SYNC_START -->"
MARKER_END = "<!-- AUTO_SYNC_END -->"

SKIP_PREFIXES = (
    "the user has invoked the council",
    "the user invoked the council",
    "the user invoked council",
    "the user is asking",
    "the user states",
    "user_settings_change",
    "edit the file ",
    "you are ",
    "[plan review",
    "<system_message>",
    "system:",
    "trajectory id ",
    "task:",
    "task enhance ",
    "task modify ",
    "task rewrite ",
    "search the web ",
)

SKIP_SUBSTRINGS = (
    "the user has invoked the council",
    "the user invoked the council",
    "the user invoked council",
    "[plan review",
)


def load_limits() -> dict:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def clean_content(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<USER_REQUEST>\s*", "", text)
    text = re.sub(r"\s*</USER_REQUEST>", "", text)
    text = re.sub(r"<ADDITIONAL_METADATA>[\s\S]*?</ADDITIONAL_METADATA>", "", text)
    text = re.sub(r"<USER_SETTINGS_CHANGE>[\s\S]*?</USER_SETTINGS_CHANGE>", "", text)
    text = re.sub(r"<CONTEXT_SUMMARY>[\s\S]*?</CONTEXT_SUMMARY>", "", text)
    return text.strip()


def sanitize_title(text: str) -> str:
    text = clean_content(text)
    text = re.sub(r"<[^>]+>", "", text)
    first_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
    clean = re.sub(r'[/\\:*?"<>|\[\]#|^`]', "", first_line)
    clean = re.sub(r"\s+", " ", clean).strip(" .-_")
    return clean[:60].strip()


def is_noise_prompt(first_user_raw: str) -> bool:
    first_check = clean_content(first_user_raw).lower()
    raw_check = first_user_raw.lower()
    if any(first_check.startswith(p) for p in SKIP_PREFIXES):
        return True
    if any(p in raw_check[:160] for p in SKIP_SUBSTRINGS):
        return True
    return False


def truncate_turn(text: str, source_ref: str, cfg: dict) -> tuple[str, bool]:
    max_lines = int(cfg["max_turn_lines"])
    max_bytes = int(cfg["max_turn_bytes"])
    keep_head = int(cfg["keep_head_lines"])
    keep_tail = int(cfg["keep_tail_lines"])
    lines = text.splitlines()
    if len(lines) > max_lines:
        dropped = len(lines) - keep_head - keep_tail
        if dropped > 0:
            head = "\n".join(lines[:keep_head])
            tail = "\n".join(lines[-keep_tail:])
            marker = f"\n\n[... truncated {dropped} lines; see source at {source_ref} ...]\n\n"
            return head + marker + tail, True
    raw_bytes = text.encode("utf-8", errors="ignore")
    if len(raw_bytes) > max_bytes:
        marker = f"\n\n[... truncated verbose single-line output ({len(raw_bytes):,} bytes); see source at {source_ref} ...]\n\n"
        return text[:8000] + marker + text[-2000:], True
    return text, False


def detect_category(first_user: str, turns: list[dict]) -> tuple[str, list[str]]:
    preview = (first_user + " " + " ".join(t["content"][:200] for t in turns[:3])).lower()
    if any(k in preview for k in ("architecture", "api", "database", "deploy", "backend", "frontend")):
        return "engineering", ["conversation", "engineering"]
    if any(k in preview for k in ("research", "paper", "benchmark", "eval", "dataset", "model")):
        return "research", ["conversation", "research"]
    return "general", ["conversation"]


def parse_frontmatter(text: str) -> tuple[dict, str]:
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


def read_preserved(filepath: Path) -> tuple[list[str], str | None]:
    if not filepath.exists():
        return [], None
    fm, _ = parse_frontmatter(filepath.read_text(encoding="utf-8", errors="replace"))
    tags = [str(t) for t in (fm.get("tags") or []) if str(t).lower() in ("promote", "promoted", "archived-git")]
    distilled = str(fm["distilled_into"]) if fm.get("distilled_into") else None
    return tags, distilled


def render_conversation_md(
    conv_id: str,
    title_clean: str,
    date_str: str,
    start_time: str,
    end_time: str,
    category: str,
    tags: list[str],
    turns: list[dict],
    source_ref: str,
    stats: Counter,
    cfg: dict,
    extra_fm: dict | None = None,
) -> str:
    body_parts = [
        f"# {title_clean}",
        "",
        "> [!INFO] **Conversation Metadata (Isolated Layer 2)**",
        f"> - **ID:** `{conv_id}`",
        f"> - **Window:** `{start_time}` to `{end_time}`",
        f"> - **Category:** `{category}` | **Turns:** `{len(turns)}`",
        f"> - **Source:** `{source_ref}`",
        "> - **Index:** [[95_RAW_CONVERSATIONS/00_CONVERSATIONS_INDEX|Raw Conversations Index]]",
        "",
        "## Transcript",
        "",
    ]

    rendered_turns: list[str] = []
    for t in turns:
        t_text, was_trunc = truncate_turn(t["content"], source_ref, cfg)
        if was_trunc:
            stats["truncated_turns"] += 1
        role_label = "User" if t["role"] == "User" else "Assistant"
        t_time = f" *({str(t['time'])[:19]})*" if t.get("time") else ""
        rendered_turns.append(f"### {role_label}{t_time}\n\n{t_text}\n\n---")

    max_file_bytes = int(cfg["max_file_body_bytes"])
    keep_head_turns = int(cfg["keep_head_turns"])
    keep_tail_turns = int(cfg["keep_tail_turns"])
    joined_bytes = sum(len(b.encode("utf-8", errors="ignore")) for b in rendered_turns)
    if joined_bytes > max_file_bytes and len(rendered_turns) > 2:
        head_blocks: list[str] = []
        tail_blocks: list[str] = []
        head_budget = int(max_file_bytes * 0.6)
        tail_budget = int(max_file_bytes * 0.35)
        h_used = 0
        for blk in rendered_turns[:keep_head_turns]:
            bsz = len(blk.encode("utf-8", errors="ignore"))
            if head_blocks and h_used + bsz > head_budget:
                break
            head_blocks.append(blk)
            h_used += bsz
        t_used = 0
        for blk in reversed(rendered_turns[len(head_blocks):][-keep_tail_turns:]):
            bsz = len(blk.encode("utf-8", errors="ignore"))
            if tail_blocks and t_used + bsz > tail_budget:
                break
            tail_blocks.append(blk)
            t_used += bsz
        tail_blocks.reverse()
        omitted = len(rendered_turns) - len(head_blocks) - len(tail_blocks)
        if omitted > 0:
            notice = (
                f"> [!WARNING] **Transcript Summarized (Bloat Guard)**\n"
                f"> `{omitted}` middle turns omitted to stay compact (`{joined_bytes:,}` original bytes).\n"
                f"> See full transcript at `{source_ref}`.\n\n---"
            )
            rendered_turns = head_blocks + [notice] + tail_blocks
            stats["truncated_files"] += 1

    for blk in rendered_turns:
        body_parts.append(blk)
        body_parts.append("")

    fm: dict = {
        "id": f"conv-{conv_id[:8]}",
        "type": "conversation",
        "domain": "raw",
        "status": "archived",
        "conversation_id": conv_id,
        "date": date_str,
        "start_time": start_time or "",
        "end_time": end_time or "",
        "total_turns": len(turns),
        "category": category,
        "updated": (end_time or start_time or datetime.now().isoformat())[:10],
        "source_of_truth": source_ref,
        "tags": tags,
    }
    if extra_fm:
        fm.update(extra_fm)
    fm_yaml = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=1000).strip()
    return f"---\n{fm_yaml}\n---\n\n" + "\n".join(body_parts).rstrip() + "\n"


def update_index(index_items: list[dict], stats: Counter, dry_run: bool) -> None:
    by_cat: dict[str, list[dict]] = {}
    for it in index_items:
        by_cat.setdefault(it["category"], []).append(it)

    n_git = sum(1 for it in index_items if it.get("archived_git"))
    lines = [
        f"- **Last Synced:** `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`",
        f"- **Total Filtered Conversations:** `{len(index_items)}` (live: `{len(index_items) - n_git}`, git-archived: `{n_git}`)",
        f"- **Skipped (Noise Filter):** `{stats['skipped_total']}` "
        f"(subagent/council: `{stats['skip_subagent']}`, <2 turns: `{stats['skip_short']}`, empty: `{stats['skip_empty']}`)",
        f"- **Bloat Guard:** `{stats['truncated_turns']}` turn(s) truncated, `{stats['truncated_files']}` file(s) summarized",
        "",
        "## Clusters",
        "",
    ]
    for cat in sorted(by_cat):
        items = sorted(by_cat[cat], key=lambda x: (x["date"], x["filename"]), reverse=True)
        lines.append(f"### `{cat}` ({len(items)})")
        for it in items[:25]:
            badges = []
            if it.get("archived_git"):
                badges.append("`[archived-git]`")
            if it.get("promote"):
                badges.append("`[promote]`")
            badge_str = (" " + " ".join(badges)) if badges else ""
            lines.append(
                f"- [[95_RAW_CONVERSATIONS/{it['filename'][:-3]}|{it['date']} — {it['title']}]] (`{it['turns']} turns`){badge_str}"
            )
        if len(items) > 25:
            lines.append(f"- *...and {len(items) - 25} more conversations in this directory.*")
        lines.append("")

    block = f"{MARKER_START}\n" + "\n".join(lines).rstrip() + f"\n{MARKER_END}"
    fm = yaml.safe_dump(
        {
            "id": "raw-conversations-index",
            "type": "conversation",
            "domain": "raw",
            "status": "archived",
            "summary": "Auto-generated index of filtered, bloat-guarded conversation transcripts isolated in Layer 2.",
            "updated": datetime.now().strftime("%Y-%m-%d"),
            "tags": ["raw", "conversations", "index"],
        },
        allow_unicode=True,
        sort_keys=False,
        width=1000,
    ).strip()
    header = (
        f"---\n{fm}\n---\n\n"
        "# Raw Conversations Index (Isolated Layer 2)\n\n"
        "> Excluded from default AI reads. Add `promote` to a file's YAML `tags` list and run `python3 _tools/distill_queue.py list` to queue it for Layer-1 distillation.\n\n"
    )
    if INDEX_PATH.exists():
        existing = INDEX_PATH.read_text(encoding="utf-8", errors="replace")
        after = existing.split(MARKER_END, 1)[1] if MARKER_START in existing and MARKER_END in existing else "\n"
        new_content = header + block + after
    else:
        new_content = header + block + "\n"

    if not dry_run:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        INDEX_PATH.write_text(new_content, encoding="utf-8")


def parse_legacy_md_turns(body: str) -> list[dict]:
    header_rx = re.compile(
        r"^###\s+(?:(?:👤|🤖)\s*)?\*\*(User|Antigravity Assistant|Assistant)\*\*(?:\s*\*\(([^)]*)\)\*)?\s*$",
        re.M,
    )
    matches = list(header_rx.finditer(body))
    turns: list[dict] = []
    for idx, m in enumerate(matches):
        role = "User" if m.group(1) == "User" else "Assistant"
        t_time = (m.group(2) or "").strip()
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(body)
        chunk = re.sub(r"\n?---\s*$", "", body[start:end].strip()).strip()
        if chunk:
            turns.append({"role": role, "content": chunk, "time": t_time})
    return turns


def collect_existing_git_archived(live_ids: set[str]) -> list[dict]:
    items: list[dict] = []
    if not OUT_DIR.exists():
        return items
    for p in sorted(OUT_DIR.glob("*.md")):
        if p.name in (INDEX_PATH.name, "README.md"):
            continue
        fm, _ = parse_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
        if not fm.get("archived_from_git"):
            continue
        cid = str(fm.get("conversation_id") or "")
        if cid and cid in live_ids:
            continue
        tags = [str(t).lower() for t in (fm.get("tags") or [])]
        raw_title = re.sub(r"^\d{4}-\d{2}-\d{2}\s*-\s*", "", p.stem)
        raw_title = re.sub(r"\s*\([0-9a-f]{6}\)$", "", raw_title)
        items.append({
            "filename": p.name,
            "title": raw_title,
            "date": str(fm.get("date") or "unknown-date"),
            "category": str(fm.get("category") or "general"),
            "turns": int(fm.get("total_turns") or 0),
            "promote": "promote" in tags and "promoted" not in tags,
            "archived_git": True,
        })
    return items


def recover_from_git(commit_sha: str, dry_run: bool, cfg: dict) -> int:
    live_ids = {d.name for d in TRANSCRIPTS_DIR.iterdir() if d.is_dir()} if TRANSCRIPTS_DIR.exists() else set()
    tree_out = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", commit_sha, "Conversations/"],
        cwd=VAULT_DIR,
        text=True,
    )
    stats = Counter()
    if not dry_run:
        OUT_DIR.mkdir(parents=True, exist_ok=True)

    for rel in sorted(tree_out.splitlines()):
        if not rel.endswith(".md"):
            continue
        raw_md = subprocess.check_output(["git", "show", f"{commit_sha}:{rel}"], cwd=VAULT_DIR, text=True, errors="replace")
        fm_old, body_old = parse_frontmatter(raw_md)
        cid = str(fm_old.get("conversation_id") or "").strip()
        if not cid or cid in live_ids:
            stats["skip_present_in_brain"] += 1
            continue
        stats["historical_candidates"] += 1

        turns = []
        for t in parse_legacy_md_turns(body_old):
            c = clean_content(t["content"])
            if c:
                turns.append({**t, "content": c})
        first_user_raw = next((t["content"] for t in turns if t["role"] == "User"), "")
        if not first_user_raw:
            stem_guess = re.sub(r"^\d{4}-\d{2}-\d{2}\s*-\s*", "", Path(rel).stem)
            first_user_raw = re.sub(r"\s*\([0-9a-f]{6}\)$", "", stem_guess)
        if is_noise_prompt(first_user_raw):
            stats["skip_subagent"] += 1
            stats["skipped_total"] += 1
            continue
        if len(turns) < 2:
            stats["skip_short"] += 1
            stats["skipped_total"] += 1
            continue
        title_clean = sanitize_title(first_user_raw)
        if len(title_clean) < 3 or title_clean.lower() in {"untitled", "untitled_conversation", "user_settings_change"}:
            stats["skip_empty"] += 1
            stats["skipped_total"] += 1
            continue

        date_str = str(fm_old.get("date") or "unknown-date")[:10]
        category, tags = detect_category(first_user_raw, turns)
        tags.append("archived-git")
        filename = f"{date_str} - {title_clean} ({cid[:6]}).md"
        filepath = OUT_DIR / filename
        preserved, distilled = read_preserved(filepath)
        for pt in preserved:
            if pt not in tags:
                tags.append(pt)
        extra_fm: dict = {"archived_from_git": commit_sha}
        if distilled:
            extra_fm["distilled_into"] = distilled

        content_out = render_conversation_md(
            conv_id=cid,
            title_clean=title_clean,
            date_str=date_str,
            start_time=str(fm_old.get("start_time") or ""),
            end_time=str(fm_old.get("end_time") or ""),
            category=category,
            tags=tags,
            turns=turns,
            source_ref=f"git:{commit_sha}:{rel}",
            stats=stats,
            cfg=cfg,
            extra_fm=extra_fm,
        )
        if not dry_run:
            filepath.write_text(content_out, encoding="utf-8")
        stats["recovered"] += 1

    print(
        f"[{'RECOVER-DRY-RUN' if dry_run else 'RECOVER'}] commit={commit_sha} "
        f"historical_candidates={stats['historical_candidates']} recovered={stats['recovered']} "
        f"skipped_total={stats['skipped_total']} (subagent/council={stats['skip_subagent']}, "
        f"short={stats['skip_short']}, empty={stats['skip_empty']}) "
        f"truncated_turns={stats['truncated_turns']} truncated_files={stats['truncated_files']}"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Filtered JSONL chat transcript sync & Git archive recovery")
    parser.add_argument("--dry-run", action="store_true", help="Report actions without writing files")
    parser.add_argument("--recover-git", metavar="COMMIT", help="Recover filtered historical chats from a Git commit")
    args = parser.parse_args()

    cfg = load_limits()
    if args.recover_git:
        return recover_from_git(args.recover_git, dry_run=args.dry_run, cfg=cfg)

    if not TRANSCRIPTS_DIR.exists():
        print(f"[SKIP] Transcripts directory not found: {TRANSCRIPTS_DIR}")
        return 0

    state = {}
    if STATE_PATH.exists():
        try:
            state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            state = {}

    stats = Counter()
    index_items: list[dict] = []
    new_state = {}
    conv_dirs = sorted(d for d in TRANSCRIPTS_DIR.iterdir() if d.is_dir())
    live_ids = {d.name for d in conv_dirs}

    if not args.dry_run:
        OUT_DIR.mkdir(parents=True, exist_ok=True)

    for conv_dir in conv_dirs:
        conv_id = conv_dir.name
        t_path = conv_dir / ".system_generated" / "logs" / "transcript.jsonl"
        if not t_path.exists():
            stats["skip_no_transcript"] += 1
            continue

        turns = []
        first_user_raw = ""
        start_time = None
        end_time = None

        with t_path.open("r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                typ = obj.get("type")
                created_at = obj.get("created_at")
                if created_at and not start_time:
                    start_time = created_at
                if created_at:
                    end_time = created_at
                if typ == "USER_INPUT":
                    raw = obj.get("content", "")
                    if not first_user_raw and raw.strip():
                        first_user_raw = raw.strip()
                    cleaned = clean_content(raw)
                    if cleaned:
                        turns.append({"role": "User", "content": cleaned, "time": created_at})
                elif typ == "PLANNER_RESPONSE":
                    content = (obj.get("content") or "").strip()
                    if content:
                        turns.append({"role": "Assistant", "content": content, "time": created_at})

        if is_noise_prompt(first_user_raw):
            stats["skip_subagent"] += 1
            stats["skipped_total"] += 1
            continue
        if len(turns) < 2:
            stats["skip_short"] += 1
            stats["skipped_total"] += 1
            continue
        title_clean = sanitize_title(first_user_raw)
        if len(title_clean) < 3 or title_clean.lower() in {"untitled", "untitled_conversation", "user_settings_change"}:
            stats["skip_empty"] += 1
            stats["skipped_total"] += 1
            continue

        date_str = start_time[:10] if start_time else "unknown-date"
        category, tags = detect_category(first_user_raw, turns)
        filename = f"{date_str} - {title_clean} ({conv_id[:6]}).md"
        filepath = OUT_DIR / filename

        old_entry = state.get(conv_id, {})
        old_filename = old_entry.get("filename") if isinstance(old_entry, dict) else None
        preserved, distilled = read_preserved(filepath)
        if not preserved and not distilled and old_filename:
            preserved, distilled = read_preserved(OUT_DIR / old_filename)
        for pt in preserved:
            if pt not in tags and pt != "archived-git":
                tags.append(pt)
        extra_fm = {"distilled_into": distilled} if distilled else None

        content_out = render_conversation_md(
            conv_id=conv_id,
            title_clean=title_clean,
            date_str=date_str,
            start_time=start_time or "",
            end_time=end_time or "",
            category=category,
            tags=tags,
            turns=turns,
            source_ref=str(t_path),
            stats=stats,
            cfg=cfg,
            extra_fm=extra_fm,
        )

        if not args.dry_run:
            if old_filename and old_filename != filename:
                stale = OUT_DIR / old_filename
                if stale.exists():
                    stale.unlink()
                    stats["pruned_renamed"] += 1
            filepath.write_text(content_out, encoding="utf-8")

        new_state[conv_id] = {"filename": filename, "mtime": t_path.stat().st_mtime}
        t_low = [x.lower() for x in tags]
        index_items.append({
            "filename": filename,
            "title": title_clean,
            "date": date_str,
            "category": category,
            "turns": len(turns),
            "promote": "promote" in t_low and "promoted" not in t_low,
            "archived_git": False,
        })
        stats["synced"] += 1

    archived_items = collect_existing_git_archived(live_ids)
    index_items.extend(archived_items)
    update_index(index_items, stats, dry_run=args.dry_run)

    if not args.dry_run:
        STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        STATE_PATH.write_text(json.dumps(new_state, indent=2, sort_keys=True), encoding="utf-8")

    print(
        f"[{'DRY-RUN' if args.dry_run else 'SYNC'}] synced={stats['synced']} "
        f"archived_git_preserved={len(archived_items)} skipped_total={stats['skipped_total']} "
        f"(subagent/council={stats['skip_subagent']}, short={stats['skip_short']}, "
        f"empty={stats['skip_empty']}, no_transcript={stats['skip_no_transcript']}) "
        f"truncated_turns={stats['truncated_turns']} truncated_files={stats['truncated_files']} "
        f"pruned_renamed={stats['pruned_renamed']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
