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

Start PostgreSQL, then run the application on the host:

```shell
make local-db-up
make run
```

`make run` sources the non-secret values from `.env` and reads the generated password from
`.secrets/postgres-password`. It does not write the password into an environment file.

### Local Containers

Container workflows:

- `make local-db-up` / `make local-db-down`: Postgres only
- `make local-app-up` / `make local-app-down`: application only; Postgres must already be running
- `make local-stack-up` / `make local-stack-down`: application and Postgres

Container commands copy `.env.example` to `.env` without overwriting it. PostgreSQL credentials are stored in `.env` and `.secrets/postgres-password`.

The configured PostgreSQL MCP server starts on demand and connects through Compose.

### Database Configuration

The application fails before completing startup if a required database setting is missing or
invalid. It does not provide production defaults for the endpoint, credentials, or TLS mode.

Production deployments must provide:

| Setting | Required value |
| --- | --- |
| `DATABASE_URL` | A `jdbc:postgresql://host/database` URL without embedded credentials |
| `DATABASE_USERNAME` | The runtime database username |
| `DATABASE_PASSWORD` | The secret-injected runtime password |
| `DATABASE_SSL_MODE` | `verify-full` for production |

The password may instead be mounted at `/run/secrets/database-password`; Spring Boot imports that
file without logging or copying its contents. Deployment configuration must reference a secrets
manager or mounted secret and must not contain the plaintext password.

If the database uses a private CA, configure the PostgreSQL JDBC driver to trust that CA through
the runtime trust store or an appropriate `sslrootcert` URL parameter. Do not weaken the
production TLS mode to make certificate configuration pass.

Pool and connection timing settings have safe base defaults and may be overridden:

| Setting | Base default |
| --- | ---: |
| `DATABASE_MAX_POOL_SIZE` | `10` |
| `DATABASE_MIN_IDLE` | `2` |
| `DATABASE_CONNECTION_TIMEOUT_MS` | `10000` |
| `DATABASE_VALIDATION_TIMEOUT_MS` | `5000` |
| `DATABASE_IDLE_TIMEOUT_MS` | `600000` |
| `DATABASE_MAX_LIFETIME_MS` | `1800000` |
| `DATABASE_KEEPALIVE_TIME_MS` | `300000` |
| `DATABASE_CONNECT_TIMEOUT_SECONDS` | `10` |
| `DATABASE_SOCKET_TIMEOUT_SECONDS` | `30` |
| `DATABASE_CONNECT_RETRIES` | `6` |
| `DATABASE_BATCH_SIZE` | `50` |

Set pool and timeout values explicitly in every production deployment. Size `maximum-pool-size`
per application replica so that:

```text
maximum pool size x application replicas < database connection limit - reserved connections
```

Keep `minimum-idle` no greater than `maximum-pool-size`, and account for migration, monitoring,
administration, and deployment overlap connections. Readiness includes the database health
indicator, so a connection failure prevents the application from becoming ready.

The local `.env.example` uses `DATABASE_SSL_MODE=disable` because the bundled PostgreSQL container
is only exposed on the loopback interface. This value is for local development, not production.
`DATABASE_SQL_LOG_LEVEL` is `OFF` by default; SQL parameter logging remains disabled.

The Testcontainers suite runs the same pinned PostgreSQL 19 image as Compose. The
Spring-Boot-managed Flyway version currently reports that PostgreSQL 19 is newer than its latest
verified PostgreSQL major, so keep this pairing under explicit compatibility testing when either
side is upgraded.

### Database Migrations

Flyway runs during application startup and validates the database before Hibernate starts.
Schema creation and mutation are owned by versioned migrations in
[`src/main/resources/db/migration`](src/main/resources/db/migration), not by Hibernate:

- `ddl-auto` is `validate`
- destructive Flyway clean operations are disabled
- out-of-order migrations and baseline-on-migrate are disabled
- invalid or failed migrations prevent startup

Each persistence capability owns its migration and models. Do not put schema changes in ad hoc
scripts or enable Hibernate automatic schema synchronisation.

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
