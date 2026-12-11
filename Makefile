.DEFAULT_GOAL := help

MVNW := ./mvnw

.PHONY: help run format lint validate analyze security

help: ## List available targets
	@awk -F':.*## ' '/^[a-z-]+:.*## /{printf "%-12s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

run: ## Start the Spring Boot application locally
	$(MVNW) spring-boot:run

format: ## Format Java source files
	$(MVNW) spotless:apply

lint: ## Run fast formatting and static-analysis checks
	$(MVNW) compile editorconfig:check spotless:check checkstyle:check pmd:check

validate: ## Run the clean build and fast quality gate
	$(MVNW) clean verify

analyze: ## Run the full quality gate with deep analysis
	$(MVNW) clean verify -Pdeep-analysis

security: ## Scan dependencies for known vulnerabilities
	@if [ -z "$$NVD_API_KEY" ]; then echo "NVD_API_KEY is required; configure an NVD API key before running make security" >&2; exit 2; fi
	$(MVNW) dependency-check:check
