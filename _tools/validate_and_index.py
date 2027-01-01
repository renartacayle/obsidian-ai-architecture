#!/usr/bin/env python3
"""Deterministic 0-token map rebuilder & 5-gate validator configured by _tools/vault_config.json."""
import argparse
import json
import os
import re
from collections import defaultdict
from datetime import date
from pathlib import Path
import yaml

VAULT = Path(os.environ.get("VAULT_DIR", Path(__file__).resolve().parent.parent)).resolve()
CONFIG_PATH = VAULT / "_tools" / "vault_config.json"


def load_config() -> dict:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


AUTO_INDEX_S = "<!-- AUTO_INDEX_START -->"
AUTO_INDEX_E = "<!-- AUTO_INDEX_END -->"
AUTO_SYS_S = "<!-- AUTO_SYSTEM_MAP_START -->"
AUTO_SYS_E = "<!-- AUTO_SYSTEM_MAP_END -->"
AUTO_DASH_S = "<!-- AUTO_DASHBOARD_INDEX_START -->"
AUTO_DASH_E = "<!-- AUTO_DASHBOARD_INDEX_END -->"


def parse_note(path: Path) -> tuple[dict | None, str, str | None]:
    text = path.read_text(encoding="utf-8", errors="replace")
    if not (text.startswith("---\n") or text.startswith("---\r\n")):
        return None, text, "missing YAML frontmatter delimiter"
    m = re.search(r"\r?\n---\s*(\r?\n|$)", text[4:])
    if not m:
        return None, text, "unclosed YAML frontmatter"
    try:
        fm = yaml.safe_load(text[4:4 + m.start()])
    except Exception as e:
        return None, text, f"invalid YAML: {e}"
    if not isinstance(fm, dict):
        return None, text, "frontmatter is not a YAML mapping"
    return fm, text[4 + m.end():], None


def strip_code(text: str) -> str:
    text = re.sub(r"```[\s\S]*?```", "", text)
    text = re.sub(r"`[^`\n]*`", "", text)
    return text


def extract_wikilinks(body: str) -> list[str]:
    clean = strip_code(body)
    results = []
    for raw in re.findall(r"\[\[([^\]]+)\]\]", clean):
        target = raw.split("|", 1)[0].rstrip("\\").split("#", 1)[0].strip()
        if target:
            results.append(target)
    return results


def replace_marker_block(text: str, start_m: str, end_m: str, new_body: str) -> tuple[str, bool]:
    if start_m not in text or end_m not in text:
        return text, False
    replacement = f"{start_m}\n{new_body.rstrip()}\n{end_m}"
    updated = re.sub(
        re.escape(start_m) + r"[\s\S]*?" + re.escape(end_m),
        lambda _: replacement,
        text,
        count=1,
    )
    return updated, updated != text


def collect_notes(cfg: dict) -> tuple[dict[str, dict], dict[str, set[str]]]:
    layer0_files = cfg["layer0_files"]
    layer1_dirs = cfg["layer1_dirs"]
    notes: dict[str, dict] = {}
    layer0_rels = [f for f in layer0_files if (VAULT / f).exists()]
    layer1_rels: list[str] = []
    for d in layer1_dirs:
        dp = VAULT / d
        if dp.exists():
            layer1_rels.extend(sorted(str(p.relative_to(VAULT)) for p in dp.rglob("*.md")))

    for rel in layer0_rels + layer1_rels:
        p = VAULT / rel
        fm, body, err = parse_note(p)
        notes[rel] = {
            "path": p,
            "rel": rel,
            "layer": 0 if rel in layer0_files else 1,
            "fm": fm,
            "body": body,
            "err": err,
            "lines": len(p.read_text(encoding="utf-8", errors="replace").splitlines()),
        }

    by_stem: dict[str, set[str]] = defaultdict(set)
    for rel in notes:
        by_stem[Path(rel).stem.lower()].add(rel)
    for d in layer1_dirs:
        dp = VAULT / d
        if dp.exists():
            for p in dp.rglob("*"):
                if p.is_file() and p.suffix.lower() != ".md":
                    rel = str(p.relative_to(VAULT))
                    by_stem[p.name.lower()].add(rel)
                    by_stem[p.stem.lower()].add(rel)
    return notes, by_stem


def resolve_wikilink(target: str, notes: dict[str, dict], by_stem: dict[str, set[str]]) -> str | None:
    t = target.strip().replace("\\", "/")
    if t.startswith("./"):
        t = t[2:]
    t_md = t if t.lower().endswith(".md") else f"{t}.md"

    if t in notes:
        return t
    if t_md in notes:
        return t_md
    if (VAULT / t).is_file():
        return t
    low_map = {k.lower(): k for k in notes}
    if t_md.lower() in low_map:
        return low_map[t_md.lower()]
    if t.lower() in low_map:
        return low_map[t.lower()]

    base = t.split("/")[-1].lower()
    base_no_md = base[:-3] if base.endswith(".md") else base
    matches = by_stem.get(base_no_md) or by_stem.get(base) or set()
    if len(matches) == 1:
        return next(iter(matches))
    if len(matches) > 1:
        suffix_hits = [m for m in matches if m.lower().endswith(t_md.lower()) or m.lower().endswith(t.lower())]
        if len(suffix_hits) == 1:
            return suffix_hits[0]
    return None


