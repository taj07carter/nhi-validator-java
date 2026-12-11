# NHI Validator Java

A Java service for validating New Zealand National Health Index identifiers.

## Getting Started

List the available project commands:

```shell
make help
```

## Quality Checks

Core project checks run both locally and in CI/CD:

- **Spotless + google-java-format:** deterministic Java formatting.
- **EditorConfig:** cross-platform file and editor conventions.
- **Checkstyle:** organization and source-structure policy.
- **PMD:** source-level correctness, concurrency, performance, and security checks.
- **Error Prone + SpotBugs:** compiler-time and bytecode bug detection.
- **Maven Enforcer:** Java/Maven requirements and dependency convergence.
- **JaCoCo:** test coverage reporting.

Optional local check:

- **OWASP Dependency-Check:** dependency vulnerability scanning (`NVD_API_KEY` required).

### Quality Rule References

- [Checkstyle documentation](https://checkstyle.org/checks.html) — [project rules](config/checkstyle/checkstyle.xml)
- [PMD Java rules](https://docs.pmd-code.org/latest/pmd_rules_java.html) — [project ruleset](config/pmd/ruleset.xml)

## CI/CD Security

Platform-owned security controls are injected into CI/CD through GitLab Ultimate
policies:

- Dependency Scanning
- CycloneDX SBOM
- Container Scanning
- SAST
- Secret Detection
- IaC Scanning
- License Compliance and Dependency List
- DAST
- Fuzz Testing
