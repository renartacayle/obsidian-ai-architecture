<div align="center">

![Obsidian AI Architecture](.github/assets/banner.svg)

<p>
  <strong>Stop dumping raw notes into LLMs. Give your AI agents a lean router, strict YAML contracts, and 5 zero-token health gates.</strong>
</p>

<p>
  <a href="https://github.com/renartacayle/obsidian-ai-architecture/actions/workflows/validate.yml"><img src="https://github.com/renartacayle/obsidian-ai-architecture/actions/workflows/validate.yml/badge.svg" alt="CI Validate" /></a>
  <a href="https://github.com/renartacayle/obsidian-ai-architecture/releases/tag/v1.0.0"><img src="https://img.shields.io/badge/release-v1.0.0-38BDF8?style=flat-square" alt="Release v1.0.0" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-10B981?style=flat-square" alt="MIT License" /></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/obsidian-template-7C3AED?style=flat-square&logo=obsidian&logoColor=white" alt="Obsidian Template" />
</p>

<p>
  <a href="https://github.com/renartacayle/obsidian-ai-architecture/generate">
    <img src="https://img.shields.io/badge/Use_This_Template-Create_Your_Vault-38BDF8?style=for-the-badge&logo=github&logoColor=0B0F17" alt="Use This Template" />
  </a>
  &nbsp;
  <a href="https://github.com/renartacayle/obsidian-ai-architecture/releases/latest">
    <img src="https://img.shields.io/badge/Download_Latest-v1.0.0-111827?style=for-the-badge" alt="Download v1.0.0" />
  </a>
</p>

</div>

---

## Why This Beats Raw Dumps & Visual Mind Maps for AI

Transformer LLMs suffer from **attention dilution** and *lost-in-the-middle* failures long before hitting theoretical context limits. Visual mind maps waste vision tokens and hide execution order, while nested bullet trees drop cross-links and invariants.

This template turns Obsidian into a **machine-friendly, 3-layer progressive disclosure knowledge system**:

```mermaid
flowchart LR
    U["Human / AI Agent"] --> L0["Layer 0: 00_SYSTEM_MAP.md\n(Lean AI Router <= 250L)"]
    L0 --> DM["Domain 00_MAP.md\n(Source -> Sink Flow + Invariants)"]
    DM --> L1["Layer 1: Canonical Notes\n(10_PROJECTS / 20_KNOWLEDGE / 30_GUIDES)"]
    L1 -. "superseded_by" .-> L1
    L2["Layer 2: Isolated Storage\n(90_INBOX / 95_RAW_CONVERSATIONS)"] -->|"distill_queue.py bundle"| L1
    L1 -->|"validate_and_index.py"| G["5 Health Gates\n(0 AI Tokens)"]
```

---

## Before vs After (Real-World Reference Benchmark)

Measured on a production personal vault (~700 Markdown files) after migrating to this exact 3-layer architecture:

| Metric | Unstructured Raw Vault | With This 3-Layer Architecture |
| :--- | :---: | :---: |
| **Signal vs Raw Chat Noise** | ~5% curated / 95% raw logs | **Layer 0–1 isolated from Layer 2** |
| **AI Entry Point Size** | Full-vault grep / ~2M est. tokens | **74-line `00_SYSTEM_MAP.md` router** |
| **Largest Raw Chat File** | 4.67 MB (95,141 lines) | **`<150 KB` hard bloat guard** |
| **Broken Wikilinks / Active Orphans** | Hundreds of dead links & orphans | **`0` broken links · `0` orphans** |
| **Health & Index Maintenance Cost** | Manual Dataview / AI re-reads | **0 AI tokens (`validate_and_index.py`)** |

---

## Works Out of the Box With Your AI Agent

Drop-in rules in [`integrations/`](integrations/README.md) teach coding agents to read `00_SYSTEM_MAP.md` first, respect `status: active` vs `superseded`, ignore Layer 2 by default, and run validation after edits:

| Tool | Ready-to-Copy File | Command |
| :--- | :--- | :--- |
| **Claude Code** | [`integrations/CLAUDE.md`](integrations/CLAUDE.md) | `cp integrations/CLAUDE.md ./CLAUDE.md` |
| **OpenAI Codex / Generic** | [`integrations/AGENTS.md`](integrations/AGENTS.md) | `cp integrations/AGENTS.md ./AGENTS.md` |
| **Cursor** | [`integrations/.cursorrules`](integrations/.cursorrules) | `cp integrations/.cursorrules ./.cursorrules` |
| **Gemini CLI / Antigravity** | [`integrations/GEMINI.md`](integrations/GEMINI.md) | `cp integrations/GEMINI.md ./GEMINI.md` |
| **Obsidian Bases** | [`00_VAULT_INDEX.base`](00_VAULT_INDEX.base) | Open directly in Obsidian (reads same YAML) |

---

## 60-Second Quickstart

