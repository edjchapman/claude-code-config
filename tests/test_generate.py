"""CLI tests for scripts/generate.py (ADR-0001).

The generator's CLI is its interface and therefore the test surface: every
test builds a fixture repo root, invokes the CLI as a subprocess, and asserts
on exit codes and resulting file bytes — never on internals.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fixtures import HOOK_ENTRY, canonical, make_fixture, make_readme_fixture, stage

REPO_ROOT = Path(__file__).resolve().parent.parent
GENERATE = REPO_ROOT / "scripts" / "generate.py"


def run_generate(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(GENERATE), "--root", str(root), *args],
        capture_output=True,
        text=True,
    )


def extract_region(text: str, name: str) -> str:
    begin = f"<!-- BEGIN GENERATED: {name} -->"
    end = f"<!-- END GENERATED: {name} -->"
    return text.split(begin, 1)[1].split(end, 1)[0]


class ReadmeCatalogs(unittest.TestCase):
    """The 'readme' target renders every catalog region from disk (issue #112)."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        make_readme_fixture(self.root)

    def readme(self) -> str:
        return (self.root / "README.md").read_text()

    def test_check_fails_stale_then_passes_after_write(self) -> None:
        check = run_generate(self.root, "--check")
        self.assertEqual(check.returncode, 1)
        self.assertIn("README.md", check.stdout + check.stderr)
        write = run_generate(self.root)
        self.assertEqual(write.returncode, 0, write.stdout + write.stderr)
        recheck = run_generate(self.root, "--check")
        self.assertEqual(recheck.returncode, 0, recheck.stdout + recheck.stderr)

    def test_catalogs_render_from_disk(self) -> None:
        run_generate(self.root, "--only", "readme")
        text = self.readme()
        self.assertIn("`@alpha-agent`", extract_region(text, "agents"))
        self.assertIn("Investigates alpha problems.", text)
        hooks = extract_region(text, "hooks")
        self.assertIn("PostCompact", hooks)
        self.assertIn("Restores state after compaction", hooks)
        self.assertIn("PostToolUse (Write\\|Edit)", hooks)
        self.assertIn("`2 specialist agents`", extract_region(text, "counts"))
        self.assertIn("`4 skills`", extract_region(text, "counts"))
        self.assertIn("`3 lifecycle hooks`", extract_region(text, "counts"))
        tree = extract_region(text, "repo-tree")
        self.assertIn("one.sh", tree)
        self.assertIn("two.sh", tree)
        self.assertIn("report.sh", tree)

    def test_who_can_invoke_is_derived_from_frontmatter(self) -> None:
        run_generate(self.root, "--only", "readme")
        workflow = extract_region(self.readme(), "workflow-skills")
        flow_row = next(line for line in workflow.splitlines() if "`/flow-skill`" in line)
        solo_row = next(line for line in workflow.splitlines() if "`/solo-skill`" in line)
        standup_row = next(line for line in workflow.splitlines() if "`/ccc-standup`" in line)
        self.assertIn("you or Claude", flow_row)
        self.assertIn("you only", solo_row)
        self.assertIn("you, Claude, or a schedule", standup_row)

    def test_skills_split_into_workflow_and_domain(self) -> None:
        run_generate(self.root, "--only", "readme")
        text = self.readme()
        self.assertIn("dom-skill", extract_region(text, "domain-skills"))
        self.assertNotIn("dom-skill", extract_region(text, "workflow-skills"))
        self.assertNotIn("flow-skill", extract_region(text, "domain-skills"))

    def test_hand_written_prose_is_preserved(self) -> None:
        run_generate(self.root, "--only", "readme")
        text = self.readme()
        self.assertIn("HAND-WRITTEN-TOP", text)
        self.assertIn("HAND-WRITTEN-BOTTOM", text)
        self.assertIn("| Flow it | `/flow-skill` |", text)

    def test_second_run_is_a_byte_level_noop(self) -> None:
        run_generate(self.root, "--only", "readme")
        first = (self.root / "README.md").read_bytes()
        second = run_generate(self.root, "--only", "readme")
        self.assertEqual(second.returncode, 0)
        self.assertEqual((self.root / "README.md").read_bytes(), first)

    def test_uncurated_skill_warns_without_failing(self) -> None:
        result = run_generate(self.root, "--only", "readme")
        self.assertEqual(result.returncode, 0)
        self.assertIn("dom-skill", result.stderr)
        self.assertIn("cheat-sheet", result.stderr)
        self.assertNotIn("'flow-skill'", result.stderr)
        check = run_generate(self.root, "--check", "--only", "readme")
        self.assertEqual(check.returncode, 0)

    def test_missing_marker_pair_is_a_named_error(self) -> None:
        readme = self.readme().replace("<!-- BEGIN GENERATED: agents -->", "")
        (self.root / "README.md").write_text(readme)
        result = run_generate(self.root, "--only", "readme")
        self.assertEqual(result.returncode, 1)
        self.assertIn("agents", result.stderr)

    def test_scheduled_skill_disabling_model_invocation_is_an_error(self) -> None:
        (self.root / "skills" / "ccc-standup" / "SKILL.md").write_text(
            "---\nname: ccc-standup\ndescription: Prepare a standup summary.\n"
            "disable-model-invocation: true\n---\nbody\n"
        )
        result = run_generate(self.root, "--check", "--only", "readme")
        self.assertEqual(result.returncode, 1)
        self.assertIn("scheduling invariant", result.stderr)
        self.assertIn("ccc-standup", result.stderr)

    def write_project_skill(self, name: str, extra_frontmatter: str = "") -> None:
        skill = self.root / ".claude" / "skills" / name / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text(
            f"---\nname: {name}\ndescription: Maintainer only.\n{extra_frontmatter}---\nbody\n"
        )
        stage(self.root)

    def test_scheduled_project_skill_disabling_model_invocation_is_an_error(self) -> None:
        """A routine-fired skill under .claude/skills/ is held to the same invariant (#182)."""
        self.write_project_skill("ccc-upstream-watch", "disable-model-invocation: true\n")
        result = run_generate(self.root, "--check", "--only", "readme")
        self.assertEqual(result.returncode, 1)
        self.assertIn("scheduling invariant", result.stderr)
        self.assertIn("ccc-upstream-watch", result.stderr)

    def test_scheduled_project_skill_is_checked_but_never_catalogued(self) -> None:
        self.write_project_skill("ccc-upstream-watch")
        result = run_generate(self.root, "--only", "readme")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("ccc-upstream-watch", self.readme())

    def test_user_only_skill_losing_its_flag_is_an_error(self) -> None:
        """The other half of the scheduling invariant (issue #115)."""
        (self.root / "skills" / "ccc-status").mkdir(parents=True)
        (self.root / "skills" / "ccc-status" / "SKILL.md").write_text(
            "---\nname: ccc-status\ndescription: Log a status line.\n---\nbody\n"
        )
        stage(self.root)
        result = run_generate(self.root, "--check", "--only", "readme")
        self.assertEqual(result.returncode, 1)
        self.assertIn("scheduling invariant", result.stderr)
        self.assertIn("ccc-status", result.stderr)

    def test_unrecognised_invocation_flag_is_an_error(self) -> None:
        (self.root / "skills" / "solo-skill" / "SKILL.md").write_text(
            "---\nname: solo-skill\ndescription: Solo only.\n"
            "disable-model-invocation: yes\n---\nbody\n"
        )
        result = run_generate(self.root, "--only", "readme")
        self.assertEqual(result.returncode, 1)
        self.assertIn("disable-model-invocation", result.stderr)

    def test_template_without_description_is_an_error(self) -> None:
        (self.root / "settings-templates" / "base.json").write_text(
            canonical({"_source": "base", "permissions": {}})
        )
        result = run_generate(self.root, "--only", "readme")
        self.assertEqual(result.returncode, 1)
        self.assertIn("_description", result.stderr)

    def test_untracked_primitive_stays_out_of_every_catalog(self) -> None:
        """A personal skill excluded via .git/info/exclude must never be committed."""
        (self.root / "skills" / "my-private-skill").mkdir()
        (self.root / "skills" / "my-private-skill" / "SKILL.md").write_text(
            "---\nname: my-private-skill\ndescription: Personal experiment.\n---\nbody\n"
        )
        (self.root / "agents" / "private-agent.md").write_text(
            "---\nname: private-agent\ndescription: Personal agent.\n---\nbody\n"
        )
        write = run_generate(self.root)
        self.assertEqual(write.returncode, 0, write.stdout + write.stderr)
        for path in ("README.md", "docs/architecture.md"):
            text = (self.root / path).read_text()
            self.assertNotIn("my-private-skill", text, path)
            self.assertNotIn("private-agent", text, path)
        self.assertIn("`2 specialist agents`", extract_region(self.readme(), "counts"))
        check = run_generate(self.root, "--check")
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

    def write_agent(self, name: str) -> None:
        (self.root / "agents" / f"{name}.md").write_text(
            f"---\nname: {name}\ndescription: Shares a skill's name.\n---\nbody\n"
        )

    def test_agent_and_skill_sharing_a_name_is_a_named_error(self) -> None:
        self.write_agent("dom-skill")
        stage(self.root)
        result = run_generate(self.root, "--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("name-collision invariant", result.stderr)
        self.assertIn("agents/dom-skill.md", result.stderr)
        self.assertIn("skills/dom-skill/SKILL.md", result.stderr)

    def test_name_collision_fails_whichever_target_runs(self) -> None:
        """Only the readme target renders agents, yet every catalog target enforces it."""
        self.write_agent("dom-skill")
        stage(self.root)
        for target in ("readme", "architecture"):
            with self.subTest(target=target):
                result = run_generate(self.root, "--check", "--only", target)
                self.assertEqual(result.returncode, 1)
                self.assertIn("name-collision invariant", result.stderr)

    def test_untracked_agent_sharing_a_skill_name_is_not_a_collision(self) -> None:
        """A local-only extra must not fail a check that CI, which never sees it, passes."""
        self.write_agent("dom-skill")
        result = run_generate(self.root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_hand_written_primitive_count_is_a_named_error(self) -> None:
        """No hand-written sentence states a count (issue #114's criterion, asserted)."""
        readme = self.readme().replace(
            "HAND-WRITTEN-TOP",
            "HAND-WRITTEN-TOP\n\nThere are two install modes.\n\nThis repo ships 4 skills.",
        )
        (self.root / "README.md").write_text(readme)
        result = run_generate(self.root, "--check", "--only", "readme")
        self.assertEqual(result.returncode, 1)
        self.assertIn("README.md:7", result.stderr)
        self.assertIn("4 skills", result.stderr)
        self.assertNotIn("install modes", result.stderr)

    def test_bare_count_referring_back_to_primitives_is_a_named_error(self) -> None:
        readme = self.readme().replace(
            "HAND-WRITTEN-TOP", "Prompt hooks cost; all three are opt-in."
        )
        (self.root / "README.md").write_text(readme)
        result = run_generate(self.root, "--check", "--only", "readme")
        self.assertEqual(result.returncode, 1)
        self.assertIn("all three are", result.stderr)

    def test_full_run_updates_both_targets(self) -> None:
        write = run_generate(self.root)
        self.assertEqual(write.returncode, 0)
        settings = json.loads((self.root / "settings.json").read_text())
        self.assertIn("PostCompact", settings["hooks"])
        self.assertIn("PostCompact", extract_region(self.readme(), "hooks"))


class ArchitectureReference(unittest.TestCase):
    """The 'architecture' target renders docs/architecture.md (issue #114)."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        make_readme_fixture(self.root)

    def architecture(self) -> str:
        return (self.root / "docs" / "architecture.md").read_text()

    def test_check_fails_stale_then_passes_after_write(self) -> None:
        check = run_generate(self.root, "--check", "--only", "architecture")
        self.assertEqual(check.returncode, 1)
        self.assertIn("architecture.md", check.stdout + check.stderr)
        write = run_generate(self.root, "--only", "architecture")
        self.assertEqual(write.returncode, 0, write.stdout + write.stderr)
        recheck = run_generate(self.root, "--check", "--only", "architecture")
        self.assertEqual(recheck.returncode, 0, recheck.stdout + recheck.stderr)

    def test_second_run_is_a_byte_level_noop(self) -> None:
        run_generate(self.root, "--only", "architecture")
        first = (self.root / "docs" / "architecture.md").read_bytes()
        second = run_generate(self.root, "--only", "architecture")
        self.assertEqual(second.returncode, 0)
        self.assertEqual((self.root / "docs" / "architecture.md").read_bytes(), first)

    def test_hand_written_prose_is_preserved(self) -> None:
        run_generate(self.root, "--only", "architecture")
        text = self.architecture()
        self.assertIn("ARCH-HAND-WRITTEN-TOP", text)
        self.assertIn("ARCH-HAND-WRITTEN-BOTTOM", text)

    def test_hook_rationale_is_projected_from_the_script_header(self) -> None:
        run_generate(self.root, "--only", "architecture")
        hooks = extract_region(self.architecture(), "arch-hooks")
        self.assertIn("it closes the loop pre-compaction only half-opened", hooks)
        self.assertNotIn("must not be projected", hooks)
        one = next(line for line in hooks.splitlines() if "one.sh" in line)
        self.assertNotIn("_Why:_", one)

    def test_a_wired_event_leaves_the_unwired_table(self) -> None:
        """The class of stale claim T4 exists to kill: PostCompact is wired here."""
        run_generate(self.root, "--only", "architecture")
        unwired = extract_region(self.architecture(), "arch-unwired-events")
        self.assertNotIn("`PostCompact`", unwired)
        self.assertIn("`SubagentStart`", unwired)
        self.assertIn("this repo wires 3 of them", unwired)

    def test_documented_event_count_is_derived_from_the_rendered_lists(self) -> None:
        """The count and the lists come from one declaration, so they cannot disagree."""
        run_generate(self.root, "--only", "architecture")
        unwired = extract_region(self.architecture(), "arch-unwired-events")
        count = int(re.search(r"documents \*\*(\d+)\*\* hook events", unwired).group(1))
        table_rows = [ln for ln in unwired.splitlines() if ln.startswith("| `")]
        self.assertEqual(count, 3 + len(table_rows))

    def test_wiring_an_undocumented_event_is_a_named_error(self) -> None:
        hooks = json.loads((self.root / "hooks" / "hooks.json").read_text())
        hooks["hooks"]["NoSuchEvent"] = [
            {"hooks": [{"type": "command", "command": "${X:-y}/scripts/hooks/one.sh"}]}
        ]
        (self.root / "hooks" / "hooks.json").write_text(canonical(hooks))
        result = run_generate(self.root, "--check", "--only", "architecture")
        self.assertEqual(result.returncode, 1)
        self.assertIn("NoSuchEvent", result.stderr)

    def test_unwired_hook_script_is_a_named_error(self) -> None:
        """Restores the coverage the retired mention-grep gave (issue #128)."""
        stray = self.root / "scripts" / "hooks" / "three.sh"
        stray.write_text("#!/usr/bin/env bash\n# Does something nobody wired\nset -u\n")
        stage(self.root)
        result = run_generate(self.root, "--check", "--only", "architecture")
        self.assertEqual(result.returncode, 1)
        self.assertIn("three.sh", result.stderr)
        self.assertIn("wired-coverage", result.stderr)

    def test_bound_script_that_is_not_executable_is_a_named_error(self) -> None:
        """The harness runs a bound script directly, so it fails each time it fires."""
        (self.root / "scripts" / "hooks" / "one.sh").chmod(0o644)
        result = run_generate(self.root, "--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("hook-integrity", result.stderr)
        self.assertIn("scripts/hooks/one.sh", result.stderr)
        self.assertIn("not executable", result.stderr)

    def test_binding_to_a_missing_script_is_a_named_error(self) -> None:
        (self.root / "scripts" / "hooks" / "two.sh").unlink()
        result = run_generate(self.root, "--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("hook-integrity", result.stderr)
        self.assertIn("scripts/hooks/two.sh", result.stderr)
        self.assertIn("does not exist", result.stderr)

    def test_bound_script_without_a_shebang_is_a_named_error(self) -> None:
        script = self.root / "scripts" / "hooks" / "two.sh"
        script.write_text("# Restores state after compaction\nset -u\n")
        result = run_generate(self.root, "--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("hook-integrity", result.stderr)
        self.assertIn("scripts/hooks/two.sh", result.stderr)
        self.assertIn("shebang", result.stderr)

    def test_declared_non_hook_script_is_exempt_and_catalogued(self) -> None:
        """statusline.sh lives beside the hooks by design; the exemption list says so."""
        (self.root / "scripts" / "hooks" / "statusline.sh").write_text(
            "#!/usr/bin/env bash\n# Renders the status line\nset -u\n"
        )
        stage(self.root)
        result = run_generate(self.root, "--only", "architecture")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        hooks = extract_region(self.architecture(), "arch-hooks")
        self.assertIn("`scripts/hooks/statusline.sh`", hooks)
        self.assertIn("Renders the status line", hooks)

    def test_a_set_settings_key_leaves_the_unset_list(self) -> None:
        run_generate(self.root, "--only", "architecture")
        text = self.architecture()
        self.assertIn("`autoMemoryEnabled`", extract_region(text, "arch-settings-keys"))
        self.assertNotIn("`autoMemoryEnabled`", extract_region(text, "arch-unset-settings-keys"))
        self.assertIn("`fastMode`", extract_region(text, "arch-unset-settings-keys"))

    def test_the_unset_list_says_it_is_curated_and_names_its_topics(self) -> None:
        """A bare list read as the whole settings reference, which it never was (issue #206)."""
        run_generate(self.root, "--only", "architecture")
        unset = extract_region(self.architecture(), "arch-unset-settings-keys")
        self.assertIn("curated, not the whole settings reference", unset)
        self.assertIn("Model and responses; Memory and context", unset)

    def test_verbatim_globs_survive_into_the_bullet_lists(self) -> None:
        """Unescaped `*` would render as emphasis and eat the glob."""
        run_generate(self.root, "--only", "architecture")
        skills = extract_region(self.architecture(), "arch-skills")
        self.assertIn("test\\_\\*, \\*.spec.\\*", skills)

    def test_rule_headings_with_metacharacters_survive_escaped(self) -> None:
        """The builder that missed escaping (issue #128): headings arrive verbatim from disk."""
        (self.root / "rules" / "demo-style.md").write_text(
            '---\npaths:\n  - "**/*.demo"\n---\n\n# Demo\n\n'
            "## snake_case names\n\n## The * wildcard\n"
        )
        run_generate(self.root, "--only", "architecture")
        rules = extract_region(self.architecture(), "arch-rules")
        self.assertIn("snake\\_case names, The \\* wildcard", rules)

    def test_settings_key_without_a_gloss_is_an_error(self) -> None:
        settings = json.loads((self.root / "settings.json").read_text())
        settings["someInventedKey"] = True
        (self.root / "settings.json").write_text(canonical(settings))
        result = run_generate(self.root, "--only", "architecture")
        self.assertEqual(result.returncode, 1)
        self.assertIn("someInventedKey", result.stderr)

    def test_skill_markers_are_derived_from_frontmatter(self) -> None:
        run_generate(self.root, "--only", "architecture")
        skills = extract_region(self.architecture(), "arch-skills")
        solo = next(line for line in skills.splitlines() if "`/solo-skill`" in line)
        standup = next(line for line in skills.splitlines() if "`/ccc-standup`" in line)
        self.assertIn("**User-only.**", solo)
        self.assertIn("**Schedulable**", standup)
        self.assertIn("issue #51", standup)

    def test_full_run_updates_every_destination(self) -> None:
        result = run_generate(self.root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("`report.sh`", extract_region(self.architecture(), "arch-cli-scripts"))
        self.assertIn("`demo-style`", extract_region(self.architecture(), "arch-rules"))


class StaleHooksBlock(unittest.TestCase):
    """A settings.json hooks block that lags hooks/hooks.json."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        make_fixture(
            self.root,
            settings_hooks={"SessionStart": HOOK_ENTRY},
            source_hooks={"SessionStart": HOOK_ENTRY, "SessionEnd": HOOK_ENTRY},
        )

    def test_check_fails_naming_the_stale_file(self) -> None:
        result = run_generate(self.root, "--check", "--only", "settings-hooks")
        self.assertEqual(result.returncode, 1)
        self.assertIn("settings.json", result.stdout + result.stderr)

    def test_write_mode_fixes_then_check_passes(self) -> None:
        write = run_generate(self.root, "--only", "settings-hooks")
        self.assertEqual(write.returncode, 0)
        updated = json.loads((self.root / "settings.json").read_text())
        self.assertIn("SessionEnd", updated["hooks"])
        check = run_generate(self.root, "--check", "--only", "settings-hooks")
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)


class PreservationAndIdempotency(unittest.TestCase):
    """Non-hooks content survives byte-for-byte; regeneration converges."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        make_fixture(
            self.root,
            settings_hooks={},
            source_hooks={"SessionStart": HOOK_ENTRY},
        )

    def test_only_the_hooks_block_changes(self) -> None:
        before = json.loads((self.root / "settings.json").read_text())
        run_generate(self.root, "--only", "settings-hooks")
        after_text = (self.root / "settings.json").read_text()
        after = json.loads(after_text)
        self.assertEqual(after["hooks"], {"SessionStart": HOOK_ENTRY})
        before["hooks"] = {"SessionStart": HOOK_ENTRY}
        self.assertEqual(after_text, canonical(before))

    def test_second_run_is_a_byte_level_noop(self) -> None:
        run_generate(self.root, "--only", "settings-hooks")
        first = (self.root / "settings.json").read_bytes()
        second_run = run_generate(self.root, "--only", "settings-hooks")
        self.assertEqual(second_run.returncode, 0)
        self.assertIn("up to date", second_run.stdout)
        self.assertEqual((self.root / "settings.json").read_bytes(), first)

    def test_in_sync_fixture_passes_check_untouched(self) -> None:
        run_generate(self.root, "--only", "settings-hooks")
        before = (self.root / "settings.json").read_bytes()
        check = run_generate(self.root, "--check", "--only", "settings-hooks")
        self.assertEqual(check.returncode, 0)
        self.assertEqual((self.root / "settings.json").read_bytes(), before)


class CliContract(unittest.TestCase):
    """Interface details a caller (pre-commit, CI, a human) relies on."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def test_only_selects_a_known_target(self) -> None:
        make_fixture(self.root, settings_hooks={}, source_hooks={"SessionStart": HOOK_ENTRY})
        result = run_generate(self.root, "--only", "settings-hooks")
        self.assertEqual(result.returncode, 0)
        updated = json.loads((self.root / "settings.json").read_text())
        self.assertIn("SessionStart", updated["hooks"])

    def test_unknown_target_is_rejected(self) -> None:
        result = run_generate(self.root, "--only", "no-such-target")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no-such-target", result.stderr)

    def test_missing_source_fails_with_a_named_error(self) -> None:
        (self.root / "settings.json").write_text(canonical({"hooks": {}}))
        result = run_generate(self.root, "--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("hooks.json", result.stderr)


if __name__ == "__main__":
    unittest.main()
