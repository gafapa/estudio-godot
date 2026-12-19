#!/usr/bin/env python3
"""Local regression tests. Real Godot/export/device qualification is separate."""
import ast
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.dont_write_bytecode = True
# Engines the user has open must not change results; real guard behavior is covered with stubs.
os.environ["GODOT_PROCESS_PATTERN"] = "^studio-regression-no-such-engine$"
# A real studio session holding the shared machine lease must not stall simulated engine runs.
_LEASE_DIRECTORY = tempfile.TemporaryDirectory(prefix="studio-lease-")
os.environ["GODOT_MACHINE_LOCK"] = (Path(_LEASE_DIRECTORY.name) / "machine-engine.lock").as_posix()
# Machine memory must not change results; tests that exercise the memory wait set their own limit.
os.environ["GODOT_MIN_FREE_MB"] = "0"
ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "assets/plantilla"
BASH = shutil.which("bash")
if not BASH and os.name == "nt" and shutil.which("git"):
    BASH = str(Path(shutil.which("git")).parent.parent / "bin/bash.exe")


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


INSTALLER = load_module("studio_installer", ROOT / "scripts/instalar.py")
PARSER = load_module("test_log_parser", TEMPLATE / "tools/parse_test_log.py")
ZONE = load_module("zone_checker", TEMPLATE / "tools/check_zone.py")
ANDROID = load_module("android_smoke", TEMPLATE / "tools/android_smoke.py")
CODEX = load_module("codex_profiles", ROOT / "scripts/generate_codex_agents.py")
CACHE = load_module("validation_cache_tests", TEMPLATE / "tools/validation_cache.py")
METRICS = load_module("workflow_metrics_tests", TEMPLATE / "tools/workflow_metrics.py")
IDLE = load_module("idle_godot_tests", TEMPLATE / "tools/wait_for_godot.py")
OWNED = load_module("owned_process_tests", ROOT / "scripts/test_owned_godot.py")
OwnedProcessTests = OWNED.OwnedProcessTests


class QuietEngineTests(unittest.TestCase):
    def test_bounded_hidden_command_preserves_output_and_exit_code(self):
        result = subprocess.run([sys.executable, str(TEMPLATE / "tools/run_bounded.py"), "15",
                                 sys.executable, "-c", "import sys; print('hidden-output-ok'); sys.exit(7)"],
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 7, result.stdout + result.stderr)
        self.assertIn("hidden-output-ok", result.stdout)

    def test_wait_yields_to_other_engines_and_never_terminates_them(self):
        states = iter([[{"ProcessId": 42, "Name": "Godot.exe"}], []])
        pauses = []
        self.assertTrue(IDLE.wait_for_idle(10, detect=lambda: next(states), now=lambda: 0, pause=pauses.append))
        self.assertEqual(pauses, [5])
        now = [0]
        def pause(seconds):
            now[0] += seconds
        self.assertFalse(IDLE.wait_for_idle(2, detect=lambda: [{"ProcessId": 42, "Name": "Godot.exe"}],
                                           now=lambda: now[0], pause=pause))
        self.assertEqual(now[0], 2)

    def test_memory_wait_defers_without_touching_anything(self):
        self.assertTrue(IDLE.wait_for_memory(0, 10, measure=lambda: 1))
        self.assertTrue(IDLE.wait_for_memory(512, 10, measure=lambda: None))
        readings = iter([100, 900])
        pauses = []
        self.assertTrue(IDLE.wait_for_memory(512, 10, measure=lambda: next(readings), now=lambda: 0, pause=pauses.append))
        self.assertEqual(pauses, [5])
        now = [0]
        def pause(seconds):
            now[0] += seconds
        self.assertFalse(IDLE.wait_for_memory(512, 7, measure=lambda: 100, now=lambda: now[0], pause=pause))
        self.assertEqual(now[0], 7)
        measured = IDLE.available_megabytes()
        if os.name == "nt" or Path("/proc/meminfo").exists():
            self.assertIsInstance(measured, int)
            self.assertGreater(measured, 0)

    def test_memory_limit_exit_codes(self):
        script = str(TEMPLATE / "tools/wait_for_godot.py")
        for limit, code, text in (("99999999", 4, "GODOT_LOW_MEMORY"), ("abc", 2, "GODOT_MIN_FREE_MB"), ("0", 0, "")):
            with self.subTest(limit=limit):
                result = subprocess.run([sys.executable, script, "--timeout", "0"], capture_output=True, text=True, timeout=60,
                                        env=dict(os.environ, GODOT_MIN_FREE_MB=limit))
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertIn(text, result.stderr)

    @unittest.skipUnless(os.name == "nt", "Windows process inventory")
    def test_invalid_process_inventory_fails_closed(self):
        for output in ('{}', '[{"ProcessId":true,"Name":"Godot.exe"}]', 'not json'):
            with self.subTest(output=output), patch.object(IDLE.shutil, "which", return_value="powershell.exe"), patch.object(IDLE.subprocess, "run", return_value=SimpleNamespace(stdout=output)):
                with self.assertRaises((ValueError, RuntimeError)):
                    IDLE.inventory()


