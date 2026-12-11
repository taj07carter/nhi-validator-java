# NHI Validator Java

A Java service for validating New Zealand National Health Index identifiers.

## Getting Started

List the available project commands:

```shell
make help
```

## Quality

- **Spotless + google-java-format:** deterministic Java formatting.
- **EditorConfig:** cross-platform file and editor conventions.
- **Checkstyle:** organization and source-structure policy.
- **PMD:** source-level correctness, concurrency, performance, and security checks.
- **Error Prone + SpotBugs:** compiler-time and bytecode bug detection.
- **Maven Enforcer:** Java/Maven requirements and dependency convergence.
- **JaCoCo:** test coverage reporting.

### Quality Rule References

- [Checkstyle documentation](https://checkstyle.org/checks.html) — [project rules](config/checkstyle/checkstyle.xml)
- [PMD Java rules](https://docs.pmd-code.org/latest/pmd_rules_java.html) — [project ruleset](config/pmd/ruleset.xml)
