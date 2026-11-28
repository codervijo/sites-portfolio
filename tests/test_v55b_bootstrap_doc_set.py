"""v55.B — `new bootstrap` writes the /project-init doc set (minus docs/decisions/)."""
from __future__ import annotations

import pytest

from portfolio import bootstrap as bs
from portfolio.bootstrap import bootstrap

NEW_DOCS = ("docs/architecture.md", "docs/shipping-history.md", "docs/bugs.md")


@pytest.mark.parametrize("stack", ["astro", "vite"])
def test_fresh_bootstrap_has_full_doc_set(tmp_path, stack):
    bootstrap("flow.dev", stack=stack, sites_root=tmp_path)
    project = tmp_path / "flow.dev"
    for rel in ("AI_AGENTS.md", "README.md", ".gitignore", "docs/CLAUDE.md",
                "docs/prd.md", "docs/Prompts.md", *NEW_DOCS):
        assert (project / rel).is_file(), rel
    assert not (project / "docs" / "decisions").exists()     # v55.A (b): sites don't use ADRs
    arch = (project / "docs" / "architecture.md").read_text()
    assert arch.startswith("# Architecture — flow.dev")
    assert ("Astro ≥5" in arch) is (stack == "astro")
    assert "## 10. Tracked refactors" in arch
    assert "## Open bugs" in (project / "docs" / "bugs.md").read_text()
    assert "newest first" in (project / "docs" / "shipping-history.md").read_text()


def test_fresh_gitignore_ignores_handoff(tmp_path):
    bootstrap("flow.dev", sites_root=tmp_path)
    lines = (tmp_path / "flow.dev" / ".gitignore").read_text().splitlines()
    assert lines.count("docs/handoff.md") == 1


def test_ensure_gitignore_appends_once(tmp_path):
    (tmp_path / ".gitignore").write_text("node_modules/")
    assert bs._ensure_gitignore_entries(tmp_path) == ["docs/handoff.md"]
    assert bs._ensure_gitignore_entries(tmp_path) == []
    text = (tmp_path / ".gitignore").read_text()
    assert text.startswith("node_modules/\n") and text.count("docs/handoff.md") == 1


def test_ensure_gitignore_accepts_rooted_form(tmp_path):
    (tmp_path / ".gitignore").write_text("/docs/handoff.md\n")
    assert bs._ensure_gitignore_entries(tmp_path) == []


def test_ensure_gitignore_creates_file(tmp_path):
    bs._ensure_gitignore_entries(tmp_path)
    assert "docs/handoff.md" in (tmp_path / ".gitignore").read_text()


def test_existing_docs_never_overwritten(tmp_path):
    """Imported repos keep their own docs: common files skip existing ones."""
    project = tmp_path / "flow.dev"
    (project / "docs").mkdir(parents=True)
    (project / "docs" / "bugs.md").write_text("MINE")
    written, skipped = bs._write_files(project, bs.COMMON_FILES, "flow.dev", "astro",
                                       "", "2026-11-28", skip_existing=True)
    assert "docs/bugs.md" in skipped and "docs/architecture.md" in written
    assert (project / "docs" / "bugs.md").read_text() == "MINE"
