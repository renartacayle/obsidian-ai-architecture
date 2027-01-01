#!/usr/bin/env python3
"""Isolated unit test suite for the 3-layer Obsidian vault validation & distillation pipeline."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent


def run_tool(vault: Path, script: str, *args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["VAULT_DIR"] = str(vault)
    return subprocess.run(
        [sys.executable, str(vault / "_tools" / script), *args],
        cwd=vault,
        env=env,
        capture_output=True,
        text=True,
    )


def copy_vault(tmp: str) -> Path:
    dst = Path(tmp) / "vault"
    shutil.copytree(REPO_ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    return dst


def set_fm(path: Path, updates: dict, remove: tuple[str, ...] = ()) -> None:
    text = path.read_text(encoding="utf-8")
    _, rest = text.split("---\n", 1)
    fm_str, body = rest.split("\n---\n", 1)
    fm = yaml.safe_load(fm_str) or {}
    for k in remove:
        fm.pop(k, None)
    fm.update(updates)
    fm_yaml = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=1000).strip()
    path.write_text(f"---\n{fm_yaml}\n---\n{body}", encoding="utf-8")


class VaultPipelineTests(unittest.TestCase):
    def test_01_starter_repo_passes_all_gates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            v = copy_vault(tmp)
            rb = run_tool(v, "validate_and_index.py", "--rebuild")
            self.assertEqual(rb.returncode, 0, rb.stdout + rb.stderr)
            res = run_tool(v, "validate_and_index.py")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("errors=0 warnings=0", res.stdout)

    def test_02_gate1_rejects_bad_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            v = copy_vault(tmp)
            target = v / "20_KNOWLEDGE" / "progressive-disclosure-spec.md"

            # Missing required key
            set_fm(target, {}, remove=("summary",))
            res = run_tool(v, "validate_and_index.py")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("[GATE 1]", res.stdout)

            # Invalid status enum
            set_fm(target, {"summary": "restored", "status": "living-doc"})
            res = run_tool(v, "validate_and_index.py")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("invalid status", res.stdout)

            # Duplicate id
            set_fm(target, {"status": "active", "id": "dashboard-moc"})
            res = run_tool(v, "validate_and_index.py")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("duplicate id", res.stdout)

            # Superseded without valid superseded_by
            set_fm(target, {"id": "progressive-disclosure-spec", "status": "superseded"})
            res = run_tool(v, "validate_and_index.py")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("superseded_by", res.stdout)

    def test_03_gate2_wikilinks_and_code_stripping(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            v = copy_vault(tmp)
            target = v / "20_KNOWLEDGE" / "progressive-disclosure-spec.md"
            orig = target.read_text(encoding="utf-8")

            # Bracket indexing inside fenced code block and inline backticks must be ignored
            target.write_text(
                orig + "\n\nInline `df[['Open', 'Close']]` check.\n```python\nx = df[['High', 'Low']]\n```\n",
                encoding="utf-8",
            )
            ok = run_tool(v, "validate_and_index.py")
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

            # Genuine broken wikilink must fail Gate 2
            target.write_text(orig + "\n\nBroken ref: [[does-not-exist]]\n", encoding="utf-8")
            bad = run_tool(v, "validate_and_index.py")
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("[GATE 2]", bad.stdout)

    def test_04_gate3_rejects_active_orphan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            v = copy_vault(tmp)
            orphan = v / "20_KNOWLEDGE" / "orphan-note.md"
            orphan.write_text(
                "---\n"
                "id: orphan-test\n"
                "type: spec\n"
                "domain: knowledge\n"
                "status: active\n"
                "summary: Intentionally unlinked note to verify Gate 3.\n"
                "updated: '2027-01-01'\n"
                "tags:\n- test\n"
                "---\n\n# Orphan Test\n",
                encoding="utf-8",
            )
            # Validate WITHOUT --rebuild so the map does not auto-link it
            res = run_tool(v, "validate_and_index.py")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("[GATE 3]", res.stdout)

    def test_05_gate4_blocks_layer1_to_layer2_link(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            v = copy_vault(tmp)
            target = v / "30_GUIDES" / "daily-ai-workflow.md"
            target.write_text(
                target.read_text(encoding="utf-8") + "\n\nLeak: [[95_RAW_CONVERSATIONS/secret-log]]\n",
                encoding="utf-8",
            )
            res = run_tool(v, "validate_and_index.py")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("[GATE 4]", res.stdout)

    def test_06_distill_queue_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            v = copy_vault(tmp)
            inbox_note = v / "90_INBOX" / "raw-idea.md"
            inbox_note.write_text(
                "---\ntype: inbox\nstatus: draft\nupdated: '2027-01-01'\ntarget_domain: knowledge\n---\n\n# Raw Idea\nUseful pattern.\n",
                encoding="utf-8",
            )
            chat_note = v / "95_RAW_CONVERSATIONS" / "2027-01-01 - sample chat (abc123).md"
            chat_note.write_text(
                "---\nid: conv-abc123\ntype: conversation\ndomain: raw\nstatus: archived\ncategory: general\nupdated: '2027-01-01'\ntags:\n- conversation\n- promote\n---\n\n# Sample Chat\nDetails.\n",
                encoding="utf-8",
            )

            lst = run_tool(v, "distill_queue.py", "list")
            self.assertEqual(lst.returncode, 0, lst.stdout + lst.stderr)
            self.assertIn("total=2 inbox=1 promoted_chat=1", lst.stdout)

            bnd = run_tool(v, "distill_queue.py", "bundle", "--domain", "knowledge", "--max-chars", "8000")
            self.assertEqual(bnd.returncode, 0, bnd.stdout + bnd.stderr)
            self.assertIn("Raw Idea", bnd.stdout)

            done_in = run_tool(
                v, "distill_queue.py", "mark-done",
                "90_INBOX/raw-idea.md",
                "--into", "20_KNOWLEDGE/progressive-disclosure-spec.md",
            )
            self.assertEqual(done_in.returncode, 0, done_in.stdout + done_in.stderr)
            self.assertFalse(inbox_note.exists())
            archived = v / "99_ARCHIVE" / "distilled_inbox" / "raw-idea.md"
            self.assertTrue(archived.exists())
            self.assertIn("distilled_into: 20_KNOWLEDGE/progressive-disclosure-spec.md", archived.read_text(encoding="utf-8"))

            done_chat = run_tool(
                v, "distill_queue.py", "mark-done",
                "95_RAW_CONVERSATIONS/2027-01-01 - sample chat (abc123).md",
                "--into", "20_KNOWLEDGE/progressive-disclosure-spec.md",
            )
            self.assertEqual(done_chat.returncode, 0, done_chat.stdout + done_chat.stderr)
            chat_txt = chat_note.read_text(encoding="utf-8")
            self.assertIn("promoted", chat_txt)
            self.assertIn("distilled_into: 20_KNOWLEDGE/progressive-disclosure-spec.md", chat_txt)

    def test_07_init_vault_scaffolds_and_validates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            v = copy_vault(tmp)
            init = run_tool(v, "init_vault.py", "--projects", "my-api,ml-engine", "--remove-example", "--yes")
            self.assertEqual(init.returncode, 0, init.stdout + init.stderr)
            self.assertFalse((v / "10_PROJECTS" / "example-service").exists())
            self.assertTrue((v / "10_PROJECTS" / "my-api" / "00_MAP.md").exists())
            self.assertTrue((v / "10_PROJECTS" / "ml-engine" / "architecture" / "overview.md").exists())
            val = run_tool(v, "validate_and_index.py")
            self.assertEqual(val.returncode, 0, val.stdout + val.stderr)
            self.assertIn("errors=0", val.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
