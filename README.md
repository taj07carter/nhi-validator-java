# Template Project

Template project description.

## Prerequisites

To initialise and work on the project locally, you need:

- Git
- JDK 25
- GNU Make
- Docker with Docker Compose v2
- Python 3.10+
- uv

Maven uses `./mvnw`; PostgreSQL runs in Docker.

## Supported Local Development Platforms

- macOS
- Linux
- Windows with WSL2 (native Windows is not supported)

## Getting Started

### Initial Setup

For a newly created repository, complete these steps once:

1. **Strongly recommended:** follow the [DAP Agentic Toolkit instructions](https://github.com/healthnz/dap-agentic-toolkit) to add the marketplace and install the `hnz-common` plugin.
2. **Required:** from the repository root, ask your coding agent to use `hnz-scaffold-java-spring` to initialise the project identity.

### Available Commands

View all available project commands:

```shell
make help
```

## Development Workflows

Run the application on the host without Docker:

```shell
make run
```

### Local Containers

Container workflows:

- `make local-db-up` / `make local-db-down`: Postgres only
- `make local-app-up` / `make local-app-down`: application only
- `make local-stack-up` / `make local-stack-down`: application and Postgres

Container commands copy `.env.example` to `.env` without overwriting it. PostgreSQL credentials are stored in `.env` and `.secrets/postgres-password`.

The configured PostgreSQL MCP server starts on demand and connects through Compose.

### Container Images

Build images separately when needed:

```shell
make local-image-build
make release-image-build
```

Local images use the `:local` tag. Release images use the Maven project version and reject `SNAPSHOT` versions.

### Testing

Run the test suites independently:

```shell
make test
make integration-test
```

## Development Practices

### Version Control

Use **trunk-based development**.

### Spec-Driven Development

To enable spec-driven development, install **Spec Kit** with its **BDD extension**.

#### Setup

Choose one integration:

```shell
make speckit-install SPECKIT_AGENT=copilot
```

`claude` and `kiro-cli` are also supported. Confirm the BDD trust prompt with `y` when shown.

Rerun with another `SPECKIT_AGENT` to switch; only one integration is active.

Upgrade with the same agent:

```shell
make speckit-upgrade SPECKIT_AGENT=copilot
```

Commit or stash first. Do not delete `.specify`. Update release pins in [make/speckit.mk](make/speckit.mk), then review the generated diff.

#### Workflow

Run each command in the selected coding agent and review its output.

Normal feature flow:

1. `/speckit-constitution` — project principles; once.
2. `/speckit-specify` — feature specification.
3. `/speckit-bdd-scenarios` — Gherkin scenarios.
4. `/speckit-bdd-scaffold` — failing step stubs.
5. `/speckit-plan` — implementation plan.
6. `/speckit-tasks` — ordered tasks.
7. `/speckit-implement` — implement until tests pass.
8. `/speckit-bdd-verify` — requirement coverage.
9. `/speckit-converge` — find remaining work; repeat if needed.

If BDD hooks run scenarios or scaffolding, do not repeat those steps.

Optional quality gates:

- `/speckit-clarify` after step 2 for underspecified behavior.
- `/speckit-checklist` after step 5 for requirements review.
- `/speckit-analyze` after step 6 for spec/plan/task consistency.

Kiro uses dotted commands, for example `/speckit.specify`.

## Quality Checks

### Core Checks

Run with `make validate` locally or in CI/CD. This runs:

- **Spotless + google-java-format:** deterministic Java formatting.
- **EditorConfig:** cross-platform file and editor conventions.
- **Checkstyle:** Google Java Style and source-structure policy.
- **PMD:** source-level correctness, concurrency, performance, and security checks.
- **Error Prone:** compiler-time bug detection.
- **Maven Enforcer:** runtime, dependency, plugin-version, repository, bytecode, and banned-artifact policies.
- **Failsafe:** integration-test lifecycle.

### Deep Analysis

Run with `make analyze` to include the core checks plus:

- **SpotBugs:** bytecode bug detection.
- **JaCoCo:** test coverage reporting.

### Dependency Maintenance

Run these commands explicitly when dependency maintenance or additional security coverage is needed:

- **OWASP Dependency-Check:** dependency vulnerability scanning (`NVD_API_KEY` required).
  - `make security-scan` scans dependencies for known vulnerabilities.
- **Versions Maven Plugin:** dependency and plugin version management.
  - `make dependency-update-report` reports eligible stable updates, including majors that require approval.
  - `make dependency-update` applies eligible stable non-major updates after the seven-day release age and runs the deep-analysis gate.

### Quality Rule References

- [Checkstyle documentation](https://checkstyle.org/checks.html) — [Google Java Style rules](config/checkstyle/google_checks.xml) and [project suppressions](config/checkstyle/suppressions.xml)
- [PMD Java rules](https://docs.pmd-code.org/latest/pmd_rules_java.html) — [project ruleset](config/pmd/ruleset.xml)

## CI/CD Security

Configure platform-owned security controls in the chosen CI/CD platform:

- Dependency Scanning
- CycloneDX SBOM
- Container Scanning
- SAST
- Secret Detection
- IaC Scanning
- License Compliance and Dependency List
- DAST
- Fuzz Testing
