#!/usr/bin/env bash
# ORINNCO app server: one command on a fresh Ubuntu 24.04 (or 22.04) server, Arm or Intel/AMD.
# Works the same on Oracle Cloud's free server, any paid VPS or a spare computer at home,
# so moving to another server later = run this again there and change one DNS record.
#
#   curl -fsSL https://raw.githubusercontent.com/amanshah52242/orinnco-research/main/deploy/setup.sh | sudo bash -s -- app.orinnco.com
#
# Safe to run again: it updates what is there and keeps your secrets and settings.
# Options (put before "bash"):  SERVE_SITE=1  also serve the orinnco.com website from this server
#                               WORKERS=N     number of app copies (default: one per CPU core, max 4)
set -euo pipefail

main() {
	DOMAIN=${1:-${ORINNCO_DOMAIN:-app.orinnco.com}}
	EMAIL=${ORINNCO_EMAIL:-orinnco@zohomail.in}
	REPO=${ORINNCO_REPO:-https://github.com/amanshah52242/orinnco-research.git}
	BRANCH=${ORINNCO_BRANCH:-main}
	ROOT=/opt/orinnco
	APP=$ROOT/app
	VENV=$ROOT/venv
	ETC=/etc/orinnco
	SECRETS=/home/orinnco/.streamlit/secrets.toml
	export DEBIAN_FRONTEND=noninteractive

	[ "$(id -u)" -eq 0 ] || die "run it with sudo"
	grep -qiE '^ID(_LIKE)?=.*(ubuntu|debian)' /etc/os-release || die "this script is for Ubuntu (24.04 recommended)"
	local want_site=${SERVE_SITE:-} want_workers=${WORKERS:-} cores
	# shellcheck disable=SC1091
	if [ -f "$ETC/server.env" ]; then . "$ETC/server.env"; fi   # keep earlier choices
	SERVE_SITE=${want_site:-${SERVE_SITE:-0}}
	cores=$(nproc)
	WORKERS=${want_workers:-${WORKERS:-$((cores > 4 ? 4 : cores))}}
	[ "$WORKERS" -ge 1 ] || WORKERS=1
	PORTS=""
	for ((i = 0; i < WORKERS; i++)); do PORTS="$PORTS $((8501 + i))"; done
	PORTS=${PORTS# }

	step "1/9 system packages"
	if [ "${SKIP_APT:-0}" != 1 ]; then install_packages; fi

	step "2/9 memory safety net (swap)"
	add_swap

	step "3/9 app user and code"
	id orinnco >/dev/null 2>&1 || useradd --system --create-home --home-dir /home/orinnco --shell /usr/sbin/nologin orinnco
	install -d -o orinnco -g orinnco "$ROOT"
	if [ -d "$APP/.git" ]; then
		runuser -u orinnco -- git -C "$APP" fetch --quiet origin "$BRANCH"
		runuser -u orinnco -- git -C "$APP" reset --hard --quiet "origin/$BRANCH"
	else
		runuser -u orinnco -- git clone --quiet --branch "$BRANCH" "$REPO" "$APP"
	fi
	chmod 755 "$ROOT" "$APP"

	step "4/9 python packages (takes a few minutes the first time)"
	[ -x "$VENV/bin/python" ] || runuser -u orinnco -- python3 -m venv "$VENV"
	runuser -u orinnco -- "$VENV/bin/pip" install --quiet --disable-pip-version-check --upgrade pip wheel
	runuser -u orinnco -- "$VENV/bin/pip" install --quiet --disable-pip-version-check -r "$APP/requirements.txt"

	step "5/9 settings"
	write_settings

	step "6/9 app services (auto-start, auto-update, nightly backup)"
	if [ "${SKIP_SYSTEMD:-0}" != 1 ]; then start_services; fi

	step "7/9 https (Caddy)"
	if [ "${SKIP_SYSTEMD:-0}" != 1 ]; then setup_caddy; fi

	step "8/9 firewall and security updates"
	if [ "${SKIP_FIREWALL:-0}" != 1 ]; then open_firewall; security_updates; fi

	step "9/9 checking"
	install -m 755 "$APP/deploy/orinnco-cli.sh" /usr/local/bin/orinnco
	report
}

die() { echo "ERROR: $*" >&2; exit 1; }
step() { echo; echo "==> $*"; }
apt_get() { apt-get -o Dpkg::Options::=--force-confold -y -qq "$@" </dev/null; }

install_packages() {
	apt_get update
	local pkgs=(git curl ca-certificates gnupg python3 python3-venv python3-dev build-essential fail2ban unattended-upgrades
		debian-keyring debian-archive-keyring apt-transport-https)
	# Oracle's Ubuntu images keep their firewall in iptables-persistent; ufw would remove it.
	command -v netfilter-persistent >/dev/null || pkgs+=(ufw)
	apt_get install "${pkgs[@]}"

	if ! command -v caddy >/dev/null; then  # official Caddy packages; Ubuntu's own caddy if that fails
		if curl -1sLf https://dl.cloudsmith.io/public/caddy/stable/gpg.key | gpg --dearmor --yes -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg &&
			curl -1sLf https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt >/etc/apt/sources.list.d/caddy-stable.list; then
			chmod o+r /usr/share/keyrings/caddy-stable-archive-keyring.gpg /etc/apt/sources.list.d/caddy-stable.list
			apt_get update
		fi
		apt_get install caddy
	fi

	if ! ls /usr/lib/postgresql/*/bin/pg_dump >/dev/null 2>&1; then  # for the nightly backup; not required
		(
			set -e
			install -d /usr/share/postgresql-common/pgdg
			curl -fsSL -o /usr/share/postgresql-common/pgdg/apt.postgresql.org.asc https://www.postgresql.org/media/keys/ACCC4CF8.asc
			. /etc/os-release
			echo "deb [signed-by=/usr/share/postgresql-common/pgdg/apt.postgresql.org.asc] https://apt.postgresql.org/pub/repos/apt ${VERSION_CODENAME}-pgdg main" >/etc/apt/sources.list.d/pgdg.list
			apt_get update
			apt_get install postgresql-client-17
		) || echo "   (backup tool not installed; the app still works)"
	fi
}

add_swap() {
	if [ -z "$(swapon --show --noheadings 2>/dev/null)" ] && [ ! -f /swapfile ]; then
		fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile &&
			echo '/swapfile none swap sw 0 0' >>/etc/fstab || echo "   (no swap added)"
	fi
}

write_settings() {
	install -d -m 755 "$ETC"
	cat >"$ETC/server.env" <<EOF
# Written by deploy/setup.sh. Change and run setup again.
PORTS="$PORTS"
WORKERS=$WORKERS
BRANCH=$BRANCH
SERVE_SITE=$SERVE_SITE
EOF
	cat >"$ETC/app.env" <<EOF
APP_URL=https://$DOMAIN
SITE_URL=https://orinnco.com
EOF
	local upstreams="" p
	for p in $PORTS; do upstreams="$upstreams 127.0.0.1:$p"; done
	cat >"$ETC/caddy.env" <<EOF
ORINNCO_DOMAIN=$DOMAIN
ORINNCO_UPSTREAMS="${upstreams# }"
ORINNCO_SITE_DOMAINS="orinnco.com, www.orinnco.com"
EOF
	if [ ! -f "$ETC/backup.env" ]; then
		cat >"$ETC/backup.env" <<'EOF'
# Nightly database copy. Paste the Supabase "Session pooler" connection string between the quotes
# (Supabase -> your project -> Connect -> Session pooler), then run: sudo orinnco backup
SUPABASE_DB_URL=""
EOF
	fi
	chmod 600 "$ETC/backup.env"

	install -d -o orinnco -g orinnco -m 700 /home/orinnco/.streamlit
	if [ ! -f "$SECRETS" ]; then
		cat >"$SECRETS" <<'EOF'
# Paste here everything from Streamlit Cloud -> ORINNCO app -> Settings -> Secrets.
# APP_URL is set by the server itself, so you do not need to change it.
EOF
	fi
	chown orinnco:orinnco "$SECRETS"
	chmod 600 "$SECRETS"
}

start_services() {
	install -m 644 "$APP"/deploy/systemd/* /etc/systemd/system/
	chmod 755 "$APP"/deploy/*.sh
	systemctl daemon-reload
	local unit
	for unit in $(systemctl list-units --all --plain --no-legend 'orinnco@*.service' | awk '{print $1}'); do
		case " $PORTS " in *" ${unit//[!0-9]/} "*) ;; *) systemctl disable --now "$unit" ;; esac
	done
	local p
	for p in $PORTS; do
		systemctl enable --quiet "orinnco@$p"
		systemctl restart "orinnco@$p"
	done
	systemctl enable --quiet --now orinnco-update.timer orinnco-backup.timer
}

setup_caddy() {
	{
		echo "# Written by ORINNCO deploy/setup.sh"
		echo "{"
		echo "	email $EMAIL"
		echo "}"
		echo "import $APP/deploy/Caddyfile"
		if [ "$SERVE_SITE" = 1 ]; then echo "import $APP/deploy/Caddyfile.site"; fi
	} >/etc/caddy/Caddyfile
	install -d /etc/systemd/system/caddy.service.d
	printf '[Service]\nEnvironmentFile=%s/caddy.env\n' "$ETC" >/etc/systemd/system/caddy.service.d/orinnco.conf
	(
		set -a
		# shellcheck disable=SC1091
		. "$ETC/caddy.env"
		set +a
		caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null
	) || die "Caddy settings are not valid"
	systemctl daemon-reload
	systemctl enable --quiet caddy
	systemctl restart caddy
}

open_firewall() {
	local port n
	if command -v netfilter-persistent >/dev/null && grep -q -- '-j REJECT' <<<"$(iptables -S INPUT)"; then
		for port in 80 443; do
			if ! iptables -C INPUT -p tcp -m state --state NEW --dport "$port" -j ACCEPT 2>/dev/null; then
				n=$(iptables -L INPUT --line-numbers -n | awk '$2 == "REJECT" {print $1; exit}')
				iptables -I INPUT "$n" -p tcp -m state --state NEW --dport "$port" -j ACCEPT
			fi
		done
		netfilter-persistent save >/dev/null
	elif command -v ufw >/dev/null; then
		local ssh_port
		ssh_port=$(sshd -T 2>/dev/null | awk '$1 == "port" {print $2; exit}')
		ufw allow "${ssh_port:-22}/tcp" >/dev/null
		ufw allow 80/tcp >/dev/null
		ufw allow 443/tcp >/dev/null
		ufw --force enable >/dev/null
	fi
	systemctl enable --quiet --now fail2ban 2>/dev/null || true
}

security_updates() {
	cat >/etc/apt/apt.conf.d/20auto-upgrades <<'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
EOF
	cat >/etc/apt/apt.conf.d/52orinnco-reboot <<'EOF'
// Restart for security updates at night (21:45 UTC = 03:15 India time).
Unattended-Upgrade::Automatic-Reboot "true";
Unattended-Upgrade::Automatic-Reboot-Time "21:45";
EOF
}

report() {
	local p ok=0
	if [ "${SKIP_SYSTEMD:-0}" != 1 ]; then
		for p in $PORTS; do
			for _ in $(seq 1 45); do
				if [ "$(curl -fsS --max-time 3 "http://127.0.0.1:$p/_stcore/health" 2>/dev/null || true)" = ok ]; then ok=$((ok + 1)); break; fi
				sleep 2
			done
		done
	fi
	local ip
	ip=$(curl -fsS --max-time 5 https://api.ipify.org 2>/dev/null || hostname -I | awk '{print $1}')
	echo
	echo "--------------------------------------------------------------"
	echo " ORINNCO server is set up: $ok of $WORKERS app copies running."
	echo " Server address (IP): $ip"
	echo " 1. In Hostinger DNS add:  A record  name: ${DOMAIN%%.*}  value: $ip"
	if ! grep -q SUPABASE "$SECRETS"; then
		echo " 2. Paste the app secrets:  sudo orinnco secrets"
	fi
	echo " Then open https://$DOMAIN  (the https certificate comes by itself"
	echo " a minute after the DNS record works)."
	echo " Check any time with:  sudo orinnco status"
	echo "--------------------------------------------------------------"
}

main "$@"
