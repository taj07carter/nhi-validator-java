"""Discover and replace project placeholders in place."""

from __future__ import annotations

import argparse
import errno
import html
import json
import os
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path, PurePosixPath
from xml.parsers import expat

SKILL_ROOT = Path(__file__).resolve().parents[1]
MANIFEST = SKILL_ROOT / "assets" / "scaffold-manifest.json"
IGNORED_DIRS = {
    ".git",
    ".secrets",
    "__pycache__",
    "target",
}

PLACEHOLDER_KEY_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
MAVEN_ARTIFACT_PATTERN = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
MAVEN_GROUP_PATTERN = re.compile(r"^[a-z][a-z0-9]*(?:\.[a-z][a-z0-9]*)*$")
MAVEN_GROUP_PREFIX = "nz.govt.healthnz"
GROUP_PLACEHOLDER_KEYS = frozenset({"java_base_package", "maven_group_id"})
JAVA_KEYWORDS = frozenset(
    {
        "abstract",
        "assert",
        "boolean",
        "break",
        "byte",
        "case",
        "catch",
        "char",
        "class",
        "const",
        "continue",
        "default",
        "do",
        "double",
        "else",
        "enum",
        "extends",
        "final",
        "finally",
        "float",
        "for",
        "goto",
        "if",
        "implements",
        "import",
        "instanceof",
        "int",
        "interface",
        "long",
        "native",
        "new",
        "package",
        "private",
        "protected",
        "public",
        "return",
        "short",
        "static",
        "strictfp",
        "super",
        "switch",
        "synchronized",
        "this",
        "throw",
        "throws",
        "transient",
        "try",
        "void",
        "volatile",
        "while",
        "true",
        "false",
        "null",
    }
)
PROJECT_INPUT_KEYS = frozenset(
    {
        "maven_artifact_id",
        "maven_group_id",
        "project_description",
        "project_name",
    }
)


class ScaffoldError(RuntimeError):
    pass


@dataclass(frozen=True)
class MavenGroupElement:
    value: str
    text_start: int
    text_end: int


@dataclass(frozen=True)
class PlannedFile:
    source: Path
    target: Path
    content: bytes


def parse_json_object(content: str, label: str) -> dict[str, object]:
    def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
        value: dict[str, object] = {}
        for key, item in pairs:
            if key in value:
                raise ScaffoldError(f"{label} contains duplicate key: {key}")
            value[key] = item
        return value

    try:
        value = json.loads(content, object_pairs_hook=unique_object)
    except json.JSONDecodeError as error:
        raise ScaffoldError(f"{label} is not valid JSON: {error}") from error
    if not isinstance(value, dict):
        raise ScaffoldError(f"{label} must be a JSON object")
    return value


def load_json_object(path: Path, label: str) -> dict[str, object]:
    try:
        content = path.read_text(encoding="utf-8")
    except FileNotFoundError as error:
        raise ScaffoldError(f"{label} does not exist: {path}") from error
    except UnicodeError as error:
        raise ScaffoldError(f"{label} is not valid UTF-8: {error}") from error
    return parse_json_object(content, label)


def load_manifest(path: Path) -> dict[str, str]:
    raw_values = load_json_object(path, "template manifest")
    values: dict[str, str] = {}
    for key, value in raw_values.items():
        if not isinstance(key, str) or not PLACEHOLDER_KEY_PATTERN.fullmatch(key):
            raise ScaffoldError(f"invalid placeholder key: {key!r}")
        if (
            not isinstance(value, str)
            or not value.strip()
            or any(character in value for character in "\r\n\0")
        ):
            raise ScaffoldError(f"invalid template value for {key}")
        values[key] = value

    for (left_key, left), (right_key, right) in combinations(values.items(), 2):
        allowed_group_overlap = {left_key, right_key} == GROUP_PLACEHOLDER_KEYS and (
            left == right
            or left.startswith(f"{right}.")
            or right.startswith(f"{left}.")
        )
        if (left in right or right in left) and not allowed_group_overlap:
            raise ScaffoldError(f"template values overlap: {left_key} and {right_key}")
    return values


def required_single_line(inputs: dict[str, object], key: str) -> str:
    value = inputs[key]
    if (
        not isinstance(value, str)
        or not value.strip()
        or any(character in value for character in "\r\n\0")
    ):
        raise ScaffoldError(f"{key} must be a non-empty single line")
    return value.strip()


