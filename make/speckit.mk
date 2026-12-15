SPECKIT_VERSION := 1.5.0
SPECKIT_COMMIT := 5e688358d1b016b4ea9ff0c06d463e0a526bdecf
SPECKIT_CRYPTOGRAPHY_VERSION := 48.0.1
SPECKIT_BDD_VERSION := 1.0.3
SPECKIT_BDD_COMMIT := abb9ee70bff82a20556b5aa9a6406afbac948d72
SPECKIT_SOURCE := git+https://github.com/github/spec-kit.git@$(SPECKIT_COMMIT)
SPECKIT_BDD_SOURCE := https://github.com/RSginer/spec-kit-bdd/archive/$(SPECKIT_BDD_COMMIT).zip

# Public workflows
.PHONY: speckit-install speckit-upgrade

# Internal workflow helpers
.PHONY: _speckit-validate-agent _speckit-cli-install _speckit-project-setup
.PHONY: _speckit-bdd-install _speckit-bdd-upgrade _speckit-verify

speckit-install: _speckit-validate-agent ## Install for copilot|claude|kiro-cli
	$(MAKE) --no-print-directory _speckit-cli-install
	$(MAKE) --no-print-directory _speckit-project-setup
	$(MAKE) --no-print-directory _speckit-bdd-install
	$(MAKE) --no-print-directory _speckit-verify

speckit-upgrade: _speckit-validate-agent ## Upgrade copilot|claude|kiro-cli
	@changes="$$(git status --porcelain)"; \
	if [ -n "$$changes" ]; then \
		echo "Commit or stash repository changes before upgrading Spec Kit:" >&2; \
		printf '%s\n' "$$changes" >&2; \
		exit 2; \
	fi
	$(MAKE) --no-print-directory _speckit-cli-install
	$(MAKE) --no-print-directory _speckit-project-setup
	$(MAKE) --no-print-directory _speckit-bdd-upgrade
	specify integration upgrade "$(SPECKIT_AGENT)"
	$(MAKE) --no-print-directory _speckit-verify

_speckit-validate-agent:
	@case "$(SPECKIT_AGENT)" in \
		copilot|claude|kiro-cli) ;; \
		*) \
			echo "Set SPECKIT_AGENT to copilot, claude, or kiro-cli, for example:" >&2; \
			echo "make speckit-install SPECKIT_AGENT=copilot" >&2; \
			exit 2; \
	esac

_speckit-cli-install:
	@if command -v specify >/dev/null 2>&1 && \
		[ "$$(specify --version 2>/dev/null)" = "specify $(SPECKIT_VERSION)" ]; then \
		echo "Spec Kit CLI $(SPECKIT_VERSION) is already installed"; \
	else \
		command -v uv >/dev/null 2>&1 || { \
			echo "uv is required to install Spec Kit" >&2; \
			exit 2; \
		}; \
		uv tool install specify-cli --force \
			--with "cryptography==$(SPECKIT_CRYPTOGRAPHY_VERSION)" \
			--from "$(SPECKIT_SOURCE)"; \
	fi
	@actual="$$(specify --version 2>/dev/null)"; \
	[ "$$actual" = "specify $(SPECKIT_VERSION)" ] || { \
		echo "Expected Spec Kit $(SPECKIT_VERSION), got '$$actual'" >&2; \
		exit 2; \
	}

_speckit-project-setup:
	@status="$$(specify integration status --json 2>/dev/null)"; status_rc=$$?; \
	if [ "$$status_rc" -eq 0 ] || [ -n "$$status" ]; then \
		specify integration switch "$(SPECKIT_AGENT)" --script sh; \
	else \
		specify init --here --force --non-interactive \
			--ignore-agent-tools --integration "$(SPECKIT_AGENT)" --script sh; \
	fi

_speckit-bdd-install:
	@command -v specify >/dev/null 2>&1 || { \
		echo "Run make speckit-install before installing the BDD extension" >&2; \
		exit 2; \
	}
	@if specify extension list --json 2>/dev/null | grep -Fq '"id": "bdd"'; then \
		if specify extension info bdd --json 2>/dev/null | grep -Fq '"version": "$(SPECKIT_BDD_VERSION)"'; then \
			echo "Spec Kit BDD is already installed"; \
		else \
			echo "Spec Kit BDD is installed at another version; run make speckit-upgrade" >&2; \
			exit 2; \
		fi; \
	else \
		printf '%s\n' y | specify extension add bdd \
			--from "$(SPECKIT_BDD_SOURCE)"; \
	fi
	@specify extension info bdd --json | grep -Fq '"version": "$(SPECKIT_BDD_VERSION)"' || { \
		echo "Expected Spec Kit BDD $(SPECKIT_BDD_VERSION), but version verification failed" >&2; \
		exit 2; \
	}

_speckit-bdd-upgrade:
	@if specify extension list --json 2>/dev/null | grep -Fq '"id": "bdd"'; then \
		if ! specify extension info bdd --json 2>/dev/null | \
			grep -Fq '"version": "$(SPECKIT_BDD_VERSION)"'; then \
			printf '%s\n' y | specify extension add bdd \
				--from "$(SPECKIT_BDD_SOURCE)" --force; \
		fi; \
	else \
		printf '%s\n' y | specify extension add bdd \
			--from "$(SPECKIT_BDD_SOURCE)"; \
	fi

_speckit-verify:
	@specify --version | grep -Fx "specify $(SPECKIT_VERSION)" >/dev/null
	@specify extension list --json | grep -Fq '"id": "bdd"'
	@specify extension info bdd --json | grep -Fq '"version": "$(SPECKIT_BDD_VERSION)"'
	@specify integration status
	@echo "Spec Kit $(SPECKIT_VERSION) is installed with $(SPECKIT_AGENT) and BDD $(SPECKIT_BDD_VERSION)."
