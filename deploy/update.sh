#!/usr/bin/env bash
# Bring the ORINNCO server up to date with GitHub main (run every 10 minutes by orinnco-update.timer).
#   - restarts the app one copy at a time, so people on the other copy are not cut off
#   - if the new code does not start, goes back to the previous version and stops
#   update.sh           only acts when GitHub has a new commit
#   update.sh --force   restarts even when nothing changed
set -euo pipefail

APP_DIR=${APP_DIR:-/opt/orinnco/app}
VENV=${VENV:-/opt/orinnco/venv}
ETC=${ETC:-/etc/orinnco}
SYSTEMCTL=${SYSTEMCTL:-systemctl}
HEALTH_WAIT=${HEALTH_WAIT:-90}
LOCK=${LOCK:-/run/orinnco-update.lock}

# shellcheck disable=SC1091
[ -f "$ETC/server.env" ] && . "$ETC/server.env"
BRANCH=${BRANCH:-main}
PORTS=${PORTS:-8501}

log() { echo "[orinnco-update] $*"; }
as_app() { if [ "$(id -u)" -eq 0 ] && id orinnco >/dev/null 2>&1; then runuser -u orinnco -- "$@"; else "$@"; fi; }
git_app() { as_app git -C "$APP_DIR" "$@"; }

healthy() {  # healthy PORT: wait until that copy answers its health check
	local port=$1 i
	for ((i = 0; i < HEALTH_WAIT; i += 2)); do
		if [ "$(curl -fsS --max-time 3 "http://127.0.0.1:${port}/_stcore/health" 2>/dev/null || true)" = ok ]; then
			return 0
		fi
		sleep 2
	done
	return 1
}

install_requirements() {
	as_app "$VENV/bin/pip" install --quiet --disable-pip-version-check -r "$APP_DIR/requirements.txt"
}

sync_units() {  # copy changed systemd files from the repo; returns 0 if any changed
	local changed=1 f dest
	for f in "$APP_DIR"/deploy/systemd/*; do
		[ -e "$f" ] || continue
		dest="/etc/systemd/system/$(basename "$f")"
		if ! cmp -s "$f" "$dest" 2>/dev/null; then
			install -m 644 "$f" "$dest" && changed=0
		fi
	done
	return $changed
}

reload_caddy() {
	if [ -f "$ETC/caddy.env" ] && command -v caddy >/dev/null; then
		set -a
		# shellcheck disable=SC1091
		. "$ETC/caddy.env"
		set +a
		if caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null 2>&1; then
			$SYSTEMCTL reload caddy
		else
			log "new Caddyfile is not valid; keeping the running one"
		fi
	fi
}

exec 9>"$LOCK"
flock -n 9 || { log "another update is running"; exit 0; }

FORCE=0
[ "${1:-}" = "--force" ] && FORCE=1

old=$(git_app rev-parse HEAD)
git_app fetch --quiet origin "$BRANCH"
new=$(git_app rev-parse "origin/$BRANCH")
if [ "$old" = "$new" ] && [ $FORCE -eq 0 ]; then
	exit 0
fi
if [ $FORCE -eq 0 ] && [ "$(cat "$ETC/failed-commit" 2>/dev/null)" = "$new" ]; then
	exit 0  # this version already failed to start; wait for a newer commit (or run: orinnco update)
fi

log "updating ${old:0:7} -> ${new:0:7}"
git_app reset --hard --quiet "origin/$BRANCH"
if ! git_app diff --quiet "$old" "$new" -- requirements.txt; then
	log "requirements changed: installing"
	install_requirements
fi
if [ "$(id -u)" -eq 0 ] && sync_units; then
	$SYSTEMCTL daemon-reload
fi
if ! git_app diff --quiet "$old" "$new" -- deploy/Caddyfile deploy/Caddyfile.site; then
	reload_caddy
fi

read -r -a ports <<<"$PORTS"
first=${ports[0]}
$SYSTEMCTL restart "orinnco@${first}"
if ! healthy "$first"; then
	log "new version did not start on port $first: going back to ${old:0:7}"
	echo "$new" >"$ETC/failed-commit" || true
	git_app reset --hard --quiet "$old"
	if ! git_app diff --quiet "$new" "$old" -- requirements.txt; then install_requirements; fi
	$SYSTEMCTL restart "orinnco@${first}"
	healthy "$first" || log "old version did not start either; check: journalctl -u orinnco@${first}"
	exit 1
fi
for port in "${ports[@]:1}"; do
	$SYSTEMCTL restart "orinnco@${port}"
	healthy "$port" || log "port $port did not come back; check: journalctl -u orinnco@${port}"
done
rm -f "$ETC/failed-commit"
log "now on ${new:0:7}"
