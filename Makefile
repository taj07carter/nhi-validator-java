.DEFAULT_GOAL := help

include make/project.mk
include make/speckit.mk

.PHONY: help
help: ## List available targets
	@awk -F':.*## ' '/^[a-z-]+:.*## / { printf "%-24s  %s\n", $$1, $$2 }' $(MAKEFILE_LIST)