class EvidenceTests(unittest.TestCase):
    def test_fingerprint_tracks_tools_packages_relevant_environment_and_ignores_shell_transport(self):
        with tempfile.TemporaryDirectory(prefix="studio-fingerprint-") as temporary:
            root = Path(temporary)
            (root / "tools").mkdir()
            tool = root / "tools/ci.sh"
            tool.write_text("first", encoding="utf-8")
            package = SimpleNamespace(metadata={"Name": "test-dependency"}, version="1", read_text=lambda _: "record-1")
            settings = {"GODOT_TEST_MODE": "private", "TOKEN": "a"}
            with patch.object(CACHE.shutil, "which", return_value=sys.executable), patch.object(CACHE.importlib.metadata, "distributions", return_value=[package]):
                first = CACHE.fingerprint(root, "sha", BASH, settings)
                self.assertIsNotNone(first)
                self.assertNotIn("private", first)
                # Git hooks and other shells change transport variables; reuse must survive them.
                transport = {**settings, "TOKEN": "b", "SHLVL": "3", "PWD": "/other", "PATH": "/hook:/bin",
                             "TEMP": "/tmp", "GIT_EXEC_PATH": "/git-core", "GIT_PREFIX": ""}
                self.assertEqual(first, CACHE.fingerprint(root, "sha", BASH, transport))
                self.assertNotEqual(first, CACHE.fingerprint(root, "sha", BASH, {**settings, "GODOT_TEST_MODE": "changed"}))
                self.assertNotEqual(first, CACHE.fingerprint(root, "sha", BASH, {**settings, "TEST_TIMEOUT": "5"}))
                self.assertNotEqual(first, CACHE.fingerprint(root, "other-sha", BASH, settings))
                self.assertIsNone(CACHE.fingerprint(root, "sha", BASH, {"BASH_ENV": "/external"}))
                package.version = "2"
                self.assertNotEqual(first, CACHE.fingerprint(root, "sha", BASH, settings))
                package.version = "1"
                tool.write_text("second", encoding="utf-8")
                self.assertNotEqual(first, CACHE.fingerprint(root, "sha", BASH, settings))

    def test_check_inputs_ignore_unrelated_paths(self):
        def tree(**blobs):
            return [f"100644 blob {blob}\t{path}" for path, blob in blobs.items()]
        base = {"src/player.gd": "a", "data/items.json": "b", "docs/PLAN.md": "c", "README.md": "d",
                "tools/test.sh": "e", "project.godot": "f", "assets/hero.png": "g"}
        def keys(paths):
            entries = tree(**paths)
            return {check: CACHE.check_key("base", check, CACHE.check_inputs(entries, check)) for check in CACHE.CHECKS}
        original = keys(base)
        changed = lambda path: {check for check, key in keys({**base, path: "z"}).items() if key != original[check]}
        self.assertEqual(changed("docs/PLAN.md"), set())
        self.assertEqual(changed("README.md"), set())
        self.assertEqual(changed("src/player.gd"), {"lint", "tests"})
        self.assertEqual(changed("data/items.json"), {"data", "tests"})
        self.assertEqual(changed("assets/hero.png"), {"tests"})
        self.assertEqual(changed("project.godot"), {"tests"})
        self.assertEqual(changed("tools/test.sh"), {"lint", "data", "tests"})
        # Unknown nested Markdown may be read by the game, so it still counts for tests.
        self.assertEqual(changed("assets/credits.md"), {"tests"})

    def test_receipts_reject_missing_corrupt_expired_or_failed_evidence(self):
        with tempfile.TemporaryDirectory(prefix="studio-evidence-") as temporary:
            base = Path(temporary)
            directory = base / "cache"
            log = base / "ci.log"
            log.write_text("CI_LOCAL_OK\n", encoding="utf-8")
            CACHE.save_receipt(directory, "key", "tests", "sha", log)
            self.assertIsNotNone(CACHE.load_receipt(directory, "key", "tests"))
            self.assertIsNone(CACHE.load_receipt(directory, "key", "lint"))
            path = directory / "key.json"
            original = json.loads(path.read_text(encoding="utf-8"))
            for change in ({"completed_at": 0}, {"completed_at": CACHE.time.time() + 500},
                           {"returncode": 1}, {"key": "different"}, {"check": "lint"}, {"log": "../outside.log"}):
                path.write_text(json.dumps({**original, **change}), encoding="utf-8")
                self.assertIsNone(CACHE.load_receipt(directory, "key", "tests"))
            path.write_text(json.dumps(original), encoding="utf-8")
            log.write_text("Changed evidence", encoding="utf-8")
            self.assertIsNone(CACHE.load_receipt(directory, "key", "tests"))
            log.unlink()
            self.assertIsNone(CACHE.load_receipt(directory, "key", "tests"))
            path.write_text("not json", encoding="utf-8")
            self.assertIsNone(CACHE.load_receipt(directory, "key", "tests"))

    def test_local_metrics_report_measured_phases_and_reject_invalid_times(self):
        with tempfile.TemporaryDirectory(prefix="studio-metrics-") as temporary:
            root = Path(temporary)
            METRICS.record(root, "validation", 2, "T-1", cache_hit=True)
            METRICS.record(root, "review", 3, "T-1")
            METRICS.record(root, "escaped_defect", 0, "BUG-1", "failed")
            report = METRICS.summarize(root)
            self.assertEqual(report["seconds_by_phase"], {"validation": 2, "review": 3, "escaped_defect": 0})
            self.assertEqual(report["cache_hits"], 1)
            self.assertEqual(report["escaped_defects"], 1)
            for seconds in (-1, float("inf"), float("nan")):
                with self.assertRaises(ValueError):
                    METRICS.record(root, "review", seconds)


class CodexProfileTests(unittest.TestCase):
    def test_generated_profiles_cover_roles_and_are_current(self):
        profiles = CODEX.render_profiles()
        paths = {path.stem: path for path in (TEMPLATE / ".codex/agents").glob("*.toml")}
        self.assertEqual(paths.keys(), profiles.keys())
        for role, content in profiles.items():
            with self.subTest(role=role):
                self.assertEqual(paths[role].read_text(encoding="utf-8"), content)

    def test_codex_schema_models_and_role_instructions(self):
        try:
            import tomllib
        except ImportError:
            self.skipTest("TOML parsing requires Python 3.11+; generator supports Python 3.10")
        for role, content in CODEX.render_profiles().items():
            with self.subTest(role=role):
                profile = tomllib.loads(content)
                self.assertEqual(profile["name"], role)
                self.assertIsInstance(profile["description"], str)
                self.assertIn(profile["model"], ("gpt-6.1-sol", "gpt-6-luna"))
                self.assertIn(profile["model_reasoning_effort"], ("medium", "low"))
                self.assertIn("AGENTS.md", profile["developer_instructions"])
                self.assertIn("Allowed paths", profile["developer_instructions"])
                self.assertNotIn("tools", profile)
                self.assertNotIn("sandbox_mode", profile)

    def test_authoring_roles_are_skills_and_isolation_roles_stay_subagents(self):
        import yaml
        authoring = {"arquitecto": "contratos", "disenador-juego": "diseno", "ingeniero": "implementar", "artista-tecnico": "arte"}
        profiles = CODEX.render_profiles()
        for path in (TEMPLATE / ".claude/agents").glob("*.md"):
            with self.subTest(role=path.stem):
                metadata = yaml.safe_load(path.read_text(encoding="utf-8").split("---", 2)[1])
                skills = metadata.get("skills") or []
                self.assertEqual(skills, [authoring[path.stem]] if path.stem in authoring else [])
                for skill in skills:
                    body = (TEMPLATE / ".claude/skills" / skill / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[2].strip()
                    self.assertIn("## Delivery", body)
                    self.assertIn(json.dumps(body)[1:-1], profiles[path.stem], "Codex profiles must inline the role skill")

    def test_missing_preloaded_skill_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="studio-missing-skill-") as temporary:
            template = Path(temporary)
            shutil.copytree(TEMPLATE / ".claude/agents", template / ".claude/agents")
            with self.assertRaises(ValueError):
                CODEX.render_profiles(template)

    def test_unassigned_role_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="studio-unassigned-role-") as temporary:
            template = Path(temporary)
            shutil.copytree(TEMPLATE / ".claude/agents", template / ".claude/agents")
            (template / ".claude/agents/new-role.md").write_text("Unassigned", encoding="utf-8")
            with self.assertRaises(ValueError):
                CODEX.render_profiles(template)


