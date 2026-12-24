"""Own-server setup files (deploy/) fit together."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "deploy"


def test_service_runs_the_app_entry_file():
    unit = (D / "systemd" / "orinnco@.service").read_text()
    assert "streamlit run app.py" in unit and (ROOT / "app.py").exists()
    assert "/opt/orinnco/venv/bin/streamlit" in unit and "EnvironmentFile=-/etc/orinnco/app.env" in unit


def test_caddy_answers_the_health_check_go_js_uses():
    caddy = (D / "Caddyfile").read_text()
    assert "handle /orinnco-health" in caddy and "rewrite * /_stcore/health" in caddy
    assert 'Access-Control-Allow-Origin "*"' in caddy
    assert "lb_policy cookie" in caddy   # Streamlit sessions must stay on one copy


def test_setup_installs_every_unit_and_script():
    setup = (D / "setup.sh").read_text()
    for name in ("update.sh", "backup.sh", "orinnco-cli.sh"):
        assert (D / name).exists()
    for unit in ("orinnco-update.timer", "orinnco-backup.timer", "orinnco-update.service", "orinnco-backup.service"):
        assert (D / "systemd" / unit).exists()
    assert 'main "$@"' in setup.splitlines()[-1]   # whole script is read before it runs (curl | bash)
    assert "APP_URL=https://$DOMAIN" in setup
