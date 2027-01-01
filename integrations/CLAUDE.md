# Vault Reading Protocol (Claude Code)

When working inside or referencing this Obsidian vault, follow **3-layer progressive disclosure**:

1. **Read `00_SYSTEM_MAP.md` first** — identify the target domain and respect layer boundaries.
2. **Open only the target domain's `00_MAP.md`** — read the end-to-end flow, hard invariants, and active component table.
3. **Scan YAML frontmatter before reading full bodies** — inspect `id`, `type`, `status`, `summary`, `depends_on`, and `updated`.
4. **Trust only `status: active`** — notes with `status: superseded` are historical only; follow `superseded_by`.
5. **Respect `source_of_truth`** — verify live code or primary sources on disk when a note cites one.
6. **Ignore Layer 2 by default** — do not search or read `90_INBOX/`, `95_RAW_CONVERSATIONS/`, `99_ARCHIVE/`, `80_TEMPLATES/`, or `_tools/` unless explicitly asked or running a distillation task.
7. **After structural or frontmatter edits**, run:
   ```bash
   python3 _tools/validate_and_index.py --rebuild && python3 _tools/validate_and_index.py
   ```
   All 5 health gates must report `errors=0`.