def short_label(rel: str) -> str:
    return Path(rel).stem


def esc_cell(val: str) -> str:
    return str(val).replace("|", "\\|").replace("\n", " ").strip()


def rebuild_indexes(notes: dict[str, dict]) -> int:
    changed = 0
    domain_maps = sorted(
        rel for rel, info in notes.items()
        if info["layer"] == 1 and Path(rel).name == "00_MAP.md"
    )

    for dm_rel in domain_maps:
        dm_dir = str(Path(dm_rel).parent) + "/"
        members = sorted(
            rel for rel in notes
            if rel.startswith(dm_dir) and rel != dm_rel and notes[rel]["fm"] is not None
        )
        active = [r for r in members if notes[r]["fm"].get("status") == "active"]
        inactive = [r for r in members if notes[r]["fm"].get("status") != "active"]

        lines = [
            f"#### Active Notes ({len(active)})",
            "",
            "| Component | Type | Summary | `depends_on` | `updated` |",
            "| :--- | :---: | :--- | :--- | :---: |",
        ]
        for r in active:
            fm = notes[r]["fm"]
            link = f"[[{r[:-3]}\\|{esc_cell(short_label(r))}]]"
            deps = fm.get("depends_on") or []
            deps_str = ", ".join(f"`{short_label(d)}`" for d in deps[:3])
            if len(deps) > 3:
                deps_str += f" (+{len(deps) - 3})"
            lines.append(
                f"| {link} | `{fm.get('type')}` | {esc_cell(fm.get('summary', ''))} | {deps_str or '—'} | `{fm.get('updated')}` |"
            )

        if inactive:
            lines.extend([
                "",
                f"#### Archived / Superseded ({len(inactive)}) — *History Only*",
                "",
                "| Note | Status | Replacement (`superseded_by`) | `updated` |",
                "| :--- | :---: | :--- | :---: |",
            ])
            for r in inactive:
                fm = notes[r]["fm"]
                link = f"[[{r[:-3]}\\|{esc_cell(short_label(r))}]]"
                sup = fm.get("superseded_by")
                sup_str = f"`{short_label(sup)}`" if sup else "—"
                lines.append(f"| {link} | `{fm.get('status')}` | {sup_str} | `{fm.get('updated')}` |")

        full_text = notes[dm_rel]["path"].read_text(encoding="utf-8", errors="replace")
        new_text, did_change = replace_marker_block(full_text, AUTO_INDEX_S, AUTO_INDEX_E, "\n".join(lines))
        if did_change:
            notes[dm_rel]["path"].write_text(new_text, encoding="utf-8")
            changed += 1

    sys_lines = [
        "| Domain Map | Domain | Active | Archived/Superseded | `source_of_truth` | `updated` |",
        "| :--- | :---: | :---: | :---: | :--- | :---: |",
    ]
    dash_lines = [
        "| Domain Map | Summary | Active | Archived/Superseded | `updated` |",
        "| :--- | :--- | :---: | :---: | :---: |",
    ]

    for dm_rel in domain_maps:
        fm = notes[dm_rel]["fm"] or {}
        dm_dir = str(Path(dm_rel).parent) + "/"
        members = [r for r in notes if r.startswith(dm_dir) and r != dm_rel and notes[r]["fm"] is not None]
        n_act = sum(1 for r in members if notes[r]["fm"].get("status") == "active")
        n_ina = sum(1 for r in members if notes[r]["fm"].get("status") != "active")
        sot = f"`{fm.get('source_of_truth')}`" if fm.get("source_of_truth") else "—"
        dm_link = f"[[{dm_rel[:-3]}\\|{esc_cell(str(Path(dm_rel).parent))}]]"
        sys_lines.append(f"| {dm_link} | `{fm.get('domain')}` | {n_act} | {n_ina} | {sot} | `{fm.get('updated')}` |")
        dash_lines.append(f"| {dm_link} | {esc_cell(fm.get('summary', ''))} | {n_act} | {n_ina} | `{fm.get('updated')}` |")

    for rel, start_m, end_m, content_lines in [
        ("00_SYSTEM_MAP.md", AUTO_SYS_S, AUTO_SYS_E, sys_lines),
        ("Dashboard MOC.md", AUTO_DASH_S, AUTO_DASH_E, dash_lines),
    ]:
        if rel in notes:
            full_text = notes[rel]["path"].read_text(encoding="utf-8", errors="replace")
            new_text, did_change = replace_marker_block(full_text, start_m, end_m, "\n".join(content_lines))
            if did_change:
                notes[rel]["path"].write_text(new_text, encoding="utf-8")
                changed += 1

    return changed


