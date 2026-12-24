#!/usr/bin/env bash
# Nightly copy of ORINNCO's Supabase database onto this server (run by orinnco-backup.timer).
# Turn it on by putting the Supabase "Session pooler" connection string in /etc/orinnco/backup.env:
#   SUPABASE_DB_URL="postgresql://postgres.xxxx:PASSWORD@aws-0-xx.pooler.supabase.com:5432/postgres"
# With these files the data can be restored into a new Supabase project (or self-hosted Postgres)
# if Supabase ever stops being free:  pg_restore --no-owner --dbname "NEW_URL" FILE.dump
set -euo pipefail

ETC=${ETC:-/etc/orinnco}
DIR=${BACKUP_DIR:-/var/backups/orinnco}
KEEP_DAYS=14
SUPABASE_DB_URL=""
# shellcheck disable=SC1091
[ -f "$ETC/backup.env" ] && . "$ETC/backup.env"

if [ -z "$SUPABASE_DB_URL" ]; then
	echo "[orinnco-backup] off (no SUPABASE_DB_URL in $ETC/backup.env)"
	exit 0
fi
PG_DUMP=$(find /usr/lib/postgresql -path '*/bin/pg_dump' 2>/dev/null | sort -V | tail -1 || true)
PG_DUMP=${PG_DUMP:-pg_dump}

mkdir -p "$DIR"
chmod 700 "$DIR"
out="$DIR/orinnco-$(date -u +%F).dump"
"$PG_DUMP" --dbname "$SUPABASE_DB_URL" --format custom --no-owner --no-privileges \
	--schema public --schema auth --file "$out.part"
if [ ! -s "$out.part" ]; then
	echo "[orinnco-backup] dump is empty" >&2
	rm -f "$out.part"
	exit 1
fi
mv "$out.part" "$out"
chmod 600 "$out"
find "$DIR" -name 'orinnco-*.dump' -mtime +"$KEEP_DAYS" -delete
echo "[orinnco-backup] saved $out ($(du -h "$out" | cut -f1))"
