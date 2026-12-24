# Running ORINNCO on your own server (app.orinnco.com)

The app runs in two places at once, from the same GitHub code and the same Supabase database:

| Where | Address | Role |
|---|---|---|
| Own server (Oracle Cloud free, or any Ubuntu server) | https://app.orinnco.com | main |
| Streamlit Community Cloud | https://orinnco-research.streamlit.app | backup, always on |

Every orinnco.com link (`/app`, `/login`, `/signup`, `/plans`, `/college`, `/verify`) goes through
`docs/go.js`. It asks `app.orinnco.com/orinnco-health` first; if the own server does not answer "ok"
within 2.5 seconds, people are sent to the Streamlit backup. Nothing has to be changed by hand when a
server stops.

## Set up (or move to a new server)

1. Create an Ubuntu 24.04 server (Oracle: `VM.Standard.A1.Flex`, 2 OCPU, 12 GB, "Always Free-eligible").
   Open TCP ports 80 and 443 to the internet (Oracle: VCN -> Security List -> Ingress rules).
2. Log in with SSH and run:
   ```
   curl -fsSL https://raw.githubusercontent.com/amanshah52242/orinnco-research/main/deploy/setup.sh | sudo bash -s -- app.orinnco.com
   ```
3. `sudo orinnco secrets` and paste the secrets from Streamlit Cloud (Settings -> Secrets).
4. DNS (Hostinger): `A` record, name `app`, value = the server's public IP.
5. Supabase -> Authentication -> URL Configuration: Site URL `https://orinnco.com/app`, and add
   `https://orinnco.com/**` and `https://app.orinnco.com/**` to Redirect URLs (keep the Streamlit one).
   Email links then go through orinnco.com and reach whichever server is up.

Moving to another server later: do steps 1-4 there, then delete the old server. The same command works
on any Ubuntu 22.04/24.04 machine, Arm or Intel/AMD.

## What the server does by itself

- one app copy per CPU core (`orinnco@8501`, `orinnco@8502`), restarted if one crashes
- free HTTPS certificate from Let's Encrypt, renewed by Caddy
- every 10 minutes: pulls new commits from GitHub `main`, restarts one copy at a time; if the new code
  does not start, it goes back to the previous version and skips that commit
- security updates every night (restart at 03:15 India time if needed), firewall, fail2ban for SSH
- nightly database copy to `/var/backups/orinnco` (14 days) once `/etc/orinnco/backup.env` has the
  Supabase Session pooler connection string

Commands on the server: `sudo orinnco status | restart | update | logs | secrets | backup`

## Staying free (Oracle)

- Never press "Upgrade to Pay As You Go". A Free Tier account cannot be charged; only Always Free
  resources keep running after the 30-day trial.
- Keep the total of A1 servers at 2 OCPU and 12 GB or less, and only use your home region.
- Oracle stops Always Free servers it thinks are idle (low CPU, network and memory for 7 days).
  If that happens, links fall back to Streamlit by themselves and the GitHub "Uptime check" opens an
  issue; start the server again in Oracle Cloud -> Compute -> Instances.

## Other escape routes

- **Website**: if GitHub Pages ever stops, run setup with `SERVE_SITE=1` and point the `orinnco.com`
  DNS A record at the server; it serves the same `docs/` folder.
- **Database**: restore a nightly copy into a new Supabase project or any Postgres:
  `pg_restore --no-owner --dbname "NEW_CONNECTION_STRING" /var/backups/orinnco/orinnco-DATE.dump`
- **Sign-up emails**: any SMTP service can be set in Supabase -> Authentication -> SMTP Settings;
  switching takes a few minutes.
