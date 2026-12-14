# Final presentation: demo script

Target: about **12–15 minutes** of demo, plus questions. Adjust the times if the slot is different.
Every step below was checked against the live system (`https://vamk.net:33010`) on 2026-12-13.

| Part | Who | Time |
|---|---|---|
| 1. The problem and the architecture | Dima | 2 min |
| 2. LT-1042 scenario in the **Android** app | Jere / Immu | 3 min |
| 3. The same data in the **web** frontend | Jere | 2 min |
| 4. API and business rules in **Swagger** (`/docs`) | Dima | 3 min |
| 5. **Ask**: answer with sources | Dima | 2 min |
| 6. How we worked: GitHub, board, CI, docs, deployment | everyone | 2 min |
| 7. Known limitations and next steps | everyone | 1 min |

Everyone must be able to explain every part. The teacher asks each of us about the whole system, so read
[architecture.md](architecture.md) and [decisions.md](decisions.md) before the presentation.

---

## Before the presentation (the day before)

- [ ] `https://vamk.net:33010/api/health` → `{"status":"ok","database":"ok","version":"0.3.0"}`
- [ ] Open `https://vamk.net:33010` once in the presentation browser and accept the certificate warning
      ("Advanced → Proceed"), so the warning does not appear during the demo.
- [ ] Web and Swagger: the **web** API key ready to paste (not on a slide, not in Git).
- [ ] Android: app installed on the phone/emulator, the **Android** API key already set in the app, internet on.
- [ ] Tabs open in order: web home page, `https://vamk.net:33010/docs`, the GitHub repo, the Projects board, the Actions tab.
- [ ] Plan B if the school network fails: screenshots of each step (take them during the rehearsal),
      and the backend running locally (`docs/development.md`).

---

## 1. The problem and the architecture (Dima, 2 min)

Say:
> Ember Island IT Services supports laptops of other companies. A support technician needs the customer, the laptop,
> the support agreement in force, earlier tickets and the right guide, all at once. The data comes as CSV, JSON, PDF
> and Markdown files. Company Brain brings it together.

Show the diagram from [architecture.md](architecture.md):
```
Android / browser ──HTTPS──▶ LXC 1 Nginx ──HTTP──▶ LXC 2 Backend API (FastAPI) ──SQL──▶ LXC 3 PostgreSQL
```
- Three Proxmox LXC containers, one layer each. Only Nginx is reachable from the internet (school port 33010).
- The backend applies the business rules. The clients only display the data.

## 2. LT-1042 scenario in the Android app (3 min)

The story from the assignment: *Friday evening, laptop LT-1042 will not start.*

