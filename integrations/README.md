# AI Agent Drop-In Integrations

Copy the rule file for your agent to the vault root (or your project root) so the AI automatically follows 3-layer progressive disclosure:

| Agent / Tool | Copy Command |
| :--- | :--- |
| **Claude Code** | `cp integrations/CLAUDE.md ./CLAUDE.md` |
| **OpenAI Codex / Generic Agents** | `cp integrations/AGENTS.md ./AGENTS.md` |
| **Cursor** | `cp integrations/.cursorrules ./.cursorrules` |
| **Gemini CLI** | `cp integrations/GEMINI.md ./GEMINI.md` |

> Tip: If you place any of these files at the vault root, they are ignored by `_tools/validate_and_index.py` (only `00_SYSTEM_MAP.md` and `Dashboard MOC.md` are validated as Layer 0).
