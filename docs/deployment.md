# Deployment to Proxmox (3 LXC containers)

> Status (2026-12-02): all three containers are set up. LXC 2 runs the backend from `main` (switched after #42 was merged).
> LXC 1 still has to `git pull` the new Nginx config (HTTPS on port 80, upstream 10.0.3.111).
> **Never write real passwords or API keys in this file: the repository is public.**
> The container password comes from the teacher. It is shared privately in the team, never in Git.

| Container | Hostname | IP | Software | Listens on |
|---|---|---|---|---|
| LXC 1 | `harri-lamp-10` | `10.0.3.110` | Debian, Nginx | 80 (**HTTPS**) |
| LXC 2 | `harri-lamp-11` | `10.0.3.111` | Debian 13, Python 3.13, the backend (systemd `companybrain-api`) | 8000 (from LXC 1 only) |
| LXC 3 | `harri-lamp-12` | `10.0.3.112` | Debian 13, PostgreSQL 17, database in **UTF-8** | 5432 (from LXC 2 only) |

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
exit
# create the database as UTF-8 (see the note below)
su - postgres -c "createdb --encoding=UTF8 --template=template0 --locale=C.UTF-8 --owner=companybrain companybrain"
```
> **Encoding:** the containers have no system locale, so PostgreSQL was initialised with `SQL_ASCII`, and a plain
> `createdb` inherits it. With `SQL_ASCII` non-ASCII text (e.g. the en dash in `08:00–16:00`) breaks the API.
> Always create the database with `--encoding=UTF8 --template=template0`. Check with
> `su - postgres -c "psql -Atc 'select pg_encoding_to_char(encoding) from pg_database where datname=\$\$companybrain\$\$'"` → `UTF8`.
> On 2026-12-01 the empty `companybrain` database was recreated this way.
- `/etc/postgresql/17/main/postgresql.conf`: `listen_addresses = '*'`
- `/etc/postgresql/17/main/pg_hba.conf`: allow only the backend container:
  ```
  host  companybrain  companybrain  10.0.3.111/32  scram-sha-256
  ```
- `systemctl restart postgresql`

## LXC 2: Backend API

```bash
apt update && apt install -y python3 python3-venv git curl
# the LAMP template also starts Apache, MariaDB and PostgreSQL here: not used by the backend, so switch them off
systemctl disable --now apache2 mariadb postgresql
useradd --system --home /opt/companybrain --shell /usr/sbin/nologin companybrain
git clone https://github.com/JereLantz/cloud-computing-g4 /opt/companybrain   # add --branch <name> to deploy a PR branch
cd /opt/companybrain/backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# secrets: asks for the DB password (hidden) and generates two API keys (Android, web)
cp /opt/companybrain/deploy/scripts/companybrain-make-env /usr/local/sbin/ && chmod 700 /usr/local/sbin/companybrain-make-env
companybrain-make-env          # run it in an interactive SSH session (ssh -t ...)

chown -R companybrain:companybrain /opt/companybrain
# first time: create the tables and import the sample data (as the service user; there is no sudo)
runuser -u companybrain -- bash -c 'set -a; . /etc/companybrain/backend.env; set +a; .venv/bin/python -m scripts.import_sample_data'

cp /opt/companybrain/deploy/systemd/companybrain-api.service /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now companybrain-api
curl http://localhost:8000/api/health        # -> {"status":"ok","database":"ok",...}
journalctl -u companybrain-api -f            # live log: one line per request + errors
```
`companybrain-make-env` prints the two keys once: give them to the teammates privately (not in Git or the chat history of the repo).
Show them again on LXC 2: `grep ^API_KEYS /etc/companybrain/backend.env`.
To revoke a key: remove it from `API_KEYS` and run `systemctl restart companybrain-api`.
Unit file: [`deploy/systemd/companybrain-api.service`](../deploy/systemd/companybrain-api.service).

**Update to a new version:**
```bash
cd /opt/companybrain && runuser -u companybrain -- git pull
runuser -u companybrain -- backend/.venv/bin/pip install -q -r backend/requirements.txt
systemctl restart companybrain-api && curl -s http://localhost:8000/api/health
```
After PR #42 is merged, switch LXC 2 from the PR branch to `main` once:
```bash
cd /opt/companybrain && runuser -u companybrain -- git switch main && runuser -u companybrain -- git pull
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

# self-signed certificate for the course environment.
# The name MUST be in subjectAltName: Android (and Chrome) ignore the CN and check only the SAN.
openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
  -keyout /etc/ssl/private/companybrain.key -out /etc/ssl/certs/companybrain.crt \
  -subj "/CN=vamk.net" -addext "subjectAltName=DNS:vamk.net,IP:10.0.3.110"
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
> The Android app must trust our certificate: see [android-client.md](android-client.md).
> The public certificate (not the key!) goes into the app as `android/app/src/main/res/raw/companybrain.crt`.
> **If the certificate is regenerated, update that file too**, or the Android app stops connecting.
>
> Check which names a certificate covers (from your own computer):
> `openssl s_client -connect vamk.net:33010 -servername vamk.net </dev/null 2>/dev/null | openssl x509 -noout -subject -ext subjectAltName`
> It must list `DNS:vamk.net`. On 2026-12-03 the live certificate had only `CN=companybrain.local` and no SAN,
> so it has to be regenerated with the command above.

## Firewall (`nftables` in each container)

| Container | Rule | Status |
|---|---|---|
| LXC 1 | port 80 open to everyone (public entry point) | default, nothing to do |
| LXC 2 | port 8000 **only** from 10.0.3.110 (Nginx) and localhost | **done 2026-12-03** |
| LXC 3 | port 5432 **only** from 10.0.3.111 | enforced by `pg_hba.conf` (other hosts cannot log in). An nftables rule like the one below would also close the port itself. |

**LXC 2:** [`deploy/nftables/companybrain-lxc2.nft`](../deploy/nftables/companybrain-lxc2.nft) creates its own table `inet companybrain`
that only looks at TCP port 8000, so SSH and outgoing connections (to the database) are not affected.
```bash
mkdir -p /etc/nftables.d
cp /opt/companybrain/deploy/nftables/companybrain-lxc2.nft /etc/nftables.d/companybrain.nft
# load everything in /etc/nftables.d at boot (once)
grep -q 'nftables.d' /etc/nftables.conf || echo 'include "/etc/nftables.d/*.nft"' >> /etc/nftables.conf
nft -c -f /etc/nftables.conf && nft -f /etc/nftables.d/companybrain.nft
nft list table inet companybrain        # the drop rule has a counter of blocked attempts
```
Check: from LXC 3, `timeout 5 bash -c "</dev/tcp/10.0.3.111/8000"` fails, while `https://vamk.net:33010/api/health` still works.
To remove it: `nft delete table inet companybrain` and delete the file.

## Database backups (LXC 2)

A daily `pg_dump` of the database on LXC 3, **stored on LXC 2**: a backup on the same container as the database
would be lost together with it. It uses the backend's own `DATABASE_URL`, so no extra password is stored.

| What | Where |
|---|---|
| Script | [`deploy/backup/companybrain-backup.sh`](../deploy/backup/companybrain-backup.sh) → `/usr/local/sbin/companybrain-backup` |
| Schedule | [`companybrain-backup.timer`](../deploy/systemd/companybrain-backup.timer): every day 01:00 UTC (03:00 Helsinki). `Persistent=true` runs a missed backup at the next boot. |
| Files | `/var/backups/companybrain/companybrain-YYYYMMDD-HHMMSSZ.dump` (custom format, ~140 KB), mode 600, the last **14 days** kept |
| Safety | The dump is written as `.partial` and renamed only after `pg_restore --list` can read it |

Install (once, on LXC 2):
```bash
install -m 755 /opt/companybrain/deploy/backup/companybrain-backup.sh /usr/local/sbin/companybrain-backup
install -m 644 /opt/companybrain/deploy/systemd/companybrain-backup.{service,timer} /etc/systemd/system/
install -d -m 700 -o companybrain -g companybrain /var/backups/companybrain
systemctl daemon-reload && systemctl enable --now companybrain-backup.timer
systemctl start companybrain-backup.service     # first backup now
```
Check:
```bash
systemctl list-timers companybrain-backup.timer          # next run
journalctl -u companybrain-backup.service -n 5           # "backup ok: ... (140K), N backups kept"
ls -l /var/backups/companybrain/
```

**Restore** (e.g. after data was deleted by mistake):
```bash
# 1. copy the dump to LXC 3, e.g. via your computer:
#    ssh -p 23011 root@vamk.net cat /var/backups/companybrain/<file>.dump | ssh -p 23012 root@vamk.net 'cat > /tmp/restore.dump'
# 2. on LXC 3: stop the API first (on LXC 2: systemctl stop companybrain-api), then
su - postgres -c "dropdb companybrain && createdb --encoding=UTF8 --template=template0 --locale=C.UTF-8 --owner=companybrain companybrain"
su - postgres -c "pg_restore --no-owner --role=companybrain --exit-on-error -d companybrain /tmp/restore.dump"
# 3. on LXC 2: systemctl start companybrain-api && curl -s http://localhost:8000/api/health
```
**Tested on 2026-12-13:** the first backup was restored into a temporary database on LXC 3. Row counts
(3 customers, 12 laptops, 9 tickets, 4 agreements, 8 guides) and an MD5 over all PDFs, guide texts and tickets were
identical to production. The temporary database was then dropped.