def validate(notes: dict[str, dict], by_stem: dict[str, set[str]], cfg: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    req_keys = set(cfg["required_keys"])
    valid_types = set(cfg["valid_types"])
    valid_domains = set(cfg["valid_domains"])
    valid_statuses = set(cfg["valid_statuses"])
    isolated_dirs = tuple(cfg["isolated_dirs"])
    max_sys_lines = int(cfg["max_system_map_lines"])
    max_note_lines = int(cfg["max_note_lines"])

    seen_ids: dict[str, str] = {}
    incoming: dict[str, set[str]] = defaultdict(set)

    # Gate 1: Frontmatter completeness & enum validity
    for rel, info in sorted(notes.items()):
        fm = info["fm"]
        if info["err"]:
            errors.append(f"[GATE 1] {rel}: {info['err']}")
            continue
        missing = [
            k for k in sorted(req_keys)
            if k not in fm or fm[k] is None or (isinstance(fm[k], str) and not fm[k].strip())
        ]
        if missing:
            errors.append(f"[GATE 1] {rel}: missing required keys {missing}")
            continue
        nid = str(fm["id"])
        if nid in seen_ids:
            errors.append(f"[GATE 1] {rel}: duplicate id '{nid}' (also in {seen_ids[nid]})")
        else:
            seen_ids[nid] = rel
        if fm["type"] not in valid_types:
            errors.append(f"[GATE 1] {rel}: invalid type '{fm['type']}'")
        if fm["domain"] not in valid_domains:
            errors.append(f"[GATE 1] {rel}: invalid domain '{fm['domain']}'")
        if fm["status"] not in valid_statuses:
            errors.append(f"[GATE 1] {rel}: invalid status '{fm['status']}'")
        upd = fm["updated"]
        upd_str = upd.isoformat() if isinstance(upd, date) else str(upd)
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", upd_str):
            errors.append(f"[GATE 1] {rel}: 'updated' must be YYYY-MM-DD, got '{upd_str}'")
        if fm["status"] == "superseded":
            sup = fm.get("superseded_by")
            if not sup or not (VAULT / str(sup)).exists():
                errors.append(f"[GATE 1] {rel}: status='superseded' requires existing 'superseded_by' path (got '{sup}')")

        # Gate 5: Size / bloat guard
        if rel == "00_SYSTEM_MAP.md" and info["lines"] > max_sys_lines:
            warnings.append(f"[GATE 5] {rel}: {info['lines']} lines (>{max_sys_lines} limit)")
        elif info["layer"] == 1 and info["lines"] > max_note_lines:
            warnings.append(f"[GATE 5] {rel}: {info['lines']} lines (>{max_note_lines} advisory limit)")

    # Gate 2 & Gate 4: Wikilinks + Layer 0-1 -> Layer 2 Isolation Gate
    for rel, info in sorted(notes.items()):
        for tgt in extract_wikilinks(info["body"]):
            if any(tgt.startswith(pd) for pd in isolated_dirs):
                errors.append(f"[GATE 4] {rel} links into isolated Layer-2/infra dir -> [[{tgt}]]")
                continue
            resolved = resolve_wikilink(tgt, notes, by_stem)
            if not resolved:
                errors.append(f"[GATE 2] {rel}: broken wikilink -> [[{tgt}]]")
                continue
            incoming[resolved].add(rel)
            if any(resolved.startswith(pd) for pd in isolated_dirs):
                errors.append(f"[GATE 4] {rel} resolves to isolated Layer-2/infra path '{resolved}'")

    # Gate 3: Zero isolated orphans among Layer 1 active notes
    for rel, info in sorted(notes.items()):
        if info["layer"] != 1 or not info["fm"]:
            continue
        if info["fm"].get("status") == "active":
            sources = incoming.get(rel, set()) - {rel}
            if not sources:
                errors.append(f"[GATE 3] {rel}: active Layer-1 orphan (0 incoming links)")

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Rebuild vault index maps and run 5 health gates")
    parser.add_argument("--rebuild", action="store_true", help="Regenerate auto-index tables before validating")
    args = parser.parse_args()

    cfg = load_config()
    notes, by_stem = collect_notes(cfg)
    if args.rebuild:
        n_changed = rebuild_indexes(notes)
        print(f"[REBUILD] Updated {n_changed} index file(s).")
        notes, by_stem = collect_notes(cfg)

    errors, warnings = validate(notes, by_stem, cfg)
    total_l0 = sum(1 for n in notes.values() if n["layer"] == 0)
    total_l1 = sum(1 for n in notes.values() if n["layer"] == 1)
    n_active = sum(1 for n in notes.values() if n["layer"] == 1 and (n["fm"] or {}).get("status") == "active")
    n_sup = sum(1 for n in notes.values() if n["layer"] == 1 and (n["fm"] or {}).get("status") == "superseded")

    print(
        f"[SUMMARY] Layer-0={total_l0} Layer-1={total_l1} (active={n_active}, superseded={n_sup}) "
        f"errors={len(errors)} warnings={len(warnings)}"
    )
    for w in warnings:
        print(f"  WARN: {w}")
    for e in errors:
        print(f"  FAIL: {e}")

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