def derive_replacements(
    manifest: dict[str, str], inputs: dict[str, object]
) -> dict[str, str]:
    missing = sorted(PROJECT_INPUT_KEYS - set(inputs))
    unexpected = sorted(set(inputs) - PROJECT_INPUT_KEYS)
    if missing:
        raise ScaffoldError("project inputs are missing: " + ", ".join(missing))
    if unexpected:
        raise ScaffoldError("unexpected project inputs: " + ", ".join(unexpected))

    project_name = required_single_line(inputs, "project_name")
    project_description = required_single_line(inputs, "project_description")
    artifact_id = required_single_line(inputs, "maven_artifact_id")
    group_id = required_single_line(inputs, "maven_group_id")

    if not MAVEN_ARTIFACT_PATTERN.fullmatch(artifact_id):
        raise ScaffoldError("maven_artifact_id must be lowercase kebab-case")
    if not MAVEN_GROUP_PATTERN.fullmatch(group_id):
        raise ScaffoldError("maven_group_id must be a lowercase dotted Java package")
    if not group_id.startswith(f"{MAVEN_GROUP_PREFIX}."):
        raise ScaffoldError(f"maven_group_id must start with {MAVEN_GROUP_PREFIX}.")
    if any(segment in JAVA_KEYWORDS for segment in group_id.split(".")):
        raise ScaffoldError("maven_group_id must not contain Java keywords")

    application_class = (
        "".join(part.capitalize() for part in artifact_id.split("-")) + "Application"
    )
    capability = artifact_id.rsplit("-", 1)[0] if "-" in artifact_id else artifact_id
    database_name = capability.replace("-", "_")
    if len(database_name.encode()) > 63 or not re.fullmatch(
        r"[a-z][a-z0-9_]*", database_name
    ):
        raise ScaffoldError(
            "generated postgres_database_name is not a valid PostgreSQL identifier"
        )

    replacements = {
        "application_class_name": application_class,
        "java_base_package": group_id,
        "maven_artifact_id": artifact_id,
        "maven_group_id": group_id,
        "postgres_database_name": database_name,
        "project_description": project_description,
        "project_name": project_name,
    }
    unsupported = sorted(set(manifest) - set(replacements))
    if unsupported:
        raise ScaffoldError(
            "template keys cannot be derived: " + ", ".join(unsupported)
        )
    for key, replacement in replacements.items():
        for template_key, template in manifest.items():
            allowed_group_prefix = (
                template_key in GROUP_PLACEHOLDER_KEYS
                and key in GROUP_PLACEHOLDER_KEYS
                and replacement.startswith(template)
            )
            if template in replacement and not allowed_group_prefix:
                raise ScaffoldError(
                    f"replacement for {key} contains a template placeholder"
                )
    return replacements


def project_files(root: Path, skill_root: Path | None = None):
    def raise_walk_error(error: OSError) -> None:
        raise error

    excluded_skill_root = (skill_root or SKILL_ROOT).resolve()
    for directory, children, names in os.walk(root, onerror=raise_walk_error):
        relative = Path(directory).relative_to(root)
        children[:] = [
            name
            for name in sorted(children)
            if not (
                any(part in IGNORED_DIRS for part in (relative / name).parts)
                or (Path(directory) / name).resolve() == excluded_skill_root
            )
        ]
        for name in sorted(names):
            path = Path(directory) / name
            if path.is_symlink() or not path.is_file():
                continue
            if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
                continue
            yield path, path.relative_to(root)


def project_maven_group(content: bytes) -> MavenGroupElement | None:
    parser = expat.ParserCreate()
    depth = 0
    text_start: int | None = None
    text_parts: list[str] = []
    nested_content = False
    groups: list[MavenGroupElement] = []

    def local_name(name: str) -> str:
        return name.rsplit(":", 1)[-1]

    def on_start(name: str, _attributes: dict[str, str]) -> None:
        nonlocal depth, text_start, text_parts, nested_content
        depth += 1
        if depth == 2 and local_name(name) == "groupId" and text_start is None:
            opening_end = content.find(b">", parser.CurrentByteIndex)
            if opening_end == -1:
                raise ScaffoldError("invalid groupId element in pom.xml")
            text_start = opening_end + 1
            text_parts = []
            nested_content = False
        elif depth > 2 and text_start is not None:
            nested_content = True

    def on_text(text: str) -> None:
        if text_start is not None:
            text_parts.append(text)

    def on_end(name: str) -> None:
        nonlocal depth, text_start, text_parts, nested_content
        if depth == 2 and local_name(name) == "groupId" and text_start is not None:
            if nested_content:
                raise ScaffoldError(
                    "project groupId in pom.xml must contain plain text"
                )
            groups.append(
                MavenGroupElement(
                    value="".join(text_parts).strip(),
                    text_start=text_start,
                    text_end=parser.CurrentByteIndex,
                )
            )
            text_start = None
            text_parts = []
        depth -= 1

    parser.StartElementHandler = on_start
    parser.CharacterDataHandler = on_text
    parser.EndElementHandler = on_end
    try:
        parser.Parse(content, True)
    except expat.ExpatError as error:
        raise ScaffoldError(f"pom.xml is not valid XML: {error}") from error

    if len(groups) > 1:
        raise ScaffoldError("pom.xml has multiple project groupId elements")
    return groups[0] if groups else None


