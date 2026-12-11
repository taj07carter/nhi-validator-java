.DEFAULT_GOAL := help

MVNW := ./mvnw

# Build and quality commands
.PHONY: help run format lint test integration-test validate analyze

# Dependency maintenance commands
.PHONY: security-scan dependency-update-report dependency-update

help: ## List available targets
	@awk -F':.*## ' '/^[a-z-]+:.*## / { printf "%-24s  %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

run: ## Start the Spring Boot application locally
	$(MVNW) spring-boot:run

format: ## Format Java source files
	$(MVNW) spotless:apply

lint: ## Run fast formatting and static-analysis checks
	$(MVNW) compile editorconfig:check spotless:check checkstyle:check pmd:check

test: ## Run unit tests
	$(MVNW) test

integration-test: ## Run integration tests
	$(MVNW) test-compile failsafe:integration-test failsafe:verify

validate: ## Run the clean build and fast quality gate
	$(MVNW) clean verify

analyze: ## Run the full quality gate with deep analysis
	$(MVNW) clean verify -Pdeep-analysis

security-scan: ## Scan dependencies for known vulnerabilities
	@if [ -z "$$NVD_API_KEY" ]; then echo "NVD_API_KEY is required; configure an NVD API key before running make security-scan" >&2; exit 2; fi
	$(MVNW) dependency-check:check

dependency-update-report: ## Report eligible stable dependency and plugin updates
	$(MVNW) versions:display-parent-updates versions:display-property-updates versions:display-dependency-updates versions:display-plugin-updates -DallowMajorUpdates=true

dependency-update: ## Apply eligible stable non-major updates and validate
	$(MVNW) versions:update-parent -DallowMajorUpdates=false
	$(MVNW) versions:update-properties -DallowMajorUpdates=false
	$(MVNW) versions:use-latest-releases -DallowMajorUpdates=false -DprocessDependencies=true -DprocessDependencyManagement=false -DprocessPlugins=true
	$(MAKE) analyze
	$(MAKE) dependency-update-report
