# Deployment to Proxmox (3 LXC containers)

> Status: LXC 3 (PostgreSQL) and LXC 1 (Nginx + web frontend) are set up. LXC 2 (backend) is still to deploy.
> **Never write real passwords or API keys in this file: the repository is public.**
> The container password comes from the teacher. It is shared privately in the team, never in Git.

| Container | Hostname | IP | Software | Listens on |
|---|---|---|---|---|
| LXC 1 | `harri-lamp-10` | `10.0.3.110` | Debian, Nginx | 80 (**HTTPS**) |
| LXC 2 | `harri-lamp-11` | `10.0.3.111` | Debian, Python 3.11+, the backend | 8000 (from LXC 1 only) |
| LXC 3 | `harri-lamp-12` | `10.0.3.112` | Debian, PostgreSQL 17 | 5432 (from LXC 2 only) |

## Access from outside (school port forwarding)

| External | → Container | Purpose |
|---|---|---|
| `vamk.net:23010` / `23011` / `23012` | LXC 1 / 2 / 3, port 22 | SSH: `ssh root@vamk.net -p 23011` |
| `vamk.net:33010` | LXC 1, port 80 | **Public URL of the app: `https://vamk.net:33010`** |
| `vamk.net:33011` / `33012` | LXC 2 / 3, port 80 | Not used. The backend and the DB are not exposed to the internet. |

Only port 80 of each container is forwarded and there is no forward for 443, so **Nginx serves HTTPS on port 80**
(`listen 80 ssl`). A plain `http://` request is redirected to `https://` (ADR-010).

## LXC 3: PostgreSQL

```bash
apt update && apt install -y postgresql
su postgres
createuser --interactive
psql
ALTER USER companybrain WITH PASSWORD '[REDACTED]';
\q
createdb companybrain -U companybrain
exit
```
- `/etc/postgresql/17/main/postgresql.conf`: `listen_addresses = '*'`
- `/etc/postgresql/17/main/pg_hba.conf`: allow only the backend container:
  ```
  host  companybrain  companybrain  10.0.3.111/32  scram-sha-256
  ```
- `systemctl restart postgresql`

## LXC 2: Backend API

```bash
apt update && apt install -y python3 python3-venv git
useradd --system --home /opt/companybrain --shell /usr/sbin/nologin companybrain
git clone https://github.com/JereLantz/cloud-computing-g4 /opt/companybrain
cd /opt/companybrain/backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

mkdir -p /etc/companybrain
cat > /etc/companybrain/backend.env <<'ENV'
DATABASE_URL=postgresql://companybrain:CHANGE-ME@10.0.3.112:5432/companybrain
APP_TIMEZONE=Europe/Helsinki
# one key per client; generate with: python3 -c "import secrets; print(secrets.token_urlsafe(32))"
API_KEYS=<android-key>,<web-key>
LOG_LEVEL=INFO
ENV
chmod 640 /etc/companybrain/backend.env && chown root:companybrain /etc/companybrain/backend.env

# first time: create the tables and import the sample data
set -a; . /etc/companybrain/backend.env; set +a
.venv/bin/python -m scripts.import_sample_data

chown -R companybrain:companybrain /opt/companybrain
cp ../deploy/systemd/companybrain-api.service /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now companybrain-api
curl http://localhost:8000/api/health        # -> {"status":"ok","database":"ok",...}
journalctl -u companybrain-api -f            # live log: one line per request + errors
```
Give the keys to the teammates privately (not in Git or the chat history of the repo).
To revoke a key: remove it from `API_KEYS` and run `systemctl restart companybrain-api`.
Unit file: [`deploy/systemd/companybrain-api.service`](../deploy/systemd/companybrain-api.service).

**Update to a new version:**
```bash
cd /opt/companybrain && sudo -u companybrain git pull
sudo -u companybrain backend/.venv/bin/pip install -r backend/requirements.txt
systemctl restart companybrain-api
```

## LXC 1: Nginx

The repository is cloned to `/application`. Nginx reads its config and the web frontend **directly from the clone**
through symlinks, so an update is just `git pull` + reload.

```bash
apt update && apt install -y nginx git
git clone https://github.com/JereLantz/cloud-computing-g4 /application
# the containers come from a LAMP template: make sure Apache does not hold port 80
systemctl disable --now apache2 2>/dev/null || true

# self-signed certificate for the course environment
openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
  -keyout /etc/ssl/private/companybrain.key -out /etc/ssl/certs/companybrain.crt \
  -subj "/CN=vamk.net"
ln -s /application/deploy/nginx/companybrain.conf /etc/nginx/sites-available/companybrain
ln -s /application/deploy/nginx/companybrain.conf /etc/nginx/sites-enabled/companybrain
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx
```
Config: [`deploy/nginx/companybrain.conf`](../deploy/nginx/companybrain.conf). Web frontend files: `/application/web`.

**Check** (from your own computer):
```bash
curl -k https://vamk.net:33010/                 # web frontend (-k: self-signed certificate)
curl -kI http://vamk.net:33010/                 # -> 301 Location: https://vamk.net:33010/
curl -k https://vamk.net:33010/api/health       # -> {"status":"ok",...} once LXC 2 runs
```

**Update** (config or web frontend changed in `main`):
```bash
cd /application && git pull && nginx -t && systemctl reload nginx
```

> **Self-signed certificate:** the browser shows a warning once ("Advanced → Proceed").
> The Android app must trust our certificate: put `companybrain.crt` in `res/raw` and reference it
> from a network security config (`res/xml/network_security_config.xml`), limited to the domain `vamk.net`.

## Firewall (Proxmox firewall or `nftables` in each container)
- LXC 1: allow 80 from anywhere (it is the public entry point)
- LXC 2: allow 8000 **only** from 10.0.3.110
- LXC 3: allow 5432 **only** from 10.0.3.111