def java_package_pattern(package: str) -> re.Pattern[bytes]:
    return re.compile(
        rb"(?m)^(\s*package\s+)" + re.escape(package.encode()) + rb"(\s*;)"
    )


def discover(root: Path, manifest: dict[str, str]) -> dict[str, dict[str, object]]:
    locations = {key: set() for key in manifest}
    for path, relative in project_files(root):
        content = path.read_bytes()
        for key, template in manifest.items():
            if key == "maven_group_id":
                group = (
                    project_maven_group(content)
                    if relative == Path("pom.xml")
                    else None
                )
                found = group is not None and group.value == template
            elif key == "java_base_package":
                found = (
                    path.suffix.lower() == ".java"
                    and java_package_pattern(template).search(content) is not None
                )
            else:
                encoded = template.encode()
                found = encoded in relative.as_posix().encode() or encoded in content
            if found:
                locations[key].add(relative.as_posix())

    return {
        key: {
            "template_value": manifest[key],
            "locations": sorted(found),
        }
        for key, found in locations.items()
        if found
    }


def replace_maven_group(content: bytes, template: str, replacement: str) -> bytes:
    group = project_maven_group(content)
    if group is None or group.value != template:
        raise ScaffoldError("maven group placeholder was not found in pom.xml")
    inner = content[group.text_start : group.text_end]
    if inner.strip() != template.encode():
        raise ScaffoldError("project groupId in pom.xml must contain plain text")
    left_padding = inner[: len(inner) - len(inner.lstrip())]
    right_padding = inner[len(inner.rstrip()) :]
    rendered = html.escape(replacement, quote=True).encode()
    return (
        content[: group.text_start]
        + left_padding
        + rendered
        + right_padding
        + content[group.text_end :]
    )


def render_file(
    source: Path,
    relative: Path,
    content: bytes,
    replacements: list[tuple[str, str, str]],
) -> tuple[Path, bytes]:
    target = relative
    rendered = content
    for key, template, replacement in replacements:
        if key == "maven_group_id":
            if relative == Path("pom.xml"):
                rendered = replace_maven_group(rendered, template, replacement)
        elif key == "java_base_package":
            if source.suffix.lower() != ".java":
                continue
            rendered_pattern = java_package_pattern(template)
            replacement_bytes = replacement.encode()
            updated, count = rendered_pattern.subn(
                lambda match, replacement_bytes=replacement_bytes: (
                    match.group(1) + replacement_bytes + match.group(2)
                ),
                rendered,
            )
            if count > 1:
                raise ScaffoldError(
                    f"Java package placeholder occurs multiple times "
                    f"in {relative.as_posix()}"
                )
            template_path = template.replace(".", "/")
            replacement_path = replacement.replace(".", "/")
            target_path = f"/{target.as_posix()}/"
            if f"/{replacement_path}/" not in target_path:
                target = Path(
                    target.as_posix().replace(template_path, replacement_path)
                )
            if count:
                rendered = updated
        else:
            target = Path(target.as_posix().replace(template, replacement))
            encoded_replacement = (
                html.escape(replacement, quote=True)
                if source.suffix.lower() == ".xml"
                else replacement
            ).encode()
            rendered = rendered.replace(template.encode(), encoded_replacement)
    return target, rendered


def validate_target(target: PurePosixPath) -> None:
    if (
        target.is_absolute()
        or "\\" in target.as_posix()
        or any(part in ("", ".", "..") for part in target.parts)
    ):
        raise ScaffoldError(f"unsafe generated path: {target.as_posix()}")


