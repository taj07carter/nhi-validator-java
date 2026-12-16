MVNW := ./mvnw
COMPOSE := docker compose

# Application and local workflows
.PHONY: run
.PHONY: local-db-up local-db-down
.PHONY: local-app-up local-app-down
.PHONY: local-stack-up local-stack-down

# Image and quality commands
.PHONY: local-image-build release-image-build
.PHONY: format lint test integration-test validate analyze

# Internal workflow helpers
.PHONY: _local-env-setup _local-db-setup _local-db-mcp-down _local-app-wait

# Dependency maintenance commands
.PHONY: security-scan dependency-update-report dependency-update

run: _local-db-setup ## Run the application on the host
	@. ./.env; \
		export DATABASE_URL="$${DATABASE_URL:-jdbc:postgresql://127.0.0.1:$${POSTGRES_PORT}/$${POSTGRES_DB}}"; \
		export DATABASE_USERNAME="$${DATABASE_USERNAME:-$${POSTGRES_USER}}"; \
		export DATABASE_SSL_MODE="$${DATABASE_SSL_MODE:-disable}"; \
		export DATABASE_PASSWORD="$$(cat .secrets/postgres-password)"; \
		$(MVNW) spring-boot:run

_local-env-setup:
	@if [ ! -f .env ]; then cp .env.example .env; fi

_local-db-setup: _local-env-setup
	@mkdir -p .secrets
	@if [ ! -s .secrets/postgres-password ]; then \
		umask 077; \
		openssl rand -hex 32 > .secrets/postgres-password; \
	fi
	@chmod 600 .secrets/postgres-password

local-db-up: _local-db-setup ## Start Postgres
	$(COMPOSE) --profile db up -d --wait postgres

_local-db-mcp-down:
	@containers="$$( $(COMPOSE) --profile db --profile mcp ps -aq postgres-mcp)"; \
		if [ -n "$$containers" ]; then docker rm -f $$containers >/dev/null; fi

local-db-down: _local-db-mcp-down ## Stop and remove Postgres and MCP
	$(COMPOSE) --profile db rm -sf postgres

local-app-up: _local-db-setup local-image-build ## Build and start the application
	$(COMPOSE) --profile app up -d app
	$(MAKE) --no-print-directory _local-app-wait

local-app-down: ## Stop and remove the application
	$(COMPOSE) --profile app rm -sf app

_local-app-wait: _local-env-setup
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

local-stack-up: _local-db-setup local-image-build ## Build and start the application and Postgres
	$(COMPOSE) --profile app --profile db up -d --wait app postgres
	$(MAKE) --no-print-directory _local-app-wait

local-stack-down: _local-db-mcp-down ## Stop and remove the application, Postgres, and MCP
	$(COMPOSE) --profile app --profile db down

local-image-build: _local-env-setup ## Build the local application OCI image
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