1. **Laptop search** → `LT-1042` → it is a Dell Latitude 5450, **status in_repair**, owned by **West Quay Accounting (CUST-002)**.
2. Its tickets: **HD-230** (open, today's call) and **HD-218** (resolved a week earlier: a dock cable).
3. Open the customer **West Quay Accounting** → agreements: **Premium IT support AGR-002-2026B = current**,
   **Business IT support AGR-002-2026A = expired** → **View PDF Agreement** (the real PDF from the database).
4. **Guide search** `loan` → *Loan device policy v2.0* (pickup at **Office B**). The draft v3.0 (Office C) is **not** shown.

Say: *"The app only shows data. Which agreement is current and which guide version is valid is decided by the backend."*

## 3. The same data in the web frontend (Jere, 2–3 min)

- **Front page:** paste the web API key → **Save key**. The key is checked against the API first: "API key saved ✓", or "This API key is not valid". The sidebar shows "API key set ✓".
- **Laptop LT-1042** (link on the front page): owner West Quay → **Agreement in force** Premium (green *current*) → **Open PDF** → tickets HD-230 and HD-218.
- **Customers → West Quay Accounting:** Premium *current*, Business *expired*, 4 laptops, 3 tickets. Click a laptop to open it.
- **Support guides:** search `loan` → *Loan device policy v2.0* (Office B) → click the *after-hours procedure* link → it opens GUIDE-103 on the same page. This is the guide view from the UI mockup.
- **Ask:** click the example **LT-1042 on Friday evening** → the answer with `[1]…[n]` and the sources list (Open PDF / Open).
- Point out: it is the **same API and the same data** as the Android app, served by the same Nginx.

## 4. API and business rules in Swagger (Dima, 3 min)

Open `https://vamk.net:33010/docs` → **Authorize** → paste the key.

| Request | What to point out |
|---|---|
| `GET /api/customers` **without** a key (before Authorize, or `curl`) | `401 Missing or invalid API key`. The API is protected. |
| `GET /api/devices/LT-1042` | One request returns the owner, the agreement **in force today** and the tickets. The backend joins the tables. |
| `GET /api/customers/CUST-002` | `AGR-002-2026B: current`, `AGR-002-2026A: expired`. The state is calculated from the dates (Helsinki time, end date inclusive). |
| `GET /api/guides/GUIDE-101/versions` | 3.0 draft, 2.0 published, 1.0 archived: versioned guides in the database. |
| `GET /api/guides/GUIDE-101` | v2.0: pickup at **Office B** |
| `GET /api/guides/GUIDE-101?on=2026-11-12` | v1.0: pickup at **Office A**. History: *what applied on that date?* (demo scenario 3) |
| `GET /api/tickets/HD-210` | `"device": null`: a ticket without a laptop (a sign-in problem) |
| `GET /api/agreements/AGR-002-2026B/pdf` | the PDF itself (`application/pdf`) |

## 5. Ask: answer with sources (Dima, 2 min)

`POST /api/ask`:
```json
{"question": "Laptop LT-1042 will not start. Does the customer's agreement include a loan laptop, and who handles the request on Friday evening?", "on": "2026-11-20"}
```
Expected answer (shortened):
> LT-1042 … belongs to West Quay Accounting (CUST-002). Agreement in force on 2026-11-20: Premium IT support (AGR-002-2026B …). [1][2][3]
> One loan laptop is included for an eligible failed company laptop. [6]
> The duty technician handles urgent laptop failures reported outside staffed hours. [7]

Then `{"question": "Can CUST-001 get a loan laptop?"}` → *Standard support includes no loan entitlement.* [3]
Then `{"question": "What is the weather like?"}` → *The available data does not answer this question.*

Say:
> Our containers have 512 MB RAM and one CPU, which is too little for a language model. So we built the retrieval part
> of RAG and an **extractive** answer: database facts plus sentences quoted word for word, with sources. It never invents
> anything, and a test checks that every quote is in its source. A model could be added on top of the same retrieval (ADR-012).

## 6. How we worked (2 min)

- **GitHub**: feature branches and pull requests (`main` only through PRs).
- **GitHub Projects board**: backlog and status of every task. Show the board.
- **CI**: GitHub Actions runs 65 backend tests against PostgreSQL on every PR. Show a green run.
- **Docs**: `docs/` with architecture, API, deployment, the decision log (ADR-001…012) and a work log.
- **Deployment**: the backend runs as a systemd service on LXC 2 (update = `git pull` + restart). Nginx config and
  web files are symlinked from the Git clone on LXC 1. Secrets exist only on the servers, never in Git.
- **Security**: HTTPS, an API key per client, a firewall (port 8000 only from Nginx), the DB only from LXC 2,
  parameterised SQL, escaped guide HTML.

## 7. Known limitations: say them before the teacher finds them

| Limitation | Why / what we would do next |
|---|---|
| Self-signed certificate, issued for `companybrain.local` without the `vamk.net` name | Course environment. Next: a certificate with `subjectAltName=DNS:vamk.net` (command in deployment.md), or a real CA certificate. |
| The Android app accepts **any** certificate (`trustAllCertificates`) | A workaround for the certificate above. Next: trust only our certificate with a network security config (steps in docs/android-client.md). |
| API keys identify the app, not the person; the web key is visible in the browser | Enough for an internal course project. Next: user login (e.g. tokens per technician). |
| Ask has no language model | Hardware limit (ADR-012). Extractive answers instead. |
| Not done: Markdown wiki editor UI, Ask screen in the Android app | The API exists (guide editing endpoints, `/api/ask`). Open issues on the board. |

---

## Likely questions (short answers)

- **Why FastAPI?** The OpenAPI docs (`/docs`) are generated from the code, so they always match the API. The code is small and readable, and Python suits the RAG part.
- **What happens if the database goes down?** The API answers `503 Database unavailable`, and recovers by itself when the DB is back (tested).
- **How does the backend know which agreement applies?** It compares `valid_from`/`valid_until` with today's date in Europe/Helsinki. The end date is inclusive.
- **How do you make sure a draft guide is not used?** Only versions with status published/archived whose effective period covers the date are "in force". Drafts never are, in the search, in the guide view or in Ask.
- **Where are the PDFs?** In PostgreSQL (`bytea`), so one `pg_dump` backs up everything (ADR-004).
- **How do you deploy a new backend version?** Merge the PR (CI green) → on LXC 2 `git pull`, `pip install -r requirements.txt`, `systemctl restart companybrain-api` → check `/api/health`.
- **How are the containers protected from each other?** nftables on LXC 2 (8000 only from 10.0.3.110), `pg_hba.conf` on LXC 3 (DB user only from 10.0.3.111), and only Nginx is exposed.