def is_application_class_move(
    source: Path,
    target: Path,
    replacements: list[tuple[str, str, str]],
) -> bool:
    application_class = next(
        (
            (template, replacement)
            for key, template, replacement in replacements
            if key == "application_class_name"
        ),
        None,
    )
    if application_class is None:
        return False
    template, replacement = application_class
    return (
        source.suffix.lower() == ".java"
        and target.suffix.lower() == ".java"
        and source.name == f"{template}.java"
        and target.name == f"{replacement}.java"
    )


def plan_changes(
    root: Path,
    replacements: list[tuple[str, str, str]],
) -> list[PlannedFile]:
    plans: list[PlannedFile] = []
    targets: set[Path] = set()
    for source, relative in project_files(root):
        original = source.read_bytes()
        relative_target, rendered = render_file(
            source, relative, original, replacements
        )
        safe_target = PurePosixPath(relative_target.as_posix())
        validate_target(safe_target)
        target = root / Path(*safe_target.parts)
        if target == source and rendered == original:
            continue
        if target in targets:
            raise ScaffoldError(f"multiple files map to {target.relative_to(root)}")
        if target != source and target.exists():
            recoverable = (
                is_application_class_move(source, target, replacements)
                and target.is_file()
                and not target.is_symlink()
                and target.read_bytes() == rendered
            )
            if not recoverable:
                raise ScaffoldError(
                    f"generated path already exists: {target.relative_to(root)}"
                )
        targets.add(target)
        plans.append(PlannedFile(source, target, rendered))
    return plans


def remove_empty_source_directories(root: Path, moved_sources: list[Path]) -> None:
    parents = sorted(
        {source.parent for source in moved_sources},
        key=lambda path: len(path.parts),
        reverse=True,
    )
    for parent in parents:
        while parent != root:
            try:
                parent.rmdir()
            except OSError as error:
                if error.errno not in (
                    errno.EEXIST,
                    errno.ENOENT,
                    errno.ENOTEMPTY,
                ):
                    raise
                break
            parent = parent.parent


def write_plan(root: Path, plans: list[PlannedFile]) -> tuple[int, int]:
    moved_sources = []
    for plan in plans:
        if plan.target == plan.source:
            plan.source.write_bytes(plan.content)
        else:
            plan.target.parent.mkdir(parents=True, exist_ok=True)
            plan.source.replace(plan.target)
            plan.target.write_bytes(plan.content)
            moved_sources.append(plan.source)

    remove_empty_source_directories(root, moved_sources)
    return len(plans), len(moved_sources)


def apply(
    root: Path, inputs: dict[str, object], manifest_file: Path
) -> dict[str, object]:
    manifest = load_manifest(manifest_file)
    found = discover(root, manifest)
    if not found:
        raise ScaffoldError("no current template values were found")

    derived = derive_replacements(manifest, inputs)
    replacements = [(key, manifest[key], derived[key]) for key in found]
    plans = plan_changes(root, replacements)
    updated, renamed = write_plan(root, plans)

    remaining = discover(root, manifest)
    if remaining:
        raise ScaffoldError("template values remain: " + ", ".join(sorted(remaining)))
    return {
        "status": "ok",
        "root": str(root),
        "updated_files": updated,
        "renamed_files": renamed,
        "template_values_remaining": 0,
    }


def parse_arguments(
    arguments: Sequence[str] | None,
) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("inspect", "apply"):
        command = commands.add_parser(name)
        command.add_argument("--root", type=Path)
        command.add_argument("--manifest", type=Path, default=MANIFEST)
    commands.choices["apply"].add_argument("--inputs-json", required=True)
    return parser.parse_args(arguments)


def main(arguments: Sequence[str] | None = None) -> int:
    parsed = parse_arguments(arguments)
    root = (parsed.root or Path.cwd()).expanduser().resolve()
    manifest_file = parsed.manifest.expanduser().resolve()
    if not root.is_dir():
        print(
            f"Scaffold failed: project root does not exist: {root}",
            file=sys.stderr,
        )
        return 2
    try:
        if parsed.command == "inspect":
            manifest = load_manifest(manifest_file)
            found = discover(root, manifest)
            result = {
                "root": str(root),
                "template_value_count": len(found),
                "values": found,
            }
        else:
            result = apply(
                root,
                parse_json_object(parsed.inputs_json, "inputs JSON"),
                manifest_file,
            )
    except (OSError, ScaffoldError) as error:
        print(f"Scaffold failed: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
