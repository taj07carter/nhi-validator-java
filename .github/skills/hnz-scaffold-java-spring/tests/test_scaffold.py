from __future__ import annotations

import importlib.util
import json
import stat
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import dataclass
from io import StringIO
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "scaffold.py"
SCRIPT_SPEC = importlib.util.spec_from_file_location("scaffold_under_test", SCRIPT)
if SCRIPT_SPEC is None or SCRIPT_SPEC.loader is None:
    raise RuntimeError(f"cannot import {SCRIPT}")
SCAFFOLD = importlib.util.module_from_spec(SCRIPT_SPEC)
sys.modules[SCRIPT_SPEC.name] = SCAFFOLD
SCRIPT_SPEC.loader.exec_module(SCAFFOLD)

FULL_MANIFEST = {
    "application_class_name": "TemplateApplication",
    "java_base_package": "nz.govt.healthnz",
    "maven_artifact_id": "template-service",
    "maven_group_id": "nz.govt.healthnz",
    "postgres_database_name": "template_database",
    "project_description": "Template project description.",
    "project_name": "Template Project",
}

VALID_INPUTS = {
    "maven_artifact_id": "orders-service",
    "maven_group_id": "nz.govt.healthnz.hsaap.provider",
    "project_description": "Processes order requests.",
    "project_name": "Orders Service",
}


@dataclass(frozen=True)
class CliResult:
    returncode: int
    stdout: str
    stderr: str


class ScaffoldTestCase(unittest.TestCase):
    def setUp(self) -> None:
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.workspace = Path(temporary_directory.name)
        self.root = self.workspace / "project"
        self.root.mkdir()
        self.manifest = self.workspace / ".test-skill/assets" / "scaffold-manifest.json"

    def write_manifest(self, values: dict[str, object]) -> Path:
        self.manifest.parent.mkdir(parents=True, exist_ok=True)
        self.manifest.write_text(json.dumps(values), encoding="utf-8")
        return self.manifest

    def write(self, relative: Path | str, content: str) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def read(self, relative: Path | str) -> str:
        return (self.root / relative).read_text(encoding="utf-8")

    def invoke(
        self,
        *arguments: str,
        root: Path | None = None,
        manifest: Path | None = None,
        include_root: bool = True,
    ) -> CliResult:
        stdout = StringIO()
        stderr = StringIO()
        command = [*arguments]
        if include_root:
            command.extend(["--root", str(root or self.root)])
        command.extend(
            [
                "--manifest",
                str(manifest or self.manifest),
            ]
        )
        with redirect_stdout(stdout), redirect_stderr(stderr):
            returncode = SCAFFOLD.main(command)
        return CliResult(returncode, stdout.getvalue(), stderr.getvalue())

    def apply(
        self,
        inputs: dict[str, object] | None = None,
        raw_inputs: str | None = None,
    ) -> CliResult:
        content = (
            raw_inputs if raw_inputs is not None else json.dumps(inputs or VALID_INPUTS)
        )
        return self.invoke(
            "apply",
            "--inputs-json",
            content,
        )

    def report(self, result: CliResult) -> dict[str, object]:
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def write_template_project(self) -> None:
        self.write_manifest(FULL_MANIFEST)
        self.write(
            "src/main/java/nz/govt/healthnz/TemplateApplication.java",
            "package nz.govt.healthnz;\n\nclass TemplateApplication {}\n",
        )
        self.write(
            "pom.xml",
            '<?xml version="1.0"?>\n'
            '<project xmlns="http://maven.apache.org/POM/4.0.0">\n'
            "  <modelVersion>4.0.0</modelVersion>\n"
            "  <groupId>nz.govt.healthnz</groupId>\n"
            "  <artifactId>template-service</artifactId>\n"
            "  <name>Template Project</name>\n"
            "  <description>Template project description.</description>\n"
            "  <dependencies>\n"
            "    <dependency><groupId>nz.govt.healthnz</groupId>"
            "</dependency>\n"
            "  </dependencies>\n"
            "</project>\n",
        )
        self.write(
            "src/main/resources/application.yml",
            "spring:\n  application:\n    name: template-service\n",
        )
        self.write(
            "compose.yml",
            "name: template-service\n"
            "services:\n  app:\n    image: template-service:local\n",
        )
        self.write(
            ".env.example",
            "POSTGRES_DB=template_database\n",
        )
        self.write(
            "README.md",
            "# Template Project\n\nTemplate project description.\n",
        )
        self.write(".env", "POSTGRES_DB=template_database\n")