### Option 1 — 1-Click GitHub Template (Recommended)
Click **[Use This Template](https://github.com/renartacayle/obsidian-ai-architecture/generate)** to create your own private or public repository with the full architecture intact.

### Option 2 — Clone & Bootstrap Your Own Projects
```bash
git clone https://github.com/renartacayle/obsidian-ai-architecture.git
cd obsidian-ai-architecture
pip install -r requirements.txt

# Replace the example service with your own project folders and validate
python3 _tools/init_vault.py --projects my-api,ml-pipeline --remove-example --yes
```

### Option 3 — Download Release Archive
Grab the clean ZIP/tarball from the **[Releases page](https://github.com/renartacayle/obsidian-ai-architecture/releases/latest)** and open the extracted folder directly in Obsidian.

---

## Real Terminal Output

```text
$ make rebuild && make validate
[REBUILD] Updated 0 index file(s).
[SUMMARY] Layer-0=2 Layer-1=8 (active=7, superseded=1) errors=0 warnings=0

$ python3 _tools/distill_queue.py bundle --domain projects --max-chars 2000
## Active Domains (`00_SYSTEM_MAP.md`)
| Domain Map | Domain | Active | Archived/Superseded | `source_of_truth` | `updated` |
...
## Existing Active Layer-1 Notes (domain=projects)
- `10_PROJECTS/example-service/00_MAP.md` | id=`example-service-map` | type=`domain-map`
```

---

## Standardized YAML Frontmatter & 5 Health Gates

| Field | Required | Allowed Values / Format | Purpose |
| :--- | :---: | :--- | :--- |
| `id` | Yes | Unique kebab-case slug | Stable ID across file renames |
| `type` | Yes | `system-map`, `domain-map`, `architecture`, `flow`, `decision`, `audit`, `guide`, `spec` | Deterministic classification |
| `domain` | Yes | Configured in `_tools/vault_config.json` | Context isolation per domain |
| `status` | Yes | `active`, `draft`, `superseded`, `deprecated`, `archived` | Anti-*poisoned prior* guard |
| `summary` | Yes | 1–2 sentences (`<=220` chars) | Cheap header scan before full load |
| `updated` | Yes | `YYYY-MM-DD` | Freshness verification |
| `superseded_by` | If `superseded` | Vault-relative path to replacement | Auto-routes AI from old docs |
| `depends_on` / `used_by` | Optional | List of vault-relative paths | Directed dependency graph |
| `source_of_truth` | Optional | Code/repo path or canonical URL | Prevents stale-summary drift |

`python3 _tools/validate_and_index.py` enforces **5 deterministic gates** (tested by `_tools/test_pipeline.py` in CI):

1. **Gate 1 — Frontmatter & Enum Validity**: Valid YAML, required keys, unique `id`, valid enums, ISO `updated`, and existing `superseded_by`.
2. **Gate 2 — Zero Broken Wikilinks**: Verifies all `[[target]]` links after stripping fenced code blocks, inline backticks, and GFM table pipe escapes (`\|`).
3. **Gate 3 — Zero Active Orphans**: Every `status: active` Layer-1 note must have at least one incoming link.
4. **Gate 4 — Layer Isolation**: Blocks Layer 0–1 wikilinks into `90_INBOX/`, `95_RAW_CONVERSATIONS/`, `99_ARCHIVE/`, `80_TEMPLATES/`, `integrations/`, or `_tools/`.
5. **Gate 5 — Bloat Guard**: Warns when `00_SYSTEM_MAP.md` exceeds `250` lines or any Layer-1 note exceeds `400` lines.

---

## Tooling CLI & Automation

| Command | Shortcut | Function |
| :--- | :---: | :--- |
| `python3 _tools/validate_and_index.py --rebuild` | `make rebuild` | Regenerates static auto-index tables across all maps (readable by AI without Dataview) |
| `python3 _tools/validate_and_index.py` | `make validate` | Runs all 5 hard health gates (exit code `1` on failure) |
| `python3 _tools/distill_queue.py list` | `make queue` | Scans `90_INBOX/` + `promote`-tagged chats into `90_INBOX/00_DISTILL_QUEUE.md` |
| `python3 _tools/distill_queue.py bundle --domain D` | `make bundle` | Outputs a token-budgeted distillation packet for your AI |
| `python3 _tools/distill_queue.py mark-done SRC --into DST` | — | Archives processed inbox notes to `99_ARCHIVE/distilled_inbox/` or flips `promote → promoted` |
| `python3 _tools/init_vault.py --projects a,b --remove-example --yes` | `make init` | Scaffolds custom projects and validates immediately |
| `python3 _tools/sync_conversations.py [--dry-run] [--recover-git SHA]` | — | Filters noisy JSONL transcripts and enforces per-turn + per-file `<150 KB` caps |
| `python3 _tools/test_pipeline.py` | `make test` | Runs 7 isolated unit tests covering every gate, distillation, and bootstrapping |

### Optional Weekly Systemd Timer (Linux)
Copy `_tools/systemd/obsidian-vault-maintenance.service.example` and `.timer.example` into `~/.config/systemd/user/`, replace `<ABSOLUTE_PATH_TO_VAULT>`, and run:

```bash
systemctl --user daemon-reload
systemctl --user enable --now obsidian-vault-maintenance.timer
```

---

## Customization

Edit [`_tools/vault_config.json`](_tools/vault_config.json) to customize `layer1_dirs`, `valid_domains`, `valid_types`, line-count thresholds, and bloat-guard caps. Override directories via `VAULT_DIR` and `CHAT_TRANSCRIPTS_DIR`.

## Contributing & License

See [CONTRIBUTING.md](CONTRIBUTING.md). Released under the [MIT License](LICENSE).
