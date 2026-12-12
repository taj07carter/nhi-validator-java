.DEFAULT_GOAL := help

MVNW := ./mvnw
COMPOSE := docker compose

# Application and local workflows
.PHONY: help run
.PHONY: local-db-up local-db-down
.PHONY: local-app-up local-app-down
.PHONY: local-stack-up local-stack-down

# Image and quality commands
.PHONY: local-image-build release-image-build
.PHONY: format lint test integration-test validate analyze

# Internal workflow helpers
.PHONY: local-env-setup local-db-setup local-db-mcp-down local-app-wait

# Dependency maintenance commands
.PHONY: security-scan dependency-update-report dependency-update

help: ## List available targets
	@awk -F':.*## ' '/^[a-z-]+:.*## / { printf "%-24s  %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

run: ## Run the application on the host
	$(MVNW) spring-boot:run

local-env-setup:
	@if [ ! -f .env ]; then cp .env.example .env; fi

local-db-setup: local-env-setup
	@mkdir -p .secrets
	@if [ ! -s .secrets/postgres-password ]; then \
		umask 077; \
		openssl rand -hex 32 > .secrets/postgres-password; \
	fi
	@chmod 600 .secrets/postgres-password

local-db-up: local-db-setup ## Start Postgres
	$(COMPOSE) --profile db up -d --wait postgres

local-db-mcp-down:
	@containers="$$( $(COMPOSE) --profile db --profile mcp ps -aq postgres-mcp)"; \
		if [ -n "$$containers" ]; then docker rm -f $$containers >/dev/null; fi

local-db-down: local-db-mcp-down ## Stop and remove Postgres and MCP
	$(COMPOSE) --profile db rm -sf postgres

local-app-up: local-env-setup local-image-build ## Build and start the application
	$(COMPOSE) --profile app up -d app
	$(MAKE) --no-print-directory local-app-wait

local-app-down: ## Stop and remove the application
	$(COMPOSE) --profile app rm -sf app

local-app-wait: local-env-setup
	@. ./.env; \
		attempt=0; \
		until curl --fail --silent \
			"http://127.0.0.1:$${APP_PORT}/actuator/health/readiness" >/dev/null; do \
			attempt=$$((attempt + 1)); \
			if [ "$$attempt" -ge 60 ]; then \
				echo "Application did not become ready within 60 seconds" >&2; \
				$(COMPOSE) --profile app logs --tail 100 app; \
				exit 1; \
			fi; \
			sleep 1; \
		done

local-stack-up: local-db-setup local-image-build ## Build and start the application and Postgres
	$(COMPOSE) --profile app --profile db up -d --wait app postgres
	$(MAKE) --no-print-directory local-app-wait

local-stack-down: local-db-mcp-down ## Stop and remove the application, Postgres, and MCP
	$(COMPOSE) --profile app --profile db down

local-image-build: local-env-setup ## Build the local application OCI image
	$(MVNW) -DskipTests spring-boot:build-image

release-image-build: ## Build a versioned release OCI image
	$(MVNW) -Prelease-image -DskipTests spring-boot:build-image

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
