"""Static checks for the agent-facing Markdown under docs/agents/.

AGENTS.md and docs/agents/*.md point each other at files: `docs/agents/issue-tracker.md`
names `triage-labels.md`, AGENTS.md names every file under `docs/agents/`, and the
research notes cite `docs/agents/verification.md` by section. Nothing checked that
those pointers still resolve, so renaming a file left a silently dangling reference.

These checks assert that every file reference in those documents resolves to a
file that exists. They run with the rest of the suite and from the paths-filtered
docs workflow.

Generated with assistance from DeepSeek V4.1 Flash.
"""

import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.path.pardir))
AGENTS_DOCS_DIR = os.path.join(ROOT, "docs", "agents")
# The decision records sit beside the index rather than under it, so they need
# their own entry: an ADR nothing points at is invisible to an agent that starts
# from AGENTS.md, which is exactly what the pointer check below catches.
ADR_DOCS_DIR = os.path.join(ROOT, "docs", "adr")

# A path reference inside backticks or a Markdown link target. Deliberately narrow:
# only tokens that look like a file path with a known extension count, so prose
# like `docs/adr/` (a directory that may legitimately not exist yet) is ignored.
PATH_REFERENCE = re.compile(
    r"`(?P<inline>[A-Za-z0-9_][A-Za-z0-9_./-]*\.(?:md|sh|py|yaml|yml|nsi|ns))`"
    r"|\]\((?P<link>[A-Za-z0-9_][A-Za-z0-9_./-]*\.(?:md|sh|py|yaml|yml|nsi|ns))[^)]*\)"
)

# Directories a bare or partial path may be relative to, besides the repo root.
# A document that says `cinbase/__init__.py` means the one under `python/`.
SOURCE_ROOTS = ("", "python/", "node/", "tests/", "go-backend/", "installer/",
                "PIMETextService/", "PIMELauncher/", "libIME2/",
                ".github/workflows/")

# References that name a file which does not exist and is not meant to:
# an optional file the domain layout may or may not have, and a path template
# for a file the issue-tracker workflow creates at runtime.
OPTIONAL_REFERENCES = {
    # domain.md: "GLOSSARY-MAP.md at the repo root if it exists".
    "GLOSSARY-MAP.md",
    # issue-tracker.md: ".scratch/<effort>/map.md", created per effort.
    "map.md",
    # issue-tracker.md: ".scratch/<name>/ARCHIVE.md", created when an archive lands.
    "ARCHIVE.md",
}


# The numbered invariant list; its rows are the only source of ids the closure
# check accepts, and it is excluded from the citing set so a row cannot settle
# its own citation.
INVARIANT_DOC = os.path.join(AGENTS_DOCS_DIR, "invariants.md")
INVARIANT_ROW = re.compile(r"^- \*\*(INV-\d{2})\*\*", re.M)
INVARIANT_TOKEN = re.compile(r"\bINV-\d{2}\b")


def markdown_under(directory):
    """Every Markdown file directly under `directory`, sorted by name."""
    return [os.path.join(directory, name)
            for name in sorted(os.listdir(directory)) if name.endswith(".md")]


def agent_doc_files():
    """AGENTS.md plus every Markdown file under docs/agents/ and docs/adr/."""
    return ([os.path.join(ROOT, "AGENTS.md")]
            + markdown_under(AGENTS_DOCS_DIR)
            + markdown_under(ADR_DOCS_DIR))


def citation_scanned_files():
    """Files whose AGENTS.md citations the stale-citation ban judges: the agent
    docs, the research notes, and the harness scripts whose comments and failure
    messages carry a citation to whoever reads one.
    """
    files = [os.path.join(ROOT, "AGENTS.md")]
    files += markdown_under(AGENTS_DOCS_DIR)
    files += markdown_under(os.path.join(ROOT, "docs", "research"))
    files += markdown_under(ADR_DOCS_DIR)
    tests_dir = os.path.join(ROOT, "tests")
    for name in sorted(os.listdir(tests_dir)):
        if name.endswith(".sh"):
            files.append(os.path.join(tests_dir, name))
    hooks_dir = os.path.join(tests_dir, "hooks")
    for name in sorted(os.listdir(hooks_dir)):
        files.append(os.path.join(hooks_dir, name))
    return files


