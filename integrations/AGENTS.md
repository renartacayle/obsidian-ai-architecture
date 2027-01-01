# AGENTS.md — 3-Layer Progressive Disclosure Vault

Use this protocol whenever navigating or editing documentation in this vault:

- **Entry point**: Start at `00_SYSTEM_MAP.md` (≤250 lines). Never dump the whole vault into context.
- **Domain routing**: Load only the relevant domain's `00_MAP.md` (`10_PROJECTS/<domain>/00_MAP.md`, `20_KNOWLEDGE/00_MAP.md`, `30_GUIDES/00_MAP.md`).
- **Lazy-load**: Read YAML frontmatter (`type`, `status`, `summary`, `depends_on`, `used_by`, `updated`) before loading full note bodies.
- **Freshness guard**: Treat only `status: active` notes as current truth. If a note is `status: superseded`, follow `superseded_by`.
- **Ground truth**: When `source_of_truth` points to code or config, verify against that path before modifying behavior.
- **Isolation boundary**: Do not read or link into `90_INBOX/`, `95_RAW_CONVERSATIONS/`, `99_ARCHIVE/`, `80_TEMPLATES/`, `integrations/`, or `_tools/` during normal tasks.
- **Validation**: After any note creation, rename, move, or frontmatter edit, run `python3 _tools/validate_and_index.py --rebuild && python3 _tools/validate_and_index.py` and confirm `errors=0`.
