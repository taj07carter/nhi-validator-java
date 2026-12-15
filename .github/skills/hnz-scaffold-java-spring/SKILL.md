---
name: hnz-scaffold-java-spring
description: >
  Scaffold Java Spring projects in place. Use when initialising or stamping project identity into an HNZ Java Spring template.
metadata:
  author: Health New Zealand
  version: "1.0.0"
---

# Scaffold a Java Spring Project

Run from the template repository root. Resolve `<skill-directory>` to this skill's base directory.

## 1. Inspect

Run:

```shell
uv run python -B "<skill-directory>/scripts/scaffold.py" inspect
```

If `template_value_count` is `0`, the project is already scaffolded. You MUST report this and stop.

## 2. Collect

Collect:

1. Project name (`<project-name>`).
2. One-line project description (`<project-description>`).
3. Maven group suffix (`<group-suffix>`) appended to `nz.govt.healthnz`, such as `nhi.patient` or `hsaap.provider`.
4. Approval or edits for the proposed artifact ID (`<artifact-id>`).
5. Whether spec-driven development will be used (`<use-sdd>`).
6. If `<use-sdd>` is true, the SDD agent (`<sdd-agent>`): `copilot`, `claude`, or `kiro-cli`.

### MUST

- Propose `<artifact-id>` as lowercase kebab-case `<capability>-<role>`. Common roles include:
  - `<capability>-service`: independently deployable HTTP or transactional business service.
  - `<capability>-consumer`: independently deployable message processor.
  - Another descriptive role when neither applies.
- Set `<group-id>` to `nz.govt.healthnz.<group-suffix>`.

### MUST NOT

- Ask for any other value.
- Add or change dependencies or build plugins during scaffolding.
- Infer `<group-suffix>` from `<artifact-id>` or `<project-name>`.
- Include Java, Spring, or other implementation technology in `<artifact-id>`.

## 3. Apply

Run:

```shell
uv run python -B "<skill-directory>/scripts/scaffold.py" apply --inputs-json '{
  "project_name": "<project-name>",
  "project_description": "<project-description>",
  "maven_group_id": "<group-id>",
  "maven_artifact_id": "<artifact-id>"
}'
```

## 4. Spec Kit

If `<use-sdd>` is true, run:

```shell
make speckit-install SPECKIT_AGENT=<sdd-agent>
```

## 5. Verify

```shell
uv run python -B "<skill-directory>/scripts/scaffold.py" inspect
make lint
docker compose --env-file .env.example config --quiet
```

Verify:

- [ ] `inspect` reports `template_value_count` as `0`.
- [ ] `make lint` completes successfully.
- [ ] Compose configuration validation completes successfully.
- [ ] `pom.xml` group matches `<group-id>`.
- [ ] `pom.xml` artifact matches `<artifact-id>`.
- [ ] Java package matches `<group-id>`.
- [ ] Java class name equals PascalCase(`<artifact-id>`) plus `Application`.
- [ ] Spring application name matches `<artifact-id>`.
- [ ] Compose project name matches `<artifact-id>`.
- [ ] Compose image name matches `<artifact-id>:local`.
- [ ] README name matches `<project-name>`.
- [ ] README description matches `<project-description>`.
- [ ] Database name matches `<capability>` with hyphens replaced by underscores.
- [ ] If `<use-sdd>` is true, the Spec Kit target completed.

## Maintaining the Template

For new placeholders, update `assets/scaffold-manifest.json`, derivation in `scripts/scaffold.py`, and all template locations. Test with:

```shell
COVERAGE_FILE=/tmp/nhi-scaffold.coverage uv run --with coverage python -B -m coverage run --branch --source="<skill-directory>/scripts" -m unittest discover -s "<skill-directory>/tests"
COVERAGE_FILE=/tmp/nhi-scaffold.coverage uv run --with coverage python -B -m coverage report --fail-under=90 -m
```