def references(text):
    """Yield every file reference found in `text`."""
    for match in PATH_REFERENCE.finditer(text):
        value = match.group("inline") or match.group("link")
        if value.startswith(("http://", "https://", "mailto:")):
            continue
        yield value


def submodule_paths():
    """The paths declared in `.gitmodules`, as POSIX fragments."""
    manifest = os.path.join(ROOT, ".gitmodules")
    if not os.path.isfile(manifest):
        return ()
    with open(manifest, encoding="utf-8") as handle:
        return tuple(
            match.group(1)
            for line in handle.read().splitlines()
            for match in [re.match(r"^\s*path\s*=\s*(\S+)", line)]
            if match
        )


def uninitialized_submodule(reference):
    """True when `reference` hangs off a declared submodule left uninitialized.

    The Linux job checks out only the submodule its C++ layer needs, so a
    citation into one of the others has no answer to give there; the js
    options test skips the same way. An absent directory counts the same as an
    empty one: `actions/checkout` materialises a gitlink dir only once something
    touches it.
    """
    for declared in submodule_paths():
        if reference == declared or reference.startswith(declared + "/"):
            directory = os.path.join(ROOT, *declared.split("/"))
            if not os.path.isdir(directory):
                return True
            try:
                return not os.listdir(directory)
            except OSError:
                # The EBADF this checkout is known for; treat it as no answer.
                return True
    return False


def resolves(doc_path, reference):
    """True when `reference`, read from `doc_path`, names a file that exists.

    A reference may be relative to the document that mentions it (a sibling
    agent doc), relative to the repo root, or relative to one of the source
    directories above.
    """
    bases = [os.path.dirname(doc_path)]
    for source_root in SOURCE_ROOTS:
        bases.append(os.path.join(ROOT, source_root))
    for base in bases:
        candidate = os.path.normpath(os.path.join(base, reference))
        if os.path.isfile(candidate):
            return True
    return uninitialized_submodule(reference)


def invariant_citing_files():
    """Files whose `INV-NN` tokens the closure check judges: the index, the agent
    docs excepting the list itself, and the gate scripts that print or name ids.
    """
    files = [os.path.join(ROOT, "AGENTS.md")]
    files += [path for path in markdown_under(AGENTS_DOCS_DIR)
              if os.path.basename(path) != "invariants.md"]
    tests_dir = os.path.join(ROOT, "tests")
    for name in sorted(os.listdir(tests_dir)):
        if name.startswith("check_") and name.endswith(".sh"):
            files.append(os.path.join(tests_dir, name))
    # The two gate scripts print the ids through gate_run; gate_lib.sh carries
    # the parser's own documentation of the form.
    files += [os.path.join(tests_dir, script)
              for script in ("gate_lib.sh", "run_local_tests.sh",
                             "verify_windows.sh")]
    return files