class ManifestTests(ScaffoldTestCase):
    def test_inspect_fails_when_manifest_is_missing(self) -> None:
        result = self.invoke("inspect")

        self.assertEqual(result.returncode, 2)
        self.assertIn("template manifest does not exist", result.stderr)

    def test_inspect_rejects_malformed_manifest_json(self) -> None:
        self.manifest.parent.mkdir(parents=True)
        self.manifest.write_text("{", encoding="utf-8")

        result = self.invoke("inspect")

        self.assertEqual(result.returncode, 2)
        self.assertIn("template manifest is not valid JSON", result.stderr)

    def test_inspect_rejects_non_object_manifest(self) -> None:
        self.write_manifest_raw("[]")

        result = self.invoke("inspect")

        self.assertEqual(result.returncode, 2)
        self.assertIn("template manifest must be a JSON object", result.stderr)

    def test_inspect_rejects_invalid_utf8_manifest(self) -> None:
        self.manifest.parent.mkdir(parents=True)
        self.manifest.write_bytes(b"\xff")

        result = self.invoke("inspect")

        self.assertEqual(result.returncode, 2)
        self.assertIn("template manifest is not valid UTF-8", result.stderr)

    def test_inspect_rejects_duplicate_manifest_keys(self) -> None:
        self.write_manifest_raw('{"placeholder":"first","placeholder":"second"}')

        result = self.invoke("inspect")

        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "template manifest contains duplicate key: placeholder",
            result.stderr,
        )

    def write_manifest_raw(self, content: str) -> None:
        self.manifest.parent.mkdir(parents=True)
        self.manifest.write_text(content, encoding="utf-8")

    def test_inspect_rejects_invalid_placeholder_keys(self) -> None:
        for key in ("1name", "BadName", "with-dash"):
            with self.subTest(key=key):
                self.write_manifest({key: "unique-value"})

                result = self.invoke("inspect")

                self.assertEqual(result.returncode, 2)
                self.assertIn("invalid placeholder key", result.stderr)

    def test_inspect_rejects_invalid_manifest_values(self) -> None:
        invalid_values = (None, "", "   ", "line\nbreak", "null\0byte")
        for value in invalid_values:
            with self.subTest(value=repr(value)):
                self.write_manifest({"placeholder": value})

                result = self.invoke("inspect")

                self.assertEqual(result.returncode, 2)
                self.assertIn("invalid template value", result.stderr)

    def test_inspect_rejects_unscoped_overlap(self) -> None:
        self.write_manifest(
            {
                "first": "fake",
                "second": "fake-value",
            }
        )

        result = self.invoke("inspect")

        self.assertEqual(result.returncode, 2)
        self.assertIn("template values overlap", result.stderr)

    def test_inspect_allows_scoped_group_overlap(self) -> None:
        self.write_manifest(
            {
                "java_base_package": "nz.govt.healthnz",
                "maven_group_id": "nz.govt.healthnz",
            }
        )
        self.write(
            "src/nz/govt/healthnz/FakeApplication.java",
            "package nz.govt.healthnz;\nclass FakeApplication {}\n",
        )
        self.write(
            "pom.xml",
            "<project><groupId>nz.govt.healthnz</groupId></project>\n",
        )

        report = self.report(self.invoke("inspect"))

        self.assertEqual(report["template_value_count"], 2)
        self.assertEqual(
            report["values"]["java_base_package"]["locations"],
            ["src/nz/govt/healthnz/FakeApplication.java"],
        )
        self.assertEqual(
            report["values"]["maven_group_id"]["locations"],
            ["pom.xml"],
        )


