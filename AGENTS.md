# Agent Instructions

## Architecture Overview

### Architectural Style

- Use **Vertical Slice Architecture (VSA)**: organise by capability or use case.
- Add dependencies and structure only when a feature requires them.

#### Slice Organisation

- Never create global `controller`, `service`, `repository`, `domain`, or `infrastructure` packages.
- Keep slice-local subpackages feature-owned.
- Each slice owns transport, validation, orchestration, domain rules, persistence, and external integration.
- Each slice owns its models, mappings, and configuration.
- Keep slice types package-private by default. Expose them only for Spring discovery, generated code, or an explicit cross-slice contract.
- Keep slices self-contained. Extract shared code only after at least two slices need the same concrete behaviour.
- Do not create generic service, repository, handler, or utility layers.
- Share only application bootstrap, cross-cutting infrastructure, and explicit cross-slice contracts.
- Share domain concepts only when their meaning and invariants match across slices.
- Put no feature rules or orchestration in shared code.

#### Component Responsibilities

- Controllers and message handlers are transport adapters. They decode and transport-validate input, invoke one use case, and map output/errors.
- Transport validation checks required wire fields and formats. It does not enforce business rules.
- Transport adapters perform no business logic, transaction management, persistence, or external I/O.
- Feature-local domain models own invariants, business validation, calculations, state transitions, and state-dependent decisions.
- Domain models depend on no Spring, persistence, transport, or AWS types and perform no I/O.
- Use-case services validate commands at the service boundary before orchestration.
- Command validation checks state-independent, caller-independent input. It does not replace domain invariants.
- Use-case services own workflows and transaction boundaries. They coordinate domain objects through slice-local repository and gateway interfaces.
- Services never inject `EntityManager`, Spring Data repositories, AWS clients, or other infrastructure implementations.
- Define repository and gateway interfaces in the owning slice. Adapters implement them.
- Persistence adapters own queries, database calls, entities, and infrastructure-exception mappings.
- External-service adapters own SDK calls, external payloads, and infrastructure-exception mappings.

#### Model Boundaries and Mapping

- Keep HTTP/message DTOs, use-case commands/results, domain models, database entities, and external payloads separate. Never expose one boundary model as another.
- Never persist a transport or domain type directly. Never put transport or persistence annotations on domain or use-case types.
- Controllers and handlers map DTOs to commands and results to output DTOs. Adapters map domain models to and from database or external types.
- Use feature-local MapStruct mappers for explicit boundary mappings. Use factories or constructors when generated mapping could bypass a domain invariant.

#### Configuration and Cross-Slice Contracts

- Put feature properties, `@ConfigurationProperties`, adapter beans, and slice wiring in the owning slice.
- Put application bootstrap and global client factories in `shared/configuration`.
- Put security, OpenAPI, observability, and other project-wide infrastructure in `shared/configuration`.
- Keep feature rules and orchestration out of `shared/configuration`.
- Make cross-slice dependencies explicit through public commands, events, or stable interfaces. Never access another slice's internals or package-private types.

#### Execution and Messaging

- Use synchronous use cases for HTTP and dedicated asynchronous workers for messages.
- Define boundary validation, idempotency, retry ownership, and failure/dead-letter behaviour for every message flow.

### Project Structure

- Keep each capability directly under `<base-package>`. Keep slices flat by default; add subpackages only when a slice's navigation requires them.
- Organise tests under the same capability as the code they verify.
- Name fast unit and slice tests `*Test`; name integration tests `*IT`.

```text
src/main/java/<base-package>/
|-- <Application>.java
|-- shared/
|   `-- configuration/            # Global infrastructure, e.g. clients, security, OpenAPI, observability
`-- <capability-or-use-case>/     # Complete feature slice, e.g. transport, rules, ports, adapters, models, mappings, configuration
src/main/resources/
|-- application*.yml
`-- db/migration/
src/test/java/<base-package>/
`-- <capability-or-use-case>/
```

### Key Technologies

- **Java 25** as the implementation language.
- **Spring Boot 4** for configuration, dependency injection, and lifecycle.
- **Spring Boot Actuator** for health and operational endpoints.
- **Spring MVC** for HTTP endpoints and middleware.
- **Spring Security OAuth 2.0 Resource Server** for bearer-token authentication, JWT validation, and authorisation.
- **Jakarta Bean Validation** for transport DTO and command validation.
- **OpenAPI 3** with **springdoc-openapi** for the HTTP contract.
- **MapStruct** for boundary mappings.
- **PostgreSQL**, **Spring Data JPA + Hibernate**, and **HikariCP** for slices that adopt persistence.
- **Flyway** for database migrations.
- **AWS SDK for Java 2.x** for AWS integrations.
- Add **Spring Cloud AWS** only when the AWS SDK lacks a required Spring-managed listener or lifecycle capability. Keep it aligned with Spring Boot.
- **SLF4J 2 fluent API** with **Logback** for structured logging.
- **Micrometer + OpenTelemetry** for metrics, traces, and AWS propagation.
- **JUnit 5**, **AssertJ**, and **Mockito** for tests.
- **MockMvc** for HTTP tests.
- **Testcontainers** for supported persistence and cloud integration tests when those integrations are present.
- **Maven** for dependency and build management.
- **Spotless, Checkstyle, PMD, Error Prone, and SpotBugs** for code quality.
- **Docker** with layered jars and a minimal runtime image.
- **Terraform** for infrastructure as code.

### Integration Boundaries

#### Clients and Adapters

- Keep AWS requests, response translation, resource handling, and exception mapping in the owning slice.
- Share an adapter only for the same operation and semantics across slices.
- Use synchronous AWS clients by default. Use an asynchronous client only for a required non-blocking completion chain, and document the choice in the slice.
- Use the AWS default credential provider chain. Never configure access keys.

#### Security

- Keep endpoint-specific authorisation requirements with the owning slice's transport adapter.

#### Resources and Messaging

- Externalise regions and resource identifiers through Spring configuration.
- Validate and deserialise messages at the handler boundary. Process the mapped command idempotently.
- Let broker policy control retry and dead-letter scheduling. A slice may own retry policy only through an explicit documented exception.
- Keep storage-key and message-envelope conventions in the owning slice.

## Validation Commands

- Documentation/editor-only: `./mvnw -q editorconfig:check` and `git diff --check`.
- Other uncommitted changes: `make lint`.
- During iteration: run the smallest relevant compile/test. Do not repeatedly run `make analyze` or `make security-scan`.
- Before committing Java changes: `make format`.
- Before a non-documentation commit: `make validate`.
- Before pushing `src/main/java/**` or `src/test/java/**`: `make analyze`.
- Before pushing `pom.xml`, `config/checkstyle/**`, or `config/pmd/**`: `make analyze`.
- Before other non-documentation pushes: `make validate`.
- Before pushing `pom.xml`: also run `make security-scan`. If `NVD_API_KEY` is unavailable, report the gate as blocked.
- Commit plus push: run `make format` for Java, then the applicable push gate.
