# Agent Instructions

## Validation Commands

- If only documentation or editor files changed, run `./mvnw -q editorconfig:check` and `git diff --check` before finishing.
- After implementing a code-change request without a commit or push, run `make lint`.
- During iteration, use the smallest relevant compile or test command. Never run `make analyze` or `make security` after every edit.
- Before a commit-only request with non-documentation changes, run `make format` and `make validate`.
- Before pushing `src/main/java/**`, `src/test/java/**`, `pom.xml`, `config/checkstyle/**`, or `config/pmd/**` changes, run `make analyze`.
- Before other non-documentation pushes, run `make validate`.
- Before pushing `pom.xml`, also run `make security`. If `NVD_API_KEY` is unavailable, report the check as blocked; never skip it silently.
- For a combined commit and push request with non-documentation changes, run `make format` and the applicable push gate once.