class DiscoveryTests(ScaffoldTestCase):
    def test_inspect_reports_content_and_path_occurrences(self) -> None:
        self.write_manifest(
            {
                "class_name": "FakeApplication",
                "package_name": "org.example.fake",
                "package_path": "org/example/fake",
            }
        )
        self.write(
            "src/org/example/fake/FakeApplication.java",
            "package org.example.fake;\nclass FakeApplication {}\n",
        )

        report = self.report(self.invoke("inspect"))

        self.assertEqual(report["template_value_count"], 3)
        self.assertEqual(
            report["values"]["package_path"]["locations"],
            ["src/org/example/fake/FakeApplication.java"],
        )
        self.assertEqual(
            report["values"]["class_name"]["template_value"],
            "FakeApplication",
        )

    def test_inspect_ignores_non_project_files(self) -> None:
        self.write_manifest({"project_name": "Template Project"})
        expected = self.write(".env.example", "Template Project\n")
        self.write(".env", "Template Project\n")
        self.write(".env.local", "Template Project\n")
        self.write(".git/internal", "Template Project\n")
        self.write("target/generated", "Template Project\n")
        skill_root = self.root / ".installed-skills/scaffold"
        skill_root.mkdir(parents=True)
        (skill_root / "internal").write_text("Template Project\n", encoding="utf-8")
        if hasattr(expected, "symlink_to"):
            (self.root / "linked").symlink_to(expected)

        with patch.object(SCAFFOLD, "SKILL_ROOT", skill_root):
            report = self.report(self.invoke("inspect"))

        self.assertEqual(
            report["values"]["project_name"]["locations"],
            [".env.example"],
        )

    def test_inspect_does_not_exclude_other_skill_paths(self) -> None:
        self.write_manifest({"project_name": "Template Project"})
        self.write(
            ".project-skills/other-skill/internal",
            "Template Project\n",
        )

        report = self.report(self.invoke("inspect"))

        self.assertEqual(
            report["values"]["project_name"]["locations"],
            [".project-skills/other-skill/internal"],
        )

    def test_inspect_uses_current_directory_as_default_root(self) -> None:
        self.write_manifest({"project_name": "Template Project"})
        self.write("README.md", "# Template Project\n")

        with patch.object(SCAFFOLD.Path, "cwd", return_value=self.root):
            result = self.invoke("inspect", include_root=False)

        report = self.report(result)
        self.assertEqual(report["root"], str(self.root.resolve()))
        self.assertEqual(
            report["values"]["project_name"]["locations"],
            ["README.md"],
        )

    def test_inspect_reports_zero_when_no_placeholders_remain(self) -> None:
        self.write_manifest({"project_name": "Template Project"})
        self.write("README.md", "# Example Project\n")

        report = self.report(self.invoke("inspect"))

        self.assertEqual(report["template_value_count"], 0)
        self.assertEqual(report["values"], {})

    def test_inspect_ignores_nested_maven_group(self) -> None:
        self.write_manifest({"maven_group_id": "nz.govt.healthnz"})
        self.write(
            "pom.xml",
            "<project><groupId>com.example</groupId>"
            "<dependency><groupId>nz.govt.healthnz</groupId>"
            "</dependency></project>\n",
        )

        report = self.report(self.invoke("inspect"))

        self.assertEqual(report["template_value_count"], 0)

    def test_inspect_rejects_invalid_pom_xml(self) -> None:
        self.write_manifest({"maven_group_id": "nz.govt.healthnz"})
        self.write(
            "pom.xml",
            "<project><groupId>nz.govt.healthnz</project>\n",
        )

        result = self.invoke("inspect")

        self.assertEqual(result.returncode, 2)
        self.assertIn("pom.xml is not valid XML", result.stderr)

    def test_inspect_rejects_multiple_project_groups(self) -> None:
        self.write_manifest({"maven_group_id": "nz.govt.healthnz"})
        self.write(
            "pom.xml",
            "<project>"
            "<groupId>nz.govt.healthnz</groupId>"
            "<groupId>nz.govt.healthnz</groupId>"
            "</project>\n",
        )

        result = self.invoke("inspect")

        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "pom.xml has multiple project groupId elements",
            result.stderr,
        )

    def test_inspect_rejects_nested_project_group_content(self) -> None:
        self.write_manifest({"maven_group_id": "nz.govt.healthnz"})
        self.write(
            "pom.xml",
            "<project><groupId><value>nz.govt.healthnz</value></groupId></project>\n",
        )

        result = self.invoke("inspect")

        self.assertEqual(result.returncode, 2)
        self.assertIn("groupId in pom.xml must contain plain text", result.stderr)

    def test_inspect_fails_for_missing_root(self) -> None:
        self.write_manifest({"project_name": "Template Project"})
        missing = self.workspace / "missing"

        result = self.invoke("inspect", root=missing)

        self.assertEqual(result.returncode, 2)
        self.assertIn("project root does not exist", result.stderr)


