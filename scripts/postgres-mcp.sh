#!/usr/bin/env bash
set -euo pipefail

# Desktop MCP clients may not inherit Docker directories from a shell profile.
if ! command -v docker >/dev/null 2>&1; then
  for docker_path in \
    /usr/local/bin/docker \
    /opt/homebrew/bin/docker \
    /Applications/Docker.app/Contents/Resources/bin/docker; do
    if [[ -x "$docker_path" ]]; then
      export PATH="$(dirname "$docker_path"):$PATH"
      break
    fi
  done
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "Docker CLI was not found. Install Docker Desktop or add docker to PATH." >&2
  exit 1
fi

if ! command -v make >/dev/null 2>&1; then
  echo "make was not found. Install the project build tools or add make to PATH." >&2
  exit 1
fi

readonly project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly mcp_service="postgres-mcp"

# Resolve the repository even when the MCP client starts this script elsewhere.
cd "$project_root"

# Keep MCP startup output on stderr; stdout is reserved for JSON-RPC messages.
make --no-print-directory local-db-setup >&2

readonly password_file=".secrets/postgres-password"
if [[ ! -s "$password_file" ]]; then
  echo "Postgres password file is missing; run make local-db-setup first." >&2
  exit 1
fi

export DB_PASSWORD
DB_PASSWORD="$(cat "$password_file")"

# Compose starts the healthy Postgres dependency before DBHub.
exec docker compose --profile db --profile mcp run --rm -T \
  --env DB_PASSWORD \
  "$mcp_service"
