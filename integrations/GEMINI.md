# Gemini CLI & Agent Protocol — 3-Layer Obsidian Vault

Follow progressive disclosure when interacting with this vault:

1. **Navigate first**: Read `00_SYSTEM_MAP.md` → open only the matching domain `00_MAP.md`.
2. **Filter by frontmatter**: Check `status: active` and `summary` before loading full bodies. Ignore `status: superseded` except as evolution history (follow `superseded_by`).
3. **Verify ground truth**: Check `source_of_truth` before acting on system/code details.
4. **Respect Layer-2 isolation**: Exclude `90_INBOX/`, `95_RAW_CONVERSATIONS/`, `99_ARCHIVE/`, `80_TEMPLATES/`, `integrations/`, and `_tools/` unless performing inbox distillation or explicitly asked.
5. **Run zero-token validation**: After any vault mutation, run `python3 _tools/validate_and_index.py --rebuild && python3 _tools/validate_and_index.py` (must return `errors=0`).
