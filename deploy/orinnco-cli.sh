#!/usr/bin/env bash
# "orinnco" command on the server (installed to /usr/local/bin/orinnco by setup.sh).
set -euo pipefail
ETC=/etc/orinnco
# shellcheck disable=SC1091
[ -f "$ETC/server.env" ] && . "$ETC/server.env"
PORTS=${PORTS:-8501}
read -r -a ports <<<"$PORTS"

case "${1:-status}" in
status)
	for p in "${ports[@]}"; do
		if [ "$(curl -fsS --max-time 3 "http://127.0.0.1:$p/_stcore/health" 2>/dev/null || true)" = ok ]; then
			echo "app copy on port $p: running"
		else
			echo "app copy on port $p: NOT running  (see: orinnco logs)"
		fi
	done
	systemctl is-active --quiet caddy && echo "caddy (https): running" || echo "caddy (https): NOT running"
	echo "version: $(git -C /opt/orinnco/app log -1 --format='%h %s' 2>/dev/null | cut -c1-80)"
	;;
restart)
	for p in "${ports[@]}"; do systemctl restart "orinnco@$p"; done
	echo "restarted"
	;;
update) /opt/orinnco/app/deploy/update.sh --force ;;
logs) journalctl -u 'orinnco@*' -u orinnco-update -n "${2:-80}" --no-pager ;;
secrets)
	f=/home/orinnco/.streamlit/secrets.toml
	"${EDITOR:-nano}" "$f"
	chown orinnco:orinnco "$f"
	chmod 600 "$f"
	for p in "${ports[@]}"; do systemctl restart "orinnco@$p"; done
	echo "saved and restarted"
	;;
backup)
	systemctl start orinnco-backup.service
	journalctl -u orinnco-backup -n 5 --no-pager
	ls -lh /var/backups/orinnco 2>/dev/null || true
	;;
*)
	echo "usage: orinnco [status|restart|update|logs|secrets|backup]"
	;;
esac
