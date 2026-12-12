# NHI Validator Java

A Java service for validating New Zealand National Health Index identifiers.

## Getting Started

List the available project commands:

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

Container commands create `.env` from `.env.example` without overwriting it. Postgres credentials are in `.env` and `.secrets/postgres-password`.

The PostgreSQL MCP server starts and connects to the local database.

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

## Version Control

This repository uses **trunk-based development**, with short-lived feature branches merged into `main`.

## Quality Checks

### Core Checks

Run with `make validate` locally or in CI/CD. This runs:

- **Spotless + google-java-format:** deterministic Java formatting.
- **EditorConfig:** cross-platform file and editor conventions.
- **Checkstyle:** organization and source-structure policy.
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

- [Checkstyle documentation](https://checkstyle.org/checks.html) — [project rules](config/checkstyle/checkstyle.xml)
- [PMD Java rules](https://docs.pmd-code.org/latest/pmd_rules_java.html) — [project ruleset](config/pmd/ruleset.xml)

## CI/CD Security

Platform-owned security controls are injected into CI/CD through GitLab policies:

- Dependency Scanning
- CycloneDX SBOM
- Container Scanning
- SAST
- Secret Detection
- IaC Scanning
- License Compliance and Dependency List
- DAST
- Fuzz Testing
