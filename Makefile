.DEFAULT_GOAL := help

MVNW := ./mvnw

.PHONY: help run format lint validate analyze

help: ## List available targets
	@awk -F':.*## ' '/^[a-z-]+:.*## /{printf "%-12s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

run: ## Start the Spring Boot application locally
	$(MVNW) spring-boot:run

format: ## Format Java source files
	$(MVNW) spotless:apply

lint: ## Check Java formatting and static analysis
	$(MVNW) compile editorconfig:check spotless:check checkstyle:check pmd:check

validate: ## Run a clean build and test the project
	$(MVNW) clean verify

analyze: ## Run deep bug detection and coverage analysis
	$(MVNW) clean verify -Pdeep-analysis
