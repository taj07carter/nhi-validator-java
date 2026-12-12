#!/usr/bin/env bash
set -euo pipefail

readonly project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_root"

echo "Resetting Spec Kit, local project state, and Docker resources..."

# Spec Kit and generated agent state
specify extension remove bdd --force 2>/dev/null || true
uv tool uninstall specify-cli 2>/dev/null || true
rm -rf .specify .claude .kiro
# Preserve unrelated agent skills, including hnz-*.
find .github/skills -mindepth 1 -maxdepth 1 \
  -type d -name 'speckit-*' -exec rm -rf {} + 2>/dev/null || true

# Build output and local configuration
./mvnw clean 2>/dev/null || true
rm -rf target .secrets
find . -maxdepth 1 -type f -name '.env*' \
  ! -name '.env.example' -delete

# Fresh Docker state
container_ids="$(docker ps -aq)"
[[ -z "$container_ids" ]] || docker rm -f $container_ids

volume_ids="$(docker volume ls -q)"
[[ -z "$volume_ids" ]] || docker volume rm -f $volume_ids

image_ids="$(
  comm -23 \
    <(docker image ls -aq | sort -u) \
    <(
      docker image ls -q \
        --filter reference=postgres \
        --filter reference=bytebase/dbhub \
        --filter 'reference=paketobuildpacks/*' |
        sort -u
    )
)"
[[ -z "$image_ids" ]] || docker image rm -f $image_ids

docker network prune -f
docker builder prune -a -f
docker buildx prune -a -f
docker system prune --volumes -f