class ConfigurationTests(unittest.TestCase):
    def test_legacy_and_english_configuration_match(self):
        legacy = INSTALLER.configuration_values({"juego": "Test Game", "godot_version": "4.7.2", "modo": "automático"})
        english = INSTALLER.configuration_values({"game": "Test Game", "godot_version": "4.7.2", "mode": "automatic"})
        self.assertEqual(legacy, english)

    def test_invalid_configuration_is_rejected(self):
        for extra in ({"view_w": -1}, {"view_h": True}, {"dimension": "bad"}, {"mode": "bad"}, {"renderer": "bad"}, {"shot_res": "1x1;touch bad"}, {"executable": "../bad"}, {"package": "bad"}, {"game": "line\nbreak"}, {"unknown": 1}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                INSTALLER.configuration_values({"game": "Test", "godot_version": "4.7.2", **extra})

    def test_name_escaping_round_trips(self):
        name = 'The "Quoted" \\ Game'
        values = INSTALLER.configuration_values({"game": name, "godot_version": "4.7.2"})
        rendered = INSTALLER.render_template('config/name="{{GAME_NAME}}"', values, '.godot')
        self.assertEqual(json.loads(rendered.split('=', 1)[1]), name)


class MetadataTests(unittest.TestCase):
    def test_all_frontmatter_parses(self):
        import yaml
        for path in ROOT.rglob("*.md"):
            text = path.read_text(encoding="utf-8")
            if text.startswith("---\n"):
                with self.subTest(path=str(path.relative_to(ROOT))):
                    metadata = yaml.safe_load(text.split("---", 2)[1])
                    self.assertIsInstance(metadata["name"], str)
                    self.assertIsInstance(metadata["description"], str)

    def test_python_syntax(self):
        for path in ROOT.rglob("*.py"):
            with self.subTest(path=str(path.relative_to(ROOT))):
                ast.parse(path.read_text(encoding="utf-8"), filename=str(path))

    def test_bash_syntax_and_lf(self):
        self.assertTrue(BASH, "Git Bash is required for regression testing")
        for path in [*ROOT.rglob("*.sh"), TEMPLATE / "tools/hooks/pre-push"]:
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertNotIn(b"\r", path.read_bytes())
                result = subprocess.run([BASH, "-n", str(path)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)


class TextFileTests(unittest.TestCase):
    def test_text_sources_are_utf8_without_control_bytes(self):
        # A raw NUL (e.g. a written "\0" escape that became a byte) makes Git treat docs as binary.
        suffixes = {".md", ".gd", ".sh", ".py", ".toml", ".json", ".html", ".css", ".js", ".yml", ".cfg", ".godot", ".tscn"}
        allowed = {9, 10, 13}
        for path in sorted(ROOT.rglob("*")):
            if path.suffix not in suffixes or not path.is_file():
                continue
            if any(part in (".git", "__pycache__", "downloads", "addons", "out") for part in path.relative_to(ROOT).parts):
                continue
            data = path.read_bytes()
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                data.decode("utf-8")
                self.assertFalse([byte for byte in data if byte < 32 and byte not in allowed])


class PatternGuideTests(unittest.TestCase):
    def test_guide_examples_pass_project_format_and_lint(self):
        import re
        guide = (TEMPLATE / "docs/guides/gdscript-patterns.md").read_text(encoding="utf-8")
        blocks = re.findall(r"```gdscript\n(.*?)```", guide, re.DOTALL)
        self.assertGreaterEqual(len(blocks), 7)
        with tempfile.TemporaryDirectory(prefix="studio-patterns-") as temporary:
            root = Path(temporary)
            shutil.copy(TEMPLATE / "gdlintrc", root / "gdlintrc")
            files = []
            for index, block in enumerate(blocks):
                path = root / f"example_{index}.gd"
                path.write_text(block, encoding="utf-8", newline="\n")
                files.append(str(path))
            for module in (["gdtoolkit.formatter", "--check"], ["gdtoolkit.linter"]):
                with self.subTest(tool=module[0]):
                    result = subprocess.run([sys.executable, "-m", *module, *files], cwd=root, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class TestLogTests(unittest.TestCase):
    summary = "Overall Summary: 2 test cases | 0 errors | 0 failures | 0 skipped | 0 orphans\n"

    def test_healthy_suite_and_documented_warning_code(self):
        self.assertTrue(PARSER.evaluate(self.summary, 0)[0])
        self.assertTrue(PARSER.evaluate(self.summary, 101)[0])

    def test_empty_discovery_never_hides_failure(self):
        for code in (0, 2, 100, 101, 124):
            self.assertFalse(PARSER.evaluate("No test cases found", code)[0])

    def test_failed_empty_malformed_and_skipped_suites(self):
        for text, code in ((self.summary, 2), (self.summary.replace("2 test cases", "0 test cases"), 0), (self.summary.replace("0 skipped", "2 skipped"), 0), (self.summary.replace("0 orphans", "1 orphans"), 101), ("Overall Summary: nonsense", 0), (self.summary + "SCRIPT ERROR: bad", 0), ("ERROR: invalid debugger port\n" + self.summary, 0)):
            with self.subTest(text=text, code=code):
                self.assertFalse(PARSER.evaluate(text, code)[0])


class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="studio-regression-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.project = self.base / "project"
        self.config = self.base / "config.json"
        self.config.write_text(json.dumps({"game": "Test Game", "godot_version": "4.7.2"}), encoding="utf-8")
        self.install()
        self.git("config", "user.name", "Local Regression")
        self.git("config", "user.email", "local@example.invalid")

    def command(self, *arguments, input=None, environment=None, timeout=30):
        return subprocess.run(list(arguments), cwd=self.project, input=input, capture_output=True, text=True, timeout=timeout, env=environment)

    def git(self, *arguments):
        result = self.command("git", *arguments)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def install(self, *arguments):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/instalar.py"), "--config", str(self.config), "--destination", str(self.project), *arguments], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def stub_ci(self):
        # Observe actual snapshot content, cleanliness and SHA.
        (self.project / "tools/ci.sh").write_text('''#!/usr/bin/env bash
set -eu
if [ "${2:-}" = --commit ]; then
  exec "${PYTHON:-python}" tools/validate_commit.py --commit "$3" --quick
fi
[ -z "$(git status --porcelain)" ] || exit 20
SHA="$(git rev-parse HEAD)"
if [ -n "${VALIDATION_LOG:-}" ]; then printf '%s\\n' "$SHA" >> "$VALIDATION_LOG"; fi
if [ -f behavior.txt ]; then cat behavior.txt; grep -q '^good$' behavior.txt; fi
sleep "${VALIDATION_DELAY:-0}"
''', encoding="utf-8", newline="\n")

    def cache_environment(self):
        environment = dict(os.environ, GODOT=sys.executable, VALIDATION_LOG=str(self.base / "runs.log"))
        for name in ("BASH_ENV", "ENV", "PYTHONPATH", "PYTHONHOME", "LD_PRELOAD", "LD_LIBRARY_PATH"):
            environment.pop(name, None)
        return environment

    def test_machine_evidence_reuse_fresh_and_damaged_log(self):
        self.stub_ci()
        sha = self.commit("cache baseline")
        environment = self.cache_environment()
        command = (sys.executable, "tools/validate_commit.py", "--commit", sha, "--quick")
        first = self.command(*command, environment=environment)
        second = self.command(*command, environment=environment)
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        self.assertIn("cached=true", second.stdout)
        self.assertEqual((self.base / "runs.log").read_text().splitlines(), [sha])
        fresh = self.command(*command, "--fresh", environment=environment)
        self.assertEqual(fresh.returncode, 0, fresh.stdout + fresh.stderr)
        self.assertIn("cached=false", fresh.stdout)
        receipt = next((self.project / "tools/out/validation/cache").glob("*.json"))
        record = json.loads(receipt.read_text(encoding="utf-8"))
        log = self.project / "tools/out/validation" / record["log"]
        log.write_text("corrupt", encoding="utf-8")
        retried = self.command(*command, environment=environment)
        self.assertEqual(retried.returncode, 0, retried.stdout + retried.stderr)
        self.assertIn("cached=false", retried.stdout)
        self.assertEqual(len((self.base / "runs.log").read_text().splitlines()), 3)
        metrics = METRICS.summarize(self.project)
        self.assertEqual(metrics["cache_hits"], 1)
        self.assertEqual(metrics["events_by_phase"]["validation"], 4)

    def test_failed_fresh_execution_invalidates_older_success(self):
        self.stub_ci()
        ci = self.project / "tools/ci.sh"
        ci.write_text(ci.read_text(encoding="utf-8") + '\n[ ! -f "$VALIDATION_FAIL_FLAG" ]\n', encoding="utf-8", newline="\n")
        sha = self.commit("flaky external fixture")
        flag = self.base / "fail.flag"
        environment = {**self.cache_environment(), "VALIDATION_FAIL_FLAG": str(flag)}
        command = (sys.executable, "tools/validate_commit.py", "--commit", sha, "--quick")
        first = self.command(*command, environment=environment)
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        flag.touch()
        failed = self.command(*command, "--fresh", environment=environment)
        retry = self.command(*command, environment=environment)
        self.assertNotEqual(failed.returncode, 0)
        self.assertNotEqual(retry.returncode, 0)
        self.assertNotIn("cached=true", retry.stdout)

    def test_ci_wrapper_forwards_fresh_and_full_ci_never_uses_quick_cache(self):
        for name in ("lint.sh", "validate_data.sh", "test.sh", "export.sh", "pc_smoke.sh"):
            (self.project / "tools" / name).write_text(
                f'#!/usr/bin/env bash\nprintf "%s\\n" "{name}" >> "$VALIDATION_LOG"\n', encoding="utf-8", newline="\n")
        sha = self.commit("simulated full CI")
        environment = self.cache_environment()
        command = (BASH, "tools/ci.sh", "--quick", "--commit", sha)
        for arguments, cached in ((command, False), (command, True), ((*command, "--fresh"), False)):
            result = self.command(*arguments, environment=environment)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn(f"cached={str(cached).lower()}", result.stdout)
        for _ in range(2):
            result = self.command(BASH, "tools/ci.sh", "--commit", sha, environment=environment)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("cached=false", result.stdout)
        commands = (self.base / "runs.log").read_text().splitlines()
        self.assertEqual(commands.count("test.sh"), 4)
        self.assertEqual(commands.count("export.sh"), 4)

    def test_cache_invalidates_tools_environment_sha_and_never_reuses_failures(self):
        self.stub_ci()
        (self.project / "behavior.txt").write_text("good\n", encoding="utf-8")
        sha = self.commit("good cache baseline")
        environment = self.cache_environment()
        command = (sys.executable, "tools/validate_commit.py", "--commit", sha, "--quick")
        for extra in ({}, {"GODOT_CACHE_TEST_CONTEXT": "changed"}):
            result = self.command(*command, environment={**environment, **extra})
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("cached=false", result.stdout)
        (self.project / "tools/context.txt").write_text("changed tool", encoding="utf-8")
        result = self.command(*command, environment=environment)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("cached=false", result.stdout)
        (self.project / "behavior.txt").write_text("bad\n", encoding="utf-8")
        failed_sha = self.commit("bad new commit")
        for _ in range(2):
            result = self.command(sys.executable, "tools/validate_commit.py", "--commit", failed_sha, "--quick", environment=environment)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("cached=true", result.stdout)
        self.assertEqual((self.base / "runs.log").read_text().splitlines(), [sha, sha, sha, failed_sha, failed_sha])

    def test_unchanged_checks_are_reused_across_commits_and_git_hooks(self):
        ci = self.project / "tools/ci.sh"
        ci.write_text('''#!/usr/bin/env bash
set -eu
printf '%s\n' "${CI_ONLY:-all}" >> "$VALIDATION_LOG"
: > "$CI_RESULT_FILE"
for CHECK in lint data tests; do
  case ",${CI_ONLY:-$CHECK}," in *",$CHECK,"*) echo "$CHECK ok" >> "$CI_RESULT_FILE" ;; esac
done
''', encoding="utf-8", newline="\n")
        (self.project / "data").mkdir(exist_ok=True)
        (self.project / "data/items.json").write_text("[]\n", encoding="utf-8")
        first = self.commit("code baseline")
        environment = self.cache_environment()
        validate = lambda sha, extra=None: self.command(sys.executable, "tools/validate_commit.py", "--commit", sha, "--quick",
                                                       environment={**environment, **(extra or {})})
        self.assertEqual(validate(first).returncode, 0)
        (self.project / "docs/notes.md").write_text("Only documentation\n", encoding="utf-8")
        docs = self.commit("docs only")
        result = validate(docs)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("cached=true", result.stdout)
        (self.project / "data/items.json").write_text('[{"id": "sword"}]\n', encoding="utf-8")
        data = self.commit("data only")
        result = validate(data)
        self.assertIn("CI_REUSED lint", result.stdout)
        # A pre-push hook runs with extra Git variables and a different PATH and temp directory.
        hook = {"GIT_EXEC_PATH": "/git-core", "GIT_PREFIX": "", "TEMP": "/tmp", "SHLVL": "9",
                "PATH": os.pathsep.join(("/hook-only", environment.get("PATH", "")))}
        result = validate(data, hook)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("cached=true", result.stdout)
        self.assertEqual((self.base / "runs.log").read_text().splitlines(), ["lint,data,tests", "data,tests"])

    def test_cached_ci_does_not_skip_changed_zone_policy(self):
        self.stub_ci()
        ticket = self.project / "docs/backlog/cache.md"
        ticket.write_text("### CACHE-01 - Behavior\n- **Allowed paths:** `behavior.txt`\n", encoding="utf-8")
        self.commit("zone baseline")
        (self.project / "behavior.txt").write_text("good\n", encoding="utf-8")
        sha = self.commit("zone behavior")
        base = self.git("rev-parse", "HEAD~1")
        environment = self.cache_environment()
        command = (sys.executable, "tools/validate_commit.py", "--commit", sha, "--quick", "--ticket", "CACHE-01", "--base", base)
        first = self.command(*command, environment=environment)
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        ticket.write_text("### CACHE-01 - Behavior\n- **Allowed paths:** `other.txt`\n", encoding="utf-8")
        rejected = self.command(*command, environment=environment)
        self.assertNotEqual(rejected.returncode, 0, rejected.stdout + rejected.stderr)
        self.assertNotIn("cached=true", rejected.stdout)

    def test_focused_checks_preserve_test_target_and_fail_closed(self):
        for name in ("lint.sh", "validate_data.sh"):
            (self.project / "tools" / name).write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8", newline="\n")
        test = self.project / "tools/test.sh"
        test.write_text('#!/usr/bin/env bash\n[ "$1" = tests/unit/game ]\n', encoding="utf-8", newline="\n")
        result = self.command(BASH, "tools/dev_check.sh", "tests/unit/game")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("DEV_CHECK_ONLY", result.stdout)
        test.write_text("#!/usr/bin/env bash\nexit 9\n", encoding="utf-8", newline="\n")
        failed = self.command(BASH, "tools/dev_check.sh", "tests/unit/game")
        self.assertEqual(failed.returncode, 9)
        self.assertNotIn("DEV_CHECK_ONLY", failed.stdout)

    def test_engine_guard_defaults_headless_and_releases_lease_during_gap(self):
        engine = self.project / "fake-engine.sh"
        engine.write_text('#!/usr/bin/env bash\n[ "$1" = --headless ] || exit 81\necho GUARDED_HELPER_OK\n', encoding="utf-8", newline="\n")
        engine.chmod(engine.stat().st_mode | 0o111)
        lock = self.base / "shared-machine.lock"
        environment = dict(os.environ, GODOT_REAL=engine.as_posix(), GODOT_MACHINE_LOCK=lock.as_posix(), GODOT_YIELD_SECONDS="2", GODOT_IDLE_WAIT="0")
        started = __import__("time").monotonic()
        result = self.command(BASH, "tools/godot_guarded.sh", environment=environment, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("GUARDED_HELPER_OK", result.stdout)
        self.assertIn("GODOT_OWNED_CLEANUP_OK", result.stderr)
        self.assertIn("active=0", result.stderr)
        self.assertIn("GODOT_YIELD: 2s", result.stderr)
        self.assertGreaterEqual(__import__("time").monotonic() - started, 2)
        self.assertFalse(lock.exists())
        self.assertFalse(Path(str(lock) + ".reap").exists())
        environment["GODOT_YIELD_SECONDS"] = "0"
        rejected = self.command(BASH, "tools/godot_guarded.sh", environment=environment)
        self.assertEqual(rejected.returncode, 2)

    def test_reinstall_preserves_files_and_hooks(self):
        scene = self.project / "src/game/main.gd"
        scene.write_text("custom\n", encoding="utf-8")
        self.git("config", "core.hooksPath", "existing-hooks")
        self.install()
        self.assertEqual(scene.read_text(), "custom\n")
        self.assertEqual(self.git("config", "core.hooksPath"), "existing-hooks")

    def test_reinstall_preserves_default_git_hook(self):
        self.git("config", "--unset", "core.hooksPath")
        hook = self.project / ".git/hooks/pre-push"
        hook.write_text("#!/bin/sh\nexit 7\n", encoding="utf-8")
        self.install()
        result = self.command("git", "config", "--get", "core.hooksPath")
        self.assertEqual(result.returncode, 1)
        self.assertIn("exit 7", hook.read_text())

    def test_dry_run_writes_nothing(self):
        target = self.base / "dry"
        result = subprocess.run([sys.executable, str(ROOT / "scripts/instalar.py"), "--config", str(self.config), "--destination", str(target), "--dry-run"], capture_output=True)
        self.assertEqual(result.returncode, 0)
        self.assertFalse(target.exists())

    def test_codex_install_and_reinstall_preserve_model_customizations(self):
        self.assertTrue((self.project / "AGENTS.md").is_file())
        for source in (TEMPLATE / ".codex/agents").glob("*.toml"):
            self.assertEqual((self.project / ".codex/agents" / source.name).read_bytes(), source.read_bytes())
        profile = self.project / ".codex/agents/arquitecto.toml"
        customized = profile.read_text(encoding="utf-8").replace('model_reasoning_effort = "medium"', 'model_reasoning_effort = "low"')
        profile.write_text(customized, encoding="utf-8", newline="\n")
        config = self.project / ".codex/config.toml"
        config.write_text('model = "gpt-6-luna"\n', encoding="utf-8")
        self.install()
        self.assertEqual(profile.read_text(encoding="utf-8"), customized)
        self.assertEqual(config.read_text(encoding="utf-8"), 'model = "gpt-6-luna"\n')

    def test_missing_values_fail_without_waiting(self):
        for command in (["tools/screenshot.sh", "res://src/game/main.tscn", "1920x1080", "--frames"], ["tools/screenshot.sh", "res://src/game/main.tscn", "1920x1080", "--fixture"], ["tools/android_smoke.sh", "--scene"]):
            with self.subTest(command=command):
                result = self.command(BASH, *command, timeout=5)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)

    def test_unpersonalized_project_is_not_ready(self):
        result = self.command(sys.executable, "tools/verify_project.py", ".", "--quick")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("VERIFY_FAILED", result.stdout)
        self.assertNotIn("VERIFY_PARTIAL_OK", result.stdout)

    def personalize(self):
        for path in [self.project / "CLAUDE.md", *(self.project / "docs").rglob("*.md")]:
            path.write_text(path.read_text(encoding="utf-8").replace("TODO:", "Decision:"), encoding="utf-8", newline="\n")
        for relative in ["docs/design/gameplay.md", "docs/design/personajes.md", "docs/design/ux/pantallas.md", "docs/referencias/mecanicas.md"]:
            path = self.project / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# Test design\nDefined for regression verification.\n", encoding="utf-8")

    def test_quick_readiness_never_certifies_engine(self):
        self.personalize()
        result = self.command(sys.executable, "tools/verify_project.py", ".", "--quick")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("VERIFY_PARTIAL_OK", result.stdout)
        self.assertNotIn("\nVERIFY_OK", result.stdout)

    def test_invalid_agent_metadata_blocks_personalized_project(self):
        self.personalize()
        (self.project / ".claude/agents/qa-tester.md").write_text("---\nname: qa-tester\ndescription: bad: metadata\n---\n", encoding="utf-8")
        result = self.command(sys.executable, "tools/verify_project.py", ".", "--quick")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Invalid metadata", result.stdout)

    def test_test_script_rejects_failed_discovery_end_to_end(self):
        runner = self.project / "addons/gdUnit4/bin/GdUnitCmdTool.gd"
        runner.parent.mkdir(parents=True)
        runner.write_text("# Simulated runner\n", encoding="utf-8")
        engine = self.project / "fake-engine.sh"
        engine.write_text('''#!/usr/bin/env bash
for arg in "$@"; do [ "$arg" != --import ] || exit 0; done
echo 'No test cases found'
exit 2
''', encoding="utf-8", newline="\n")
        engine.chmod(engine.stat().st_mode | 0o111)
        environment = dict(os.environ, GODOT=str(engine), GODOT_ALLOW_EDITOR="1", TEST_TIMEOUT="30", GODOT_YIELD_SECONDS="1")
        result = self.command(BASH, "tools/test.sh", environment=environment, timeout=60)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("TESTS_FAILED", result.stdout + result.stderr)
        self.assertIn("exit code 2", result.stdout + result.stderr)

    def test_test_script_runs_nonempty_suite_end_to_end(self):
        runner = self.project / "addons/gdUnit4/bin/GdUnitCmdTool.gd"
        runner.parent.mkdir(parents=True)
        runner.write_text("# Simulated runner\n", encoding="utf-8")
        engine = self.project / "fake-engine.sh"
        engine.write_text('''#!/usr/bin/env bash
for arg in "$@"; do [ "$arg" != --import ] || exit 0; done
echo 'Overall Summary: 2 test cases | 0 errors | 0 failures | 0 skipped | 0 orphans'
exit 0
''', encoding="utf-8", newline="\n")
        engine.chmod(engine.stat().st_mode | 0o111)
        environment = dict(os.environ, GODOT=str(engine), GODOT_ALLOW_EDITOR="1", TEST_TIMEOUT="30", GODOT_YIELD_SECONDS="1")
        result = self.command(BASH, "tools/test.sh", environment=environment, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("TESTS_OK", result.stdout)

    def test_low_memory_defers_tests_instead_of_failing(self):
        runner = self.project / "addons/gdUnit4/bin/GdUnitCmdTool.gd"
        runner.parent.mkdir(parents=True)
        runner.write_text("# Simulated runner\n", encoding="utf-8")
        calls = self.base / "engine-calls.log"
        engine = self.project / "fake-engine.sh"
        engine.write_text(f'#!/usr/bin/env bash\necho started >> "{calls.as_posix()}"\nexit 0\n', encoding="utf-8", newline="\n")
        engine.chmod(engine.stat().st_mode | 0o111)
        environment = dict(os.environ, GODOT=str(engine), GODOT_ALLOW_EDITOR="1", TEST_TIMEOUT="30",
                           GODOT_YIELD_SECONDS="1", GODOT_IDLE_WAIT="0", GODOT_MIN_FREE_MB="99999999")
        result = self.command(BASH, "tools/test.sh", environment=environment, timeout=60)
        self.assertEqual(result.returncode, 75, result.stdout + result.stderr)
        self.assertIn("TESTS_DEFERRED: GODOT_LOW_MEMORY", result.stderr)
        self.assertNotIn("TESTS_FAILED", result.stderr)
        self.assertFalse(calls.exists(), "the engine must not start under memory pressure")

    def hold_checkout_lock(self, alive):
        lock = self.project / "tools/out/.godot-checkout.lock"
        lock.mkdir(parents=True, exist_ok=True)
        # A live owner is this test process; a dead one is a PID that cannot exist.
        pid = os.getpid() if alive else 999999999
        (lock / "owner").write_text(f"{pid} {pid}\n", encoding="utf-8")
        return lock

    def test_formatters_wait_while_an_engine_uses_the_checkout(self):
        script = self.project / "src/game/busy_probe.gd"
        unformatted = "extends Node\nfunc probe() -> int:\n    return 1\n"
        script.write_text(unformatted, encoding="utf-8")
        relative = "src/game/busy_probe.gd"
        lock = self.hold_checkout_lock(alive=True)
        fix = self.command(BASH, "tools/lint.sh", "--fix", relative, timeout=60)
        self.assertEqual(fix.returncode, 75, fix.stdout + fix.stderr)
        self.assertIn("LINT_FIX_DEFERRED", fix.stderr)
        payload = json.dumps({"tool_input": {"file_path": str(script)}})
        hook = self.command(BASH, "tools/hooks/claude_post_edit.sh", input=payload, timeout=60)
        self.assertEqual(hook.returncode, 0, hook.stdout + hook.stderr)
        self.assertIn("deferred", json.loads(hook.stdout)["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(script.read_text(encoding="utf-8"), unformatted)
        self.hold_checkout_lock(alive=False)
        fix = self.command(BASH, "tools/lint.sh", "--fix", relative, timeout=60)
        self.assertEqual(fix.returncode, 0, fix.stdout + fix.stderr)
        self.assertIn("\treturn 1", script.read_text(encoding="utf-8"))
        shutil.rmtree(lock)

    def fake_test_engine(self, calls):
        runner = self.project / "addons/gdUnit4/bin/GdUnitCmdTool.gd"
        runner.parent.mkdir(parents=True, exist_ok=True)
        runner.write_text("# Simulated runner\n", encoding="utf-8")
        engine = self.project / "fake-engine.sh"
        engine.write_text(f'''#!/usr/bin/env bash
for arg in "$@"; do
  if [ "$arg" = --import ]; then echo import >> "{calls.as_posix()}"; mkdir -p .godot; exit 0; fi
done
echo 'Overall Summary: 2 test cases | 0 errors | 0 failures | 0 skipped | 0 orphans'
''', encoding="utf-8", newline="\n")
        engine.chmod(engine.stat().st_mode | 0o111)
        return dict(os.environ, GODOT=str(engine), GODOT_ALLOW_EDITOR="1", TEST_TIMEOUT="30", GODOT_YIELD_SECONDS="1")

    def test_test_script_skips_import_only_when_project_is_unchanged(self):
        calls = self.base / "imports.log"
        environment = self.fake_test_engine(calls)
        def run():
            result = self.command(BASH, "tools/test.sh", environment=environment, timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return result.stdout
        run()
        self.assertIn("IMPORT_SKIPPED", run())
        (self.project / "src/game/new_resource.gd").write_text("extends Node\n", encoding="utf-8")
        self.assertNotIn("IMPORT_SKIPPED", run())
        (self.project / "src/game/new_resource.gd").unlink()
        self.assertNotIn("IMPORT_SKIPPED", run())
        self.assertNotIn("IMPORT_SKIPPED", self.command(BASH, "tools/test.sh", environment={**environment, "GODOT_FORCE_IMPORT": "1"}, timeout=60).stdout)
        self.assertEqual(len(calls.read_text().splitlines()), 4)

    def sharded_project(self, calls, fail_on=""):
        runner = self.project / "addons/gdUnit4/bin/GdUnitCmdTool.gd"
        runner.parent.mkdir(parents=True, exist_ok=True)
        runner.write_text("# Simulated runner\n", encoding="utf-8")
        for index in range(9):
            path = self.project / f"tests/unit/game/test_part{index}.gd"
            path.write_text("extends Node\n", encoding="utf-8")
        engine = self.project / "fake-engine.sh"
        engine.write_text(f'''#!/usr/bin/env bash
for arg in "$@"; do
  if [ "$arg" = --import ]; then mkdir -p .godot; exit 0; fi
done
files=""
while [ $# -gt 0 ]; do
  if [ "$1" = -a ]; then files="$files ${{2#res://}}"; shift; fi
  shift
done
echo "start $(date +%s%N) home=$APPDATA files=$files" >> "{calls.as_posix()}"
sleep 2
echo "end $(date +%s%N)" >> "{calls.as_posix()}"
case "$files" in *"{fail_on}"*) [ -n "{fail_on}" ] && {{ echo 'Overall Summary: 2 test cases | 0 errors | 1 failures | 0 skipped | 0 orphans'; exit 100; }} ;; esac
echo 'Overall Summary: 2 test cases | 0 errors | 0 failures | 0 skipped | 0 orphans'
''', encoding="utf-8", newline="\n")
        engine.chmod(engine.stat().st_mode | 0o111)
        changed = self.base / "changed.txt"
        changed.write_text("src/game/part4.gd\nREADME.md\n", encoding="utf-8")
        return dict(os.environ, GODOT=str(engine), GODOT_ALLOW_EDITOR="1", TEST_TIMEOUT="60", GODOT_YIELD_SECONDS="1",
                    GODOT_TEST_SHARDS="3", TEST_FIRST_PATHS=str(changed))

    def test_directory_tests_run_changed_first_then_parallel_isolated_shards(self):
        calls = self.base / "shards.log"
        environment = self.sharded_project(calls)
        result = self.command(BASH, "tools/test.sh", "tests", environment=environment, timeout=180)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("TESTS_FIRST: 1 changed or related", result.stdout)
        self.assertIn("TESTS_SHARDS: 9 test files in 3 parallel engines", result.stdout)
        self.assertIn("TESTS_OK: 8 test cases", result.stdout)
        lines = calls.read_text().splitlines()
        starts = [line.split() for line in lines if line.startswith("start")]
        ends = sorted(int(line.split()[1]) for line in lines if line.startswith("end"))
        self.assertEqual(starts[0][4:], ["tests/unit/game/test_part4.gd"])
        covered = sorted(name for row in starts[1:] for name in row[4:])
        expected = sorted(["tests/unit/game/test_harness_smoke.gd"] + [f"tests/unit/game/test_part{i}.gd" for i in range(9) if i != 4])
        self.assertEqual(covered, expected)
        self.assertEqual(len(starts), 4)
        self.assertEqual(len({row[2] for row in starts}), 4, "every engine run needs its own user data directory")
        shard_starts = [int(row[1]) for row in starts[1:]]
        self.assertGreater(min(shard_starts), ends[0], "changed tests finish before the shards start")
        self.assertLess(max(shard_starts), min(ends[1:]), "shards must overlap in time")

    def test_failing_changed_tests_stop_before_the_full_suite(self):
        calls = self.base / "shards.log"
        environment = self.sharded_project(calls, fail_on="test_part4.gd")
        result = self.command(BASH, "tools/test.sh", "tests", environment=environment, timeout=180)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("TESTS_STOPPED_EARLY", result.stderr)
        self.assertEqual(sum(line.startswith("start") for line in calls.read_text().splitlines()), 1)

    def test_dev_check_lints_only_changed_gdscript(self):
        self.commit("baseline")
        calls = self.base / "lint.log"
        (self.project / "tools/lint.sh").write_text(f'#!/usr/bin/env bash\nprintf "%s\\n" "$*" >> "{calls.as_posix()}"\n', encoding="utf-8", newline="\n")
        for name in ("validate_data.sh", "test.sh"):
            (self.project / "tools" / name).write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8", newline="\n")
        self.commit("stub checks")
        self.git("checkout", "-qb", "feat/lint")
        (self.project / "src/game/changed.gd").write_text("extends Node\n", encoding="utf-8")
        self.commit("changed script")
        (self.project / "src/game/untracked.gd").write_text("extends Node\n", encoding="utf-8")
        result = self.command(BASH, "tools/dev_check.sh", "tests")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(calls.read_text().split(), ["src/game/changed.gd", "src/game/untracked.gd"])

    def test_lint_skips_files_that_already_passed_unchanged(self):
        cache = self.base / "lint-cache"
        environment = {**os.environ, "LINT_CACHE_DIR": str(cache)}
        def lint(extra=None):
            result = self.command(BASH, "tools/lint.sh", environment={**environment, **(extra or {})}, timeout=120)
            return result.returncode, result.stdout + result.stderr
        code, output = lint()
        self.assertEqual(code, 0, output)
        self.assertIn("0 unchanged", output)
        code, output = lint()
        self.assertEqual(code, 0, output)
        self.assertIn("all unchanged since a pass", output)
        probe = self.project / "src/game/cache_probe.gd"
        probe.write_text("extends Node\n", encoding="utf-8", newline="\n")
        code, output = lint()
        self.assertEqual(code, 0, output)
        self.assertIn("lint OK (1 checked,", output)
        probe.write_text("extends Node\nvar Bad_Name := 1\n", encoding="utf-8", newline="\n")
        code, output = lint()
        self.assertEqual(code, 1, output)
        self.assertIn("lint FAILED", output)
        code, output = lint()
        self.assertEqual(code, 1, "A failing file must never be cached\n" + output)
        probe.unlink()
        code, output = lint({"LINT_CACHE_DIR": "off"})
        self.assertEqual(code, 0, output)
        self.assertIn(" 0 unchanged", output)

    def test_gate_forwards_fresh_and_rejects_unknown_options(self):
        self.stub_ci()
        (self.project / "docs/backlog/test.md").write_text("### TEST-04 - Behavior\n- **Allowed paths:** `behavior.txt`\n", encoding="utf-8")
        self.commit("baseline")
        (self.project / "behavior.txt").write_text("good\n", encoding="utf-8")
        sha = self.commit("behavior")
        environment = self.cache_environment()
        for extra, cached in (((), "false"), ((), "true"), (("--fresh",), "false")):
            result = self.command(BASH, "tools/gate.sh", sha, "TEST-04", "HEAD~1", *extra, environment=environment)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn(f"cached={cached}", result.stdout)
        self.assertEqual(self.command(BASH, "tools/gate.sh", sha, "TEST-04", "--bogus").returncode, 2)

    def test_integrate_fast_forwards_gated_commit_and_rejects_stale_branch(self):
        self.stub_ci()
        (self.project / "docs/backlog/test.md").write_text("### TEST-05 - Behavior\n- **Allowed paths:** `behavior.txt`, `other.txt`\n", encoding="utf-8")
        self.commit("baseline")
        self.git("checkout", "-qb", "feat/one")
        (self.project / "behavior.txt").write_text("good\n", encoding="utf-8")
        sha = self.commit("behavior")
        self.git("checkout", "-q", "main")
        self.git("checkout", "-qb", "feat/two")
        (self.project / "other.txt").write_text("other\n", encoding="utf-8")
        self.commit("other")
        self.git("checkout", "-q", "main")
        environment = self.cache_environment()
        result = self.command(BASH, "tools/integrate.sh", "feat/one", "TEST-05", environment=environment)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"INTEGRATED TEST-05 {sha}", result.stdout)
        self.assertEqual(self.git("rev-parse", "HEAD"), sha)
        stale = self.command(BASH, "tools/integrate.sh", "feat/two", "TEST-05", environment=environment)
        self.assertEqual(stale.returncode, 1, stale.stdout + stale.stderr)
        self.assertIn("INTEGRATE_REJECTED", stale.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD"), sha)

    def test_post_edit_hook_formats_in_place_and_blocks_lint_errors(self):
        script = self.project / "src/game/hook_probe.gd"
        payload = json.dumps({"tool_input": {"file_path": str(script)}})
        script.write_text("extends Node\nfunc probe() -> int:\n    return 1\n", encoding="utf-8")
        result = self.command(BASH, "tools/hooks/claude_post_edit.sh", input=payload, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("reformatted", json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"])
        self.assertIn("\tret" + "urn 1", script.read_text(encoding="utf-8"))
        script.write_text("extends Node\n\n\nfunc BadName() -> void:\n\tpass\n", encoding="utf-8")
        blocked = self.command(BASH, "tools/hooks/claude_post_edit.sh", input=payload, timeout=60)
        self.assertEqual(blocked.returncode, 2, blocked.stdout + blocked.stderr)
        self.assertIn("function-name", blocked.stderr)

    def test_gate_ignores_dirty_worktree(self):
        self.stub_ci()
        (self.project / "docs/backlog/test.md").write_text("### TEST-01 - Behavior\n- **Allowed paths:** `behavior.txt`\n", encoding="utf-8")
        self.commit("baseline")
        self.git("checkout", "-qb", "feat/test")
        (self.project / "behavior.txt").write_text("good\n", encoding="utf-8")
        sha = self.commit("valid behavior")
        (self.project / "behavior.txt").write_text("bad\n", encoding="utf-8")
        result = self.command(BASH, "tools/gate.sh", "feat/test", "TEST-01", "main")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"GATE_OK commit={sha}", result.stdout)
        self.assertEqual((self.project / "behavior.txt").read_text(), "bad\n")

    def test_zone_rejects_rename_from_outside(self):
        (self.project / "outside.txt").write_text("important", encoding="utf-8")
        (self.project / "docs/backlog/test.md").write_text("### TEST-02 - Rename\n- **Allowed paths:** `owned/**`\n", encoding="utf-8")
        self.commit("baseline")
        self.git("checkout", "-qb", "feat/rename")
        (self.project / "owned").mkdir()
        self.git("mv", "outside.txt", "owned/inside.txt")
        self.commit("rename")
        result = self.command(BASH, "tools/check_zone.sh", "HEAD", "TEST-02", "main")
        self.assertEqual(result.returncode, 1)
        self.assertIn("outside.txt", result.stderr)

    def test_concurrent_gates_have_independent_worktrees(self):
        self.stub_ci()
        (self.project / "docs/backlog/test.md").write_text("### TEST-03 - Behavior\n- **Allowed paths:** `behavior.txt`\n", encoding="utf-8")
        self.commit("baseline")
        self.git("checkout", "-qb", "feat/concurrent")
        (self.project / "behavior.txt").write_text("good\n", encoding="utf-8")
        sha = self.commit("behavior")
        environment = dict(os.environ, VALIDATION_DELAY="1")
        command = [BASH, "tools/gate.sh", sha, "TEST-03", "main"]
        processes = [subprocess.Popen(command, cwd=self.project, env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(2)]
        for process in processes:
            stdout, stderr = process.communicate(timeout=180)
            self.assertEqual(process.returncode, 0, stdout + stderr)
        self.assertEqual(self.git("worktree", "list", "--porcelain").count("worktree "), 1)

    def test_push_checks_outgoing_tip_instead_of_head(self):
        self.stub_ci()
        (self.project / "behavior.txt").write_text("good\n", encoding="utf-8")
        head = self.commit("good current branch")
        self.git("checkout", "-qb", "other")
        (self.project / "behavior.txt").write_text("bad\n", encoding="utf-8")
        outgoing = self.commit("bad outgoing branch")
        self.git("checkout", "main")
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        log = self.base / "validated.log"
        environment = dict(os.environ, VALIDATION_LOG=str(log))
        update = f"refs/heads/other {outgoing} refs/heads/other {'0'*40}\n"
        result = self.command(BASH, "tools/hooks/pre-push", input=update, environment=environment)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(log.read_text().strip(), outgoing)

    def test_push_handles_ref_deletions(self):
        self.stub_ci()
        sha = self.commit("baseline")
        log = self.base / "validated.log"
        environment = dict(os.environ, VALIDATION_LOG=str(log))
        update = f"refs/heads/main {sha} refs/heads/main {'0'*40}\n(delete) {'0'*40} refs/heads/deleted {sha}\n"
        result = self.command(BASH, "tools/hooks/pre-push", input=update, environment=environment)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(log.read_text().splitlines(), [sha])


class AndroidTests(unittest.TestCase):
    def test_existing_emulator_selection_never_stops_it(self):
        commands = []
        def fake(command, **kwargs):
            commands.append(command)
            return SimpleNamespace(stdout=b"List of devices attached\nemulator-5554\tdevice\n", returncode=0, stderr=b"")
        with patch.object(ANDROID, "run", side_effect=fake), patch.dict(os.environ, {}, clear=True):
            self.assertEqual(ANDROID.select_device("adb"), "emulator-5554")
        self.assertEqual(commands, [["adb", "devices"]])

    def test_restore_user_state_on_success_and_failure(self):
        for crash in (False, True):
            with self.subTest(crash=crash), tempfile.TemporaryDirectory(prefix="android-fake-") as temporary:
                root = Path(temporary)
                apk = root / "game.apk"
                apk.write_bytes(b"fake apk")
                commands, writes = [], {}
                backups = {"launch.json": b'{"existing":true}', "launch_shot.png": ANDROID.PNG_HEADER + b"image"}
                def fake(command, **kwargs):
                    commands.append(command)
                    tail = command[3:]
                    stdout = b""
                    if tail[:2] == ["install", "-r"]:
                        stdout = b"Success\n"
                    elif tail[:5] == ["shell", "settings", "get", "global", "stay_on_while_plugged_in"]:
                        stdout = b"7\n"
                    elif "pidof" in tail:
                        stdout = b"1234\n"
                    elif "date" in tail:
                        stdout = b"10-17_12:00:00.000\n"
                    elif tail and tail[0] == "logcat":
                        stdout = b"LAUNCH_OPTIONS scene=res://scene.tscn\n" + (b"SCRIPT ERROR: failure\n" if crash else b"")
                    elif tail[:1] == ["exec-out"] and "cat" in tail:
                        stdout = backups[tail[-1].split('/')[-1]]
                    if kwargs.get("data") is not None:
                        writes[tail[-1]] = kwargs["data"]
                    return SimpleNamespace(stdout=stdout, stderr=b"", returncode=0)
                args = SimpleNamespace(no_export=True, scene="res://scene.tscn", arg=['message=a "quote" and \\ slash'], perf=None, shot=1, wait=1)
                with patch.object(ANDROID, "ROOT", root), patch.object(ANDROID, "APK", apk), patch.object(ANDROID, "run", side_effect=fake), patch.object(ANDROID.time, "sleep"):
                    if crash:
                        with self.assertRaises(RuntimeError):
                            ANDROID.smoke(args, "adb", "device")
                    else:
                        ANDROID.smoke(args, "adb", "device")
                self.assertTrue(any(command[3:5] == ["install", "-r"] for command in commands))
                self.assertFalse(any("uninstall" in command or "kill-server" in command or "emu" in command for command in commands))
                self.assertTrue(any(command[-2:] == ["stay_on_while_plugged_in", "7"] for command in commands))
                self.assertEqual(writes["'cat > files/launch.json'"], backups["launch.json"])
                self.assertEqual(writes["'cat > files/launch_shot.png'"], backups["launch_shot.png"])
                options = [value for key, value in writes.items() if "mkdir -p" in key]
                self.assertEqual(json.loads(options[0])["args"]["message"], 'a "quote" and \\ slash')


if __name__ == "__main__":
    unittest.main(verbosity=2)
