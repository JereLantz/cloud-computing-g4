#!/bin/bash
# Daily backup of the Company Brain database (runs on LXC 2, the database is on LXC 3).
#
# - Uses the backend's own connection settings (DATABASE_URL in /etc/companybrain/backend.env),
#   so no extra password is stored anywhere.
# - Custom format (-Fc): compressed, and pg_restore can restore all of it or single tables.
# - The file is written under a temporary name and renamed only after `pg_restore --list`
#   could read it, so a broken or half-written dump never looks like a valid backup.
# - Keeps the last KEEP_DAYS days.
#
# Installed as /usr/local/sbin/companybrain-backup, started by companybrain-backup.timer.
# Restore: see docs/deployment.md, "Database backups".
set -euo pipefail
umask 077   # backups contain all company data: readable only by the companybrain user

ENV_FILE=/etc/companybrain/backend.env
BACKUP_DIR=/var/backups/companybrain
KEEP_DAYS=14

DATABASE_URL=$(grep -E '^DATABASE_URL=' "$ENV_FILE" | cut -d= -f2-)
[ -n "$DATABASE_URL" ] || { echo "DATABASE_URL missing in $ENV_FILE" >&2; exit 1; }

mkdir -p "$BACKUP_DIR"
stamp=$(date -u +%Y%m%d-%H%M%SZ)
final="$BACKUP_DIR/companybrain-$stamp.dump"
tmp="$final.partial"
trap 'rm -f "$tmp"' EXIT

pg_dump --format=custom --no-owner --no-privileges --dbname="$DATABASE_URL" --file="$tmp"
pg_restore --list "$tmp" > /dev/null          # the archive must be readable
mv "$tmp" "$final"

find "$BACKUP_DIR" -name 'companybrain-*.dump' -mtime +"$KEEP_DAYS" -delete

echo "backup ok: $final ($(du -h "$final" | cut -f1)), $(ls "$BACKUP_DIR"/companybrain-*.dump | wc -l) backups kept"