class AgentDocTests(unittest.TestCase):
    def test_agent_docs_exist(self):
        self.assertTrue(os.path.isdir(AGENTS_DOCS_DIR),
                        "expected docs/agents/ to hold the agent docs")

    def test_referenced_paths_resolve(self):
        for path in agent_doc_files():
            name = os.path.relpath(path, ROOT)
            with open(path, encoding="utf-8") as doc:
                text = doc.read()
            for reference in references(text):
                if reference in OPTIONAL_REFERENCES:
                    continue
                with self.subTest(doc=name, reference=reference):
                    self.assertTrue(
                        resolves(path, reference),
                        f"{name}: references {reference!r}, which names no "
                        f"existing file")

    def test_agents_md_names_every_agent_doc(self):
        """AGENTS.md is the index; an unreferenced doc is unreachable by an agent."""
        with open(os.path.join(ROOT, "AGENTS.md"), encoding="utf-8") as agents:
            text = agents.read()
        named = set(references(text))
        for name in sorted(os.listdir(AGENTS_DOCS_DIR)):
            if not name.endswith(".md"):
                continue
            with self.subTest(doc=name):
                self.assertTrue(
                    any(os.path.basename(reference) == name for reference in named),
                    f"AGENTS.md does not reference docs/agents/{name}")

    def test_every_adr_is_named_by_a_pointer(self):
        """An ADR no index entry names is a decision nothing reads. The two
        layers an agent opens before a decision record — AGENTS.md and
        docs/agents/ — must each carry a pointer to every file under docs/adr/.
        """
        named = set()
        for path in [os.path.join(ROOT, "AGENTS.md")] + markdown_under(AGENTS_DOCS_DIR):
            with open(path, encoding="utf-8") as doc:
                named.update(os.path.basename(reference)
                             for reference in references(doc.read()))
        for path in markdown_under(ADR_DOCS_DIR):
            name = os.path.basename(path)
            with self.subTest(doc=name):
                self.assertIn(name, named,
                              f"docs/adr/{name} is named by neither AGENTS.md nor "
                              f"any file under docs/agents/")

    def test_invariant_ids_close_the_list(self):
        """The invariant list in docs/agents/invariants.md is the one source:
        every id cited by a doc or printed by a gate exists in it, and every row
        is cited by at least one place — no dangling cites, no orphan rows. The
        list itself cannot settle its own citations, so it stays out of the
        citing set."""
        with open(INVARIANT_DOC, encoding="utf-8") as doc:
            listed = INVARIANT_ROW.findall(doc.read())
        self.assertTrue(listed, "invariants.md must carry the numbered row list")
        self.assertEqual(len(listed), len(set(listed)),
                         "a duplicated invariant id in docs/agents/invariants.md")

        cited = set()
        for path in invariant_citing_files():
            with open(path, encoding="utf-8") as doc:
                cited.update(INVARIANT_TOKEN.findall(doc.read()))

        dangling = sorted(cited - set(listed))
        self.assertEqual([], dangling,
                         "ids cited without a row in docs/agents/invariants.md: "
                         + ", ".join(dangling))
        orphans = sorted(set(listed) - cited)
        self.assertEqual([], orphans,
                         "rows cited by nowhere: " + ", ".join(orphans))

    def test_agents_md_is_cited_by_heading_not_by_number(self):
        """The rules prose moved to the standing rules of docs/agents/code-review.md
        on 2026-10-30, and the citations naming AGENTS.md by section or line number
        went dangling in one commit, caught only by hand. Cite headings by name:
        numbers and lines are banned in every file that carries a citation, so the
        next move reddens this check instead of stranding references silently.
        """
        pattern = re.compile(r"AGENTS\.md`?\s*§|AGENTS\.md:\d")
        offenders = []
        for path in citation_scanned_files():
            with open(path, encoding="utf-8") as doc:
                for number, line in enumerate(doc, 1):
                    if pattern.search(line):
                        offenders.append(
                            f"{os.path.relpath(path, ROOT)}:{number}: {line.strip()}")
        self.assertEqual([], offenders,
                         "cite AGENTS.md headings by name, never by section or "
                         "line number")
    def test_glossary_terms_follow_the_format(self):
        """GLOSSARY.md is a glossary: every term is **Term**: + definition + _Avoid_."""
        path = os.path.join(ROOT, "GLOSSARY.md")
        if not os.path.isfile(path):
            self.skipTest("no GLOSSARY.md yet")
        with open(path, encoding="utf-8") as glossary:
            lines = glossary.read().splitlines()
        term = None
        for number, line in enumerate(lines, start=1):
            if line.startswith("**") and line.endswith("**:"):
                self._require_avoid(term, number)
                term = (number, line[2:-2], False)
            elif line.startswith("_Avoid_:"):
                self.assertIsNotNone(
                    term, f"GLOSSARY.md:{number}: _Avoid_ without a **Term**: header")
                term = None
            elif line and not line.startswith(("#", "_", " ")) and term is not None:
                if not term[2]:
                    term = (term[0], term[1], True)
        self._require_avoid(term, len(lines) + 1)

    @staticmethod
    def _require_avoid(term, seen_at):
        if term is not None:
            raise AssertionError(
                f"GLOSSARY.md:{term[0]}: term {term[1]!r} has no _Avoid_ line "
                f"before line {seen_at}")


if __name__ == "__main__":
    unittest.main()
