.DEFAULT_GOAL := help

MVNW := ./mvnw

.PHONY: help run validate

help: ## List available targets
	@awk -F':.*## ' '/^[a-z-]+:.*## /{printf "%-12s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

run: ## Start the Spring Boot application locally
	$(MVNW) spring-boot:run

validate: ## Run a clean build and test the project
	$(MVNW) clean verify
