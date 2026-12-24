#!/usr/bin/env bash
# Nightly PostgreSQL + media_volume backup to a private AWS S3 bucket.
# Intended to run on the AWS Lightsail host via cron/systemd timer.
#
# Required env vars (in /opt/laszershow/.env or environment):
#   BACKUP_S3_BUCKET  Private S3 bucket name (do NOT use the public CDN bucket prefix)
#
# Optional env vars:
#   APP_DIR           Compose directory (default: /opt/laszershow)
#   BACKUP_S3_PREFIX  S3 key prefix (default: backups)
#   DB_NAME           Postgres DB name (default: laszershow)
#   DB_USER           Postgres DB user (default: laszershow)
#   AWS_REGION        AWS region (default: us-west-2)
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/laszershow}"
BACKUP_S3_PREFIX="${BACKUP_S3_PREFIX:-backups}"
AWS_REGION="${AWS_REGION:-us-west-2}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TMP_DIR="$(mktemp -d)"

cleanup() {
  rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

cd "${APP_DIR}"

# Safely read a single KEY=VALUE entry from an env file without executing shell syntax.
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
  for key in BACKUP_S3_BUCKET BACKUP_S3_PREFIX DB_NAME DB_USER AWS_REGION MEDIA_VOLUME; do
    val="$(read_env_var "${file}" "${key}")"
    if [ -n "${val}" ]; then
      export "${key}=${val}"
    fi
  done
}

load_safe_env ".env"
# Optional host-local override that survives CI deploys overwriting .env
load_safe_env ".backup.env"

: "${BACKUP_S3_BUCKET:?BACKUP_S3_BUCKET is required}"
DB_NAME="${DB_NAME:-laszershow}"
DB_USER="${DB_USER:-laszershow}"

DB_ARCHIVE="${TMP_DIR}/postgres_${TIMESTAMP}.sql.gz"
MEDIA_ARCHIVE="${TMP_DIR}/media_${TIMESTAMP}.tar.gz"

echo "[$(date -u +%FT%TZ)] Dumping PostgreSQL database '${DB_NAME}'..."
docker compose exec -T db pg_dump -U "${DB_USER}" -d "${DB_NAME}" --clean --if-exists | gzip -9 > "${DB_ARCHIVE}"

echo "[$(date -u +%FT%TZ)] Archiving media_volume..."
PROJECT_NAME="$(basename "${APP_DIR}")"
MEDIA_VOLUME="${MEDIA_VOLUME:-${PROJECT_NAME}_media_volume}"
if docker volume inspect "${MEDIA_VOLUME}" >/dev/null 2>&1; then
  docker run --rm -v "${MEDIA_VOLUME}:/data:ro" -v "${TMP_DIR}:/backup" alpine:3.20 \
    tar czf "/backup/media_${TIMESTAMP}.tar.gz" -C /data .
fi

echo "[$(date -u +%FT%TZ)] Uploading backups to s3://${BACKUP_S3_BUCKET}/${BACKUP_S3_PREFIX}/..."
aws s3 cp "${DB_ARCHIVE}" "s3://${BACKUP_S3_BUCKET}/${BACKUP_S3_PREFIX}/db/postgres_${TIMESTAMP}.sql.gz" \
  --region "${AWS_REGION}" --sse AES256

if [ -f "${MEDIA_ARCHIVE}" ]; then
  aws s3 cp "${MEDIA_ARCHIVE}" "s3://${BACKUP_S3_BUCKET}/${BACKUP_S3_PREFIX}/media/media_${TIMESTAMP}.tar.gz" \
    --region "${AWS_REGION}" --sse AES256
fi

echo "[$(date -u +%FT%TZ)] Backup complete: ${TIMESTAMP}"
