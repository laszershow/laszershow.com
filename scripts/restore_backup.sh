#!/usr/bin/env bash
# Restore a PostgreSQL (.sql.gz) and optional media (.tar.gz) backup into Docker Compose.
#
# Usage:
#   bash scripts/restore_backup.sh path/to/postgres_TIMESTAMP.sql.gz [path/to/media_TIMESTAMP.tar.gz]
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: $0 <postgres_backup.sql.gz> [media_backup.tar.gz]" >&2
  exit 1
fi

DB_ARCHIVE="$1"
MEDIA_ARCHIVE="${2:-}"
APP_DIR="${APP_DIR:-$(pwd)}"

if [ ! -f "${DB_ARCHIVE}" ]; then
  echo "Error: database backup file not found: ${DB_ARCHIVE}" >&2
  exit 1
fi

cd "${APP_DIR}"

read_env_var() {
  local file="$1"
  local key="$2"
  [ -f "${file}" ] || return 0
  local line
  line="$(grep -m1 "^${key}=" "${file}" 2>/dev/null || true)"
  if [ -n "${line}" ]; then
    printf '%s' "${line#*=}"
  fi
}

load_safe_env() {
  local file="$1"
  [ -f "${file}" ] || return 0
  local val
  for key in DB_NAME DB_USER MEDIA_VOLUME; do
    val="$(read_env_var "${file}" "${key}")"
    if [ -n "${val}" ]; then
      export "${key}=${val}"
    fi
  done
}

load_safe_env ".env"
load_safe_env ".backup.env"

DB_NAME="${DB_NAME:-laszershow}"
DB_USER="${DB_USER:-laszershow}"

echo "==> Restoring PostgreSQL database '${DB_NAME}' from ${DB_ARCHIVE}..."
gunzip -c "${DB_ARCHIVE}" | docker compose exec -T db psql -U "${DB_USER}" -d "${DB_NAME}"

if [ -n "${MEDIA_ARCHIVE}" ]; then
  if [ ! -f "${MEDIA_ARCHIVE}" ]; then
    echo "Error: media backup file not found: ${MEDIA_ARCHIVE}" >&2
    exit 1
  fi
  PROJECT_NAME="$(basename "${APP_DIR}")"
  MEDIA_VOLUME="${MEDIA_VOLUME:-${PROJECT_NAME}_media_volume}"
  echo "==> Restoring media_volume '${MEDIA_VOLUME}' from ${MEDIA_ARCHIVE}..."
  docker run --rm -v "${MEDIA_VOLUME}:/data" -v "$(cd "$(dirname "${MEDIA_ARCHIVE}")" && pwd):/backup:ro" alpine:3.20 \
    tar xzf "/backup/$(basename "${MEDIA_ARCHIVE}")" -C /data
fi

echo "==> Restore complete. Run 'docker compose exec -T web python manage.py migrate --check' to verify."
