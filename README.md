# Obsidian AI-Optimized Vault Architecture

A **3-layer progressive disclosure** Obsidian vault architecture engineered for LLM coding agents and AI research workflows — replacing noisy context dumps and radial mind maps with directed flow maps (`Source → Sink`), strict YAML frontmatter contracts, deterministic zero-token validation gates, and automated Inbox-to-Canonical distillation.

---

## Why Not Raw Dumps or Classic Mind Maps?

- **Raw Context Dumps**: Trigger attention dilution and *lost-in-the-middle* degradation long before hitting theoretical context limits.
- **Visual Mind Maps**: Expensive in vision tokens, brittle on arrows, impossible to `grep`, and hide execution order.
- **Nested Bullet Trees**: Represent only `parent → child`, dropping cross-links, feedback loops, and hard invariants.
- **This Architecture**: Separates **navigation** (`00_SYSTEM_MAP.md` + `00_MAP.md`) from **canonical detail** (Layer 1) and **noisy raw logs** (Layer 2), while keeping every note grounded to `source_of_truth`.

---

## 3-Layer Architecture

| Layer | Path | Default AI Access | Role |
| :---: | :--- | :---: | :--- |
| **0** | `00_SYSTEM_MAP.md`, `Dashboard MOC.md` | **Always First** | Lean router (`≤250` lines) + human landing index |
| **1** | `10_PROJECTS/`, `20_KNOWLEDGE/`, `30_GUIDES/` | **Lazy-Load** | Cohesive canonical units (`~100–300` lines), typed links, explicit `status` |
| **2** | `90_INBOX/`, `95_RAW_CONVERSATIONS/`, `99_ARCHIVE/` | **Excluded** | Raw captures, filtered chat transcripts (`<150 KB`), retired/distilled archives |
| **—** | `80_TEMPLATES/`, `_tools/` | **Excluded** | 4 standardized templates + deterministic Python/Bash maintenance pipeline |

Default Obsidian search excludes Layer 2 via `.obsidian/app.json` (`userIgnoreFilters`), and new files land directly in `90_INBOX/`.

---

## Standardized YAML Frontmatter Contract

Every Layer 0–1 note carries validated metadata readable by both LLMs and Obsidian Bases:

| Field | Required | Allowed Values / Format | Purpose |
| :--- | :---: | :--- | :--- |
| `id` | Yes | Unique kebab-case slug | Stable identifier across renames |
| `type` | Yes | `system-map`, `domain-map`, `architecture`, `flow`, `decision`, `audit`, `guide`, `spec` | Deterministic filtering |
| `domain` | Yes | Configured in `_tools/vault_config.json` | Isolates context per domain |
| `status` | Yes | `active`, `draft`, `superseded`, `deprecated`, `archived` | Anti-*poisoned prior* guard |
| `summary` | Yes | 1–2 sentences (`≤220` chars) | Cheap header scan before loading full body |
| `updated` | Yes | `YYYY-MM-DD` | Freshness verification |
| `superseded_by` | If `superseded` | Vault-relative path to replacement | Auto-routes AI from old docs to current truth |
| `depends_on` / `used_by` | Optional | List of vault-relative paths | Explicit directed dependency graph |
| `source_of_truth` | Optional | Path/URL to real code or primary source | Prevents stale-summary drift |

---

## 5 Deterministic Health Gates (`_tools/validate_and_index.py`)

Runs locally with **0 AI tokens**:

1. **Gate 1 — Frontmatter & Enum Validity**: Verifies valid YAML, required keys, unique `id`, valid enums, ISO `updated`, and existing `superseded_by` whenever `status: superseded`.
2. **Gate 2 — Zero Broken Wikilinks**: Checks all `[[target]]` links in Layer 0–1 after stripping fenced code blocks, inline backticks, and GFM table pipe escapes (`\|`).
3. **Gate 3 — Zero Active Orphans**: Ensures every `status: active` Layer-1 note has at least one incoming link from Layer 0–1.
4. **Gate 4 — Layer Isolation**: Blocks any wikilink from Layer 0–1 into isolated Layer-2 or infrastructure folders (`90_INBOX/`, `95_RAW_CONVERSATIONS/`, `99_ARCHIVE/`, `80_TEMPLATES/`, `_tools/`).
5. **Gate 5 — Bloat Guard**: Warns when `00_SYSTEM_MAP.md` exceeds `250` lines or any Layer-1 note exceeds `400` lines.

With `--rebuild`, the same script deterministically regenerates auto-index tables inside `<!-- AUTO_INDEX_START/END -->`, `<!-- AUTO_SYSTEM_MAP_START/END -->`, and `<!-- AUTO_DASHBOARD_INDEX_START/END -->` (static Markdown equivalent of Dataview, readable by every AI and tool).

---

## Quick Start

```bash
git clone https://github.com/renartacayle/obsidian-ai-architecture.git
cd obsidian-ai-architecture
pip install -r requirements.txt

# Rebuild all auto-index tables & validate 5 hard gates
python3 _tools/validate_and_index.py --rebuild
python3 _tools/validate_and_index.py
```

Open the cloned directory as a local Obsidian vault.

---

## Tooling CLI Reference

| Script | Command | Function |
| :--- | :--- | :--- |
| `_tools/validate_and_index.py` | `python3 _tools/validate_and_index.py [--rebuild]` | Rebuilds static map tables & enforces 5 hard health gates |
| `_tools/distill_queue.py` | `list` / `bundle [--domain D] [--max-chars N]` / `mark-done SRC --into DST` | Manages `90_INBOX/` + `promote`-tagged chats into Layer 1 and archives sources to `99_ARCHIVE/distilled_inbox/` |
| `_tools/sync_conversations.py` | `python3 _tools/sync_conversations.py [--dry-run] [--recover-git SHA]` | Filtered JSONL transcript sync with noise filtering (subagent/council/short/empty) and per-turn + per-file (`<150 KB`) bloat guards |
| `_tools/weekly_maintenance.sh` | `./_tools/weekly_maintenance.sh` | Runs optional sync (when `CHAT_TRANSCRIPTS_DIR` exists), queue refresh, rebuild, validation, and conditional Git snapshot |

### Optional Weekly Systemd User Timer (Linux)
Copy `_tools/systemd/obsidian-vault-maintenance.service.example` and `.timer.example` into `~/.config/systemd/user/`, replace `<ABSOLUTE_PATH_TO_VAULT>`, and enable:

```bash
systemctl --user daemon-reload
systemctl --user enable --now obsidian-vault-maintenance.timer
```

---

## Customization

Edit `_tools/vault_config.json` to adjust `layer1_dirs`, `valid_domains`, `valid_types`, line-count thresholds, and bloat-guard limits without touching script code. Override paths with environment variables `VAULT_DIR` and `CHAT_TRANSCRIPTS_DIR`.

## License

MIT — see [LICENSE](LICENSE).