class ApplyTests(ScaffoldTestCase):
    def test_apply_updates_every_project_surface(self) -> None:
        self.write_template_project()
        inputs = {
            **VALID_INPUTS,
            "project_name": "Orders & Dispatch",
        }

        result = self.apply(inputs)

        report = self.report(result)
        self.assertEqual(report["updated_files"], 6)
        self.assertEqual(report["renamed_files"], 1)
        generated = (
            self.root
            / "src/main/java/nz/govt/healthnz/hsaap/provider"
            / "OrdersServiceApplication.java"
        )
        self.assertFalse(
            (
                self.root
                / "src/main/java/nz/govt/healthnz/TemplateApplication.java"
            ).exists()
        )
        self.assertIn(
            "package nz.govt.healthnz.hsaap.provider;",
            generated.read_text(encoding="utf-8"),
        )
        self.assertIn(
            "<groupId>nz.govt.healthnz.hsaap.provider</groupId>",
            self.read("pom.xml"),
        )
        self.assertIn(
            "<groupId>nz.govt.healthnz</groupId></dependency>",
            self.read("pom.xml"),
        )
        self.assertIn(
            "<artifactId>orders-service</artifactId>",
            self.read("pom.xml"),
        )
        self.assertIn(
            "<name>Orders &amp; Dispatch</name>",
            self.read("pom.xml"),
        )
        self.assertIn(
            "name: orders-service",
            self.read("src/main/resources/application.yml"),
        )
        self.assertIn("name: orders-service", self.read("compose.yml"))
        self.assertIn("image: orders-service:local", self.read("compose.yml"))
        self.assertEqual(
            self.read(".env.example"),
            "POSTGRES_DB=orders\n",
        )
        self.assertEqual(
            self.read("README.md"),
            "# Orders & Dispatch\n\nProcesses order requests.\n",
        )
        self.assertEqual(
            self.read(".env"),
            "POSTGRES_DB=template_database\n",
        )
        final_report = self.report(self.invoke("inspect"))
        self.assertEqual(final_report["template_value_count"], 0)

    def test_apply_completes_interrupted_application_class_rename(self) -> None:
        self.write_template_project()
        template = (
            self.root
            / "src/main/java/nz/govt/healthnz/TemplateApplication.java"
        )
        generated = (
            self.root
            / "src/main/java/nz/govt/healthnz/hsaap/provider"
            / "OrdersServiceApplication.java"
        )
        generated.parent.mkdir(parents=True)
        generated.write_text(
            "package nz.govt.healthnz.hsaap.provider;\n\n"
            "class OrdersServiceApplication {}\n",
            encoding="utf-8",
        )

        self.report(self.apply())

        self.assertFalse(template.exists())
        self.assertTrue(generated.is_file())

    def test_apply_does_not_duplicate_source_when_rename_is_interrupted(
        self,
    ) -> None:
        self.write_template_project()
        template = (
            self.root
            / "src/main/java/nz/govt/healthnz/TemplateApplication.java"
        )
        generated = (
            self.root
            / "src/main/java/nz/govt/healthnz/hsaap/provider"
            / "OrdersServiceApplication.java"
        )
        write_bytes = Path.write_bytes

        def interrupt_source_render(path: Path, content: bytes) -> int:
            if path.name == "OrdersServiceApplication.java":
                raise OSError("simulated interruption")
            return write_bytes(path, content)

        with patch.object(Path, "write_bytes", interrupt_source_render):
            result = self.apply()

        self.assertEqual(result.returncode, 2)
        self.assertFalse(template.exists())
        self.assertTrue(generated.is_file())
        self.report(self.apply())
        self.assertFalse(template.exists())
        self.assertIn(
            "class OrdersServiceApplication",
            generated.read_text(encoding="utf-8"),
        )

    def test_apply_preserves_mode_when_renaming_a_file(self) -> None:
        self.write_manifest(
            {
                "application_class_name": "TemplateApplication",
                "java_base_package": "nz.govt.healthnz",
                "maven_artifact_id": "template-service",
                "maven_group_id": "nz.govt.healthnz",
                "postgres_database_name": "template_database",
                "project_description": "Template project description.",
                "project_name": "Template Project",
            }
        )
        source = self.write(
            "src/nz/govt/healthnz/TemplateApplication.java",
            "package nz.govt.healthnz;\nclass TemplateApplication {}\n",
        )
        source.chmod(0o750)

        self.apply()

        moved = (
            self.root
            / "src/nz/govt/healthnz/hsaap/provider"
            / "OrdersServiceApplication.java"
        )
        self.assertEqual(stat.S_IMODE(moved.stat().st_mode), 0o750)

    def test_apply_keeps_non_empty_source_directories(self) -> None:
        self.write_manifest(
            {
                "java_base_package": "nz.govt.healthnz",
                "maven_artifact_id": "template-service",
                "maven_group_id": "nz.govt.healthnz",
                "postgres_database_name": "template_database",
                "project_description": "Template project description.",
                "project_name": "Template Project",
                "application_class_name": "TemplateApplication",
            }
        )
        self.write(
            "src/nz/govt/healthnz/TemplateApplication.java",
            "package nz.govt.healthnz;\nclass TemplateApplication {}\n",
        )
        marker = self.write(
            "src/nz/govt/healthnz/keep.txt",
            "keep\n",
        )

        self.report(self.apply())

        self.assertTrue(marker.is_file())
        self.assertTrue(marker.parent.is_dir())

    def test_database_name_uses_capability_without_role(self) -> None:
        cases = {
            "nhi-validation-service": "nhi_validation",
            "payments-consumer": "payments",
            "reports-worker": "reports",
            "cleanup-job": "cleanup",
            "identity-gateway": "identity",
            "orders": "orders",
        }
        for artifact_id, expected in cases.items():
            with self.subTest(
                artifact_id=artifact_id
            ), tempfile.TemporaryDirectory() as directory:
                workspace = Path(directory)
                root = workspace / "project"
                root.mkdir()
                manifest = workspace / ".test-skill/assets" / "scaffold-manifest.json"
                manifest.parent.mkdir(parents=True)
                manifest.write_text(
                    json.dumps({"postgres_database_name": ("template_database")}),
                    encoding="utf-8",
                )
                (root / ".env.example").write_text(
                    "POSTGRES_DB=template_database\n",
                    encoding="utf-8",
                )
                inputs = {
                    **VALID_INPUTS,
                    "maven_artifact_id": artifact_id,
                    "maven_group_id": "nz.govt.healthnz.nhi",
                }

                result = self.invoke(
                    "apply",
                    "--inputs-json",
                    json.dumps(inputs),
                    root=root,
                    manifest=manifest,
                )

                self.report(result)
                self.assertEqual(
                    (root / ".env.example").read_text(encoding="utf-8"),
                    f"POSTGRES_DB={expected}\n",
                )

    def test_apply_rejects_malformed_or_non_object_inputs(self) -> None:
        self.write_template_project()
        for raw_inputs in ("{", "[]"):
            with self.subTest(raw_inputs=raw_inputs):
                result = self.apply(raw_inputs=raw_inputs)

                self.assertEqual(result.returncode, 2)
                self.assertIn("inputs JSON", result.stderr)

    def test_apply_rejects_duplicate_input_keys(self) -> None:
        self.write_template_project()

        result = self.apply(
            raw_inputs=(
                '{"project_name":"First","project_name":"Second",'
                '"project_description":"Description",'
                '"maven_group_id":"nz.govt.healthnz.nhi",'
                '"maven_artifact_id":"nhi-service"}'
            )
        )

        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "inputs JSON contains duplicate key: project_name",
            result.stderr,
        )

    def test_apply_rejects_missing_inputs_before_mutation(self) -> None:
        self.write_template_project()
        source = self.read("src/main/java/nz/govt/healthnz/TemplateApplication.java")

        result = self.apply({"project_name": "Orders Service"})

        self.assertEqual(result.returncode, 2)
        self.assertIn("project inputs are missing", result.stderr)
        self.assertEqual(
            self.read("src/main/java/nz/govt/healthnz/TemplateApplication.java"),
            source,
        )

    def test_apply_rejects_unexpected_inputs_before_mutation(self) -> None:
        self.write_template_project()
        inputs = {**VALID_INPUTS, "unexpected": "value"}

        result = self.apply(inputs)

        self.assertEqual(result.returncode, 2)
        self.assertIn("unexpected project inputs", result.stderr)
        self.assertIn("Template Project", self.read("pom.xml"))

    def test_apply_rejects_invalid_single_line_inputs(self) -> None:
        self.write_template_project()
        invalid_values = (None, "", "   ", "line\nbreak")
        for key in VALID_INPUTS:
            for value in invalid_values:
                with self.subTest(key=key, value=repr(value)):
                    inputs = {**VALID_INPUTS, key: value}

                    result = self.apply(inputs)

                    self.assertEqual(result.returncode, 2)
                    self.assertIn(
                        f"{key} must be a non-empty single line",
                        result.stderr,
                    )

    def test_apply_rejects_invalid_artifact_ids(self) -> None:
        self.write_template_project()
        for artifact_id in (
            "Orders-Service",
            "orders_service",
            "orders--service",
            "-orders-service",
        ):
            with self.subTest(artifact_id=artifact_id):
                result = self.apply(
                    {
                        **VALID_INPUTS,
                        "maven_artifact_id": artifact_id,
                    }
                )

                self.assertEqual(result.returncode, 2)
                self.assertIn(
                    "maven_artifact_id must be lowercase kebab-case",
                    result.stderr,
                )

    def test_apply_rejects_invalid_group_ids(self) -> None:
        self.write_template_project()
        cases = {
            "nz.GOVT.healthnz.provider": (
                "maven_group_id must be a lowercase dotted Java package"
            ),
            "nz-govt.healthnz.provider": (
                "maven_group_id must be a lowercase dotted Java package"
            ),
            "com.example.hsaap.provider": (
                "maven_group_id must start with nz.govt.healthnz."
            ),
            "nz.govt.healthnz.class": ("maven_group_id must not contain Java keywords"),
        }
        for group_id, expected in cases.items():
            with self.subTest(group_id=group_id):
                result = self.apply({**VALID_INPUTS, "maven_group_id": group_id})

                self.assertEqual(result.returncode, 2)
                self.assertIn(expected, result.stderr)

    def test_apply_rejects_database_name_over_63_bytes(self) -> None:
        self.write_template_project()
        inputs = {
            **VALID_INPUTS,
            "maven_artifact_id": f"{'a' * 64}-service",
        }

        result = self.apply(inputs)

        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "generated postgres_database_name is not a valid",
            result.stderr,
        )

    def test_apply_rejects_unsupported_manifest_keys(self) -> None:
        self.write_manifest({"new_placeholder": "UniquePlaceholder"})
        self.write("config.txt", "UniquePlaceholder\n")

        result = self.apply()

        self.assertEqual(result.returncode, 2)
        self.assertIn("template keys cannot be derived", result.stderr)

    def test_apply_rejects_replacements_containing_placeholders(
        self,
    ) -> None:
        self.write_manifest(FULL_MANIFEST)
        self.write("README.md", "# Template Project\n")
        inputs = {
            **VALID_INPUTS,
            "project_name": "Template Project",
        }

        result = self.apply(inputs)

        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "replacement for project_name contains a template placeholder",
            result.stderr,
        )

    def test_apply_rejects_when_no_placeholders_are_found(self) -> None:
        self.write_manifest(FULL_MANIFEST)
        self.write("README.md", "# Already Scaffolded\n")

        result = self.apply()

        self.assertEqual(result.returncode, 2)
        self.assertIn("no current template values were found", result.stderr)

    def test_apply_rejects_duplicate_targets_before_mutation(self) -> None:
        self.write_manifest(
            {
                "project_description": "First",
                "project_name": "Second",
            }
        )
        first = self.write("First.txt", "First\n")
        second = self.write("Second.txt", "Second\n")
        inputs = {
            **VALID_INPUTS,
            "project_name": "Same",
            "project_description": "Same",
        }

        result = self.apply(inputs)

        self.assertEqual(result.returncode, 2)
        self.assertIn("multiple files map to Same.txt", result.stderr)
        self.assertEqual(first.read_text(), "First\n")
        self.assertEqual(second.read_text(), "Second\n")

    def test_apply_rejects_existing_target_before_mutation(self) -> None:
        self.write_manifest({"project_name": "Template Project"})
        source = self.write("Template Project.txt", "Template Project\n")
        target = self.write("Orders Service.txt", "existing\n")

        result = self.apply()

        self.assertEqual(result.returncode, 2)
        self.assertIn("generated path already exists", result.stderr)
        self.assertEqual(source.read_text(), "Template Project\n")
        self.assertEqual(target.read_text(), "existing\n")

    def test_apply_rejects_unsafe_generated_path(self) -> None:
        self.write_manifest({"project_name": "Template Project"})
        source = self.write(
            "Template Project/file.txt",
            "content\n",
        )

        result = self.apply(
            {
                **VALID_INPUTS,
                "project_name": "../outside",
            }
        )

        self.assertEqual(result.returncode, 2)
        self.assertIn("unsafe generated path", result.stderr)
        self.assertTrue(source.is_file())

    def test_apply_rejects_multiple_java_package_declarations(
        self,
    ) -> None:
        self.write_manifest({"java_base_package": "nz.govt.healthnz"})
        source = self.write(
            "src/nz/govt/healthnz/Fake.java",
            "package nz.govt.healthnz;\npackage nz.govt.healthnz;\n",
        )

        result = self.apply()

        self.assertEqual(result.returncode, 2)
        self.assertIn(
            "Java package placeholder occurs multiple times",
            result.stderr,
        )
        self.assertIn("package nz.govt.healthnz;", source.read_text())

    def test_apply_leaves_matching_dependency_groups_unchanged(
        self,
    ) -> None:
        self.write_manifest({"maven_group_id": "nz.govt.healthnz"})
        pom = self.write(
            "pom.xml",
            "<project><groupId>nz.govt.healthnz</groupId>"
            "<dependency><groupId>nz.govt.healthnz</groupId>"
            "</dependency></project>\n",
        )

        self.report(self.apply())

        self.assertIn(
            "<groupId>nz.govt.healthnz.hsaap.provider</groupId>",
            pom.read_text(),
        )
        self.assertIn(
            "<dependency><groupId>nz.govt.healthnz</groupId></dependency>",
            pom.read_text(),
        )


if __name__ == "__main__":
    unittest.main()
