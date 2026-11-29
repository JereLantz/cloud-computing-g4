# Deployment to Proxmox (3 LXC containers)

> Status: LXC 3 (PostgreSQL) is set up. LXC 2 and LXC 1 still to deploy. The IPs below are the real container addresses.
> Never write real passwords or API keys in this file: the repository is public.

| Container | Hostname | IP | Software | Open ports |
|---|---|---|---|---|
| LXC 1 | `harri-lamp-10` | `10.0.3.110` | Debian, Nginx | 80, 443 (from clients) |
| LXC 2 | `harri-lamp-11` | `10.0.3.111` | Debian, Python 3.11+, the backend | 8000 (from LXC 1 only) |
| LXC 3 | `harri-lamp-12` | `10.0.3.112` | Debian, PostgreSQL | 5432 (from LXC 2 only) |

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

```bash
apt update && apt install -y nginx
# self-signed certificate for the course environment
openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
  -keyout /etc/ssl/private/companybrain.key -out /etc/ssl/certs/companybrain.crt \
  -subj "/CN=companybrain.local"
cp deploy/nginx/companybrain.conf /etc/nginx/sites-available/companybrain
ln -s /etc/nginx/sites-available/companybrain /etc/nginx/sites-enabled/
rm /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx
curl -k https://10.0.3.110/api/health
```
Config: [`deploy/nginx/companybrain.conf`](../deploy/nginx/companybrain.conf). The web frontend build goes to `/var/www/companybrain`.

> Android and self-signed certificates: for the demo, the Android app must trust our certificate
> (network security config with the certificate in `res/raw`). Plain HTTP for testing on the LAN is also an option, but then it must be allowed with `usesCleartextTraffic`.

## Firewall (Proxmox firewall or `nftables` in each container)
- LXC 1: allow 80/443 from the client network
- LXC 2: allow 8000 **only** from 10.0.3.110
- LXC 3: allow 5432 **only** from 10.0.3.111
