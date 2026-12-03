# Chapter 3 — Lab Setup from Scratch

Goal: by the end of this chapter you have **all three SIEMs running** and know what each install step does, because "How would you deploy X?" is a real interview question.

| SIEM | Lab option used here | Cost | Also good to know (production) |
|------|----------------------|------|-------------------------------|
| Splunk | Splunk Enterprise in **Docker** (or the `.tgz`/`.deb` install) | Free (60-day trial, then the Free licence) | Distributed install: UF → indexers → SH |
| Elastic | **start-local** script (Docker: Elasticsearch + Kibana) | Free (30-day trial features, then Basic) | Elastic Cloud, Fleet + Elastic Agent |
| Sentinel (KQL) | **Azure Data Explorer free cluster** for all KQL practice, plus an **Azure free account with Sentinel** for the portal features | ADX free cluster: free, no card. Azure: free credit + Sentinel trial | AMA + DCR, Content hub connectors |

### What your machine needs

* 16 GB RAM is comfortable (8 GB works if you run one SIEM at a time).
* **Docker Desktop** (Windows/macOS) or Docker Engine (Linux). On Windows use the **WSL 2** backend. Give Docker **6–8 GB of RAM** (Settings → Resources).
* ~20 GB free disk.
* Get the guide and data:

```bash
git clone https://github.com/pentoshi007/prep.git
cd prep/CYBER/SIEM
ls data/raw          # the raw log files you will load
```

---

## 3.1 Splunk Enterprise

### How Splunk is installed (theory)

* **Linux package:** `.tgz` (extract to `/opt/splunk`), `.deb` or `.rpm`. Run as a **non-root** user called `splunk`.
* **Windows:** `.msi` installer.
* First start: accept the licence, create the admin user, then `splunk enable boot-start` to start on boot (systemd).
* `$SPLUNK_HOME` = `/opt/splunk` (Linux) or `C:\Program Files\Splunk`. Configuration lives in `$SPLUNK_HOME/etc/`.

**Config file precedence (frequently asked):** Splunk merges `.conf` files from many folders. Highest priority first, in the global context:

```
1. etc/system/local          ← highest (your manual system-wide changes)
2. etc/apps/<app>/local      (apps in ASCII order: A beats B)
3. etc/apps/<app>/default
4. etc/system/default        ← lowest (never edit this)
```

Rule: **never edit `default/`. Always put changes in `local/`**. Upgrades overwrite `default/`. Use `splunk btool props list --debug` to see which file wins.

### Option A: Docker (fastest)

From `prep/CYBER/SIEM`:

```bash
docker run -d --name splunk \
  -p 8000:8000 -p 8089:8089 -p 8088:8088 -p 9997:9997 \
  -e SPLUNK_START_ARGS=--accept-license \
  -e SPLUNK_GENERAL_TERMS=--accept-sgt-current-at-splunk-com \
  -e SPLUNK_PASSWORD='Novatech@2026' \
  -v "$PWD/data/raw:/opt/novatech/raw:ro" \
  -v "$PWD/data/splunk_app/novatech_lab:/opt/splunk/etc/apps/novatech_lab" \
  splunk/splunk:latest

docker logs -f splunk        # wait for "Ansible playbook complete" (2-4 minutes)
```

| Flag | Meaning |
|------|---------|
| `-p 8000` | Splunk Web. `8089` = management/REST, `8088` = HEC, `9997` = receiving from forwarders |
| `SPLUNK_START_ARGS=--accept-license` | Accepts the licence on first start |
| `SPLUNK_GENERAL_TERMS` | Newer images also require you to accept the Splunk General Terms |
| `SPLUNK_PASSWORD` | Admin password (min. 8 characters) |
| `-v .../raw:/opt/novatech/raw:ro` | Mounts our log files (read-only) into the container |
| `-v .../novatech_lab:...apps/novatech_lab` | Mounts our lab **app** (indexes, inputs, parsing, lookups) |

Open **http://localhost:8000** and log in as `admin` / `Novatech@2026`.

> **Apple Silicon (M1–M4) note:** the official image is x86-64 only. Add `--platform linux/amd64` (slow but works), or use Option B inside an x86 Linux VM.

### Option B: plain Linux (Ubuntu) install

```bash
# 1. download the .deb from splunk.com (free account needed) then:
sudo dpkg -i splunk-*-linux-amd64.deb          # installs to /opt/splunk
sudo /opt/splunk/bin/splunk start --accept-license --run-as-root   # lab only; use a 'splunk' user in prod
# set admin user + password when prompted
sudo /opt/splunk/bin/splunk enable boot-start -systemd-managed 1
# install the lab app + data
sudo cp -r data/splunk_app/novatech_lab /opt/splunk/etc/apps/
sudo mkdir -p /opt/novatech && sudo cp -r data/raw /opt/novatech/raw
sudo /opt/splunk/bin/splunk restart
```

### What the lab app just did

`data/splunk_app/novatech_lab/` is a normal Splunk **app**. This is how real teams ship configuration (often through the Deployment Server).

```
novatech_lab/
├── default/
│   ├── app.conf          app name/version
│   ├── indexes.conf      creates indexes: windows, linux, web, network, cloud (180-day retention)
│   ├── inputs.conf       [monitor://...] stanzas → which file goes to which index/sourcetype
│   ├── props.conf        parsing rules per sourcetype (line breaking, timestamps, KV_MODE, EXTRACT ...)
│   └── transforms.conf   host override regexes + lookup definitions
├── lookups/              threat_intel.csv, assets.csv, users.csv
└── metadata/default.meta permissions (shared globally)
```

Chapter 5 explains every line. For now, verify the data arrived:

```spl
| tstats count where (index=windows OR index=linux OR index=web OR index=network OR index=cloud) by index, sourcetype
```

Expected result (all time):

| index | sourcetype | count |
|-------|-----------|------:|
| cloud | novatech:signin | 65 |
| linux | linux_secure | 525 |
| network | novatech:dns | 1175 |
| network | novatech:fw | 1847 |
| web | access_combined | 3470 |
| windows | novatech:sysmon | 288 |
| windows | novatech:winsec | 384 |

> `tstats` reads only index-time metadata, so it is the fastest way to count. You will meet it again in Chapter 15. If a count is 0, check `index=_internal source=*splunkd.log* (ERROR OR WARN) TailReader OR DateParserVerbose`.

### Production install (theory you should be able to explain)

1. Install **indexers** (or an indexer cluster plus a **Cluster Manager**) and enable receiving on **9997**: `splunk enable listen 9997`.
2. Install a **search head** and add the indexers as **search peers** (or connect the SH to the cluster manager).
3. Install a **Deployment Server** and create **server classes** (for example, "all Windows DCs").
4. Install the **Universal Forwarder** on endpoints:
   ```bash
   splunk add forward-server idx1.corp.local:9997      # → outputs.conf
   splunk set deploy-poll ds.corp.local:8089          # → deploymentclient.conf
   ```
5. Push **TAs** (Technology Add-ons such as *Splunk Add-on for Microsoft Windows*, *Unix and Linux*, *Palo Alto*) from the DS. TAs hold the inputs and parsing for each technology.
6. On the SH install **Splunk Enterprise Security** (optional premium SIEM app).

**Key forwarder files:** `inputs.conf` (what to read), `outputs.conf` (where to send), `deploymentclient.conf` (who manages me), `props.conf` (only for structured data on the UF).

---

## 3.2 Elastic Stack (Elasticsearch + Kibana)

### How Elastic is installed (theory)

* Packages: `.tar.gz`, `.deb`/`.rpm`, Docker images, Kubernetes (**ECK**, Elastic Cloud on Kubernetes), or **Elastic Cloud**.
* Since 8.0, **security is on by default**. The first start auto-generates TLS certificates and the `elastic` superuser password, and prints an **enrollment token** that Kibana uses to connect.
* Main config files: `elasticsearch.yml` (cluster.name, node.name, node.roles, network.host, discovery.seed_hosts), `jvm.options` (heap: set Xms = Xmx, ≤ 50% of RAM, ≤ ~31 GB), `kibana.yml`.
* Linux prerequisite: `vm.max_map_count=262144` (Lucene uses many memory-mapped files).

### Option A: start-local (official one-liner for a local lab)

```bash
curl -fsSL https://elastic.co/start-local | sh
```

This creates the folder `elastic-start-local/` with a Docker Compose setup:

* Elasticsearch → **http://localhost:9200**
* Kibana → **http://localhost:5601**
* User `elastic`. The password and an API key are written to `elastic-start-local/.env` (`ES_LOCAL_PASSWORD`, `ES_LOCAL_API_KEY`)
* A 30-day **trial licence** (so ML and all detection rule types work), then it falls back to Basic

```bash
cd elastic-start-local
./stop.sh    # stop
./start.sh   # start again
./uninstall.sh
```

> **Linux host?** If Elasticsearch keeps restarting, run `sudo sysctl -w vm.max_map_count=262144`.

### Option B: Elastic Cloud trial

Sign up at cloud.elastic.co (14-day trial). Create a **Security** serverless project or a hosted deployment. You get the Elasticsearch endpoint, Kibana URL and `elastic` password. Everything in this guide works there too.

### Load the NovaTech data

```bash
cd prep/CYBER/SIEM
source /path/to/elastic-start-local/.env
ES_URL=http://localhost:9200 ES_USER=elastic ES_PASS="$ES_LOCAL_PASSWORD" ./data/loaders/load_elastic.sh
```

The script runs four plain REST calls, and you should understand each one:

```bash
# 1. index template: mappings for every index named novatech-*
PUT _index_template/novatech            (body = data/elastic/index_template.json)

# 2. two "lookup mode" indices used by ES|QL LOOKUP JOIN
PUT novatech-threatintel   {"settings":{"index.mode":"lookup"}}
PUT novatech-assets        {"settings":{"index.mode":"lookup"}}

# 3. bulk-index all documents (one action line + one document line per event)
POST _bulk?refresh=true                 (body = data/elastic/novatech_bulk.ndjson)

# 4. check
GET _cat/indices/novatech-*?v&h=index,docs.count
```

Expected output of step 4:

```
index                docs.count
novatech-assets               9
novatech-dns               1175
novatech-firewall          1847
novatech-linux              525
novatech-signin              65
novatech-sysmon             288
novatech-threatintel         10
novatech-web               3470
novatech-windows            384
```

### Create data views in Kibana

**Stack Management → Data Views → Create data view**

| Name | Index pattern | Timestamp field |
|------|---------------|-----------------|
| NovaTech – all | `novatech-*` | `@timestamp` |
| NovaTech – windows | `novatech-windows` | `@timestamp` |

(Create one per index if you like. In Discover you switch data views from the top-left menu.)

Go to **Discover**, pick *NovaTech – all*, set the time range to **Mar 10, 2026 00:00 → Mar 12, 2026 00:00** (absolute). You should see 7,754 hits.

> **Elastic Security app:** open **Security → Alerts** once. Kibana creates the alert indices and asks you to install the **prebuilt detection rules** (Rules → Add Elastic rules). Do this in Chapter 13.

### Production install (theory)

1. Install 3 master-eligible nodes (often combined with data roles in small clusters), set `cluster.name`, `node.roles`, `discovery.seed_hosts`, `cluster.initial_master_nodes` (first bootstrap only).
2. Add nodes with `bin/elasticsearch-create-enrollment-token -s node`.
3. Install Kibana, enrol it with a token (`bin/elasticsearch-create-enrollment-token -s kibana`).
4. In Kibana: **Fleet → Add Fleet Server** (port 8220), then create **agent policies** (for example, "Windows endpoints" with the *Windows*, *System* and *Elastic Defend* integrations).
5. Install **Elastic Agent** on endpoints: `elastic-agent install --url=https://fleet:8220 --enrollment-token=<token>`.
6. Set ILM policies and snapshot repositories.

---

## 3.3 Microsoft Sentinel and KQL

Sentinel is SaaS, so there is nothing to install. You need an **Azure subscription**. We use two things:

1. **Azure Data Explorer (ADX) free cluster.** Free, no credit card. It runs the **same KQL engine**, so every Sentinel query in this guide runs there unchanged. This is your main KQL practice lab.
2. **Microsoft Sentinel** on an Azure free account, for the portal-only features (analytics rules, incidents, workbooks, watchlists, automation).

### Part A: KQL lab on Azure Data Explorer (do this first)

1. Open **https://dataexplorer.azure.com/freecluster** and sign in with a Microsoft account (Outlook/Hotmail or work account).
2. **Create cluster** → give a name (for example, `novatech-lab`) and a database name **`NovaTech`**.
3. Open the **Query** tab, select your database, paste the contents of `data/sentinel/adx_create_tables.kql` and run it. This creates `SecurityEvent`, `Syslog`, `CommonSecurityLog`, `DnsEvents`, `SigninLogs`, `Sysmon_CL`, `Nginx_CL`, `Event`, `ThreatIntel`, `Assets` and `Users` with the same column names and types as Sentinel.
4. For every file in `data/sentinel/*.json`: **Get data → Local file → Existing table** (choose the table with the same name) → upload → format **JSON** → **Finish**.
5. For `data/lookups/threat_intel.csv`, `assets.csv` and `users.csv`: **Get data → Local file → Existing table** `ThreatIntel` / `Assets` / `Users` → format **CSV** → tick **"Ignore the first record"** (header).
6. Check:

```kql
union withsource=TableName SecurityEvent, Syslog, CommonSecurityLog, DnsEvents, SigninLogs, Sysmon_CL, Nginx_CL, Event
| summarize Rows = count() by TableName
| order by TableName asc
```

| TableName | Rows |
|-----------|-----:|
| CommonSecurityLog | 1847 |
| DnsEvents | 1175 |
| Event | 1 |
| Nginx_CL | 3470 |
| SecurityEvent | 383 |
| SigninLogs | 65 |
| Syslog | 525 |
| Sysmon_CL | 288 |

(`SecurityEvent` has 383 rows rather than 384 because the service-install event 7045 comes from the *System* log. In Sentinel that goes to the `Event` table, so we put it there too.)

> ADX has no time picker. Our KQL queries either have no time filter or use explicit dates like `between (datetime(2026-03-11) .. datetime(2026-03-12))`. In Sentinel, also set the **Time range** box to cover March 2026, or "Set in query".

### Part B: Microsoft Sentinel (portal features)

**1. Get Azure.** Create a free account at azure.microsoft.com/free (a card is needed for identity checks; you get starter credit for 30 days). Students can use **Azure for Students** (no card).

**2. Create a Log Analytics workspace.**
Azure portal → search "Log Analytics workspaces" → **Create**:

* Resource group: `rg-soc-lab`
* Name: `law-novatech`
* Region: **Central India** (data residency, and close to you)

**3. Enable Microsoft Sentinel.**
Search "Microsoft Sentinel" → **Create** → pick `law-novatech` → **Add**. New workspaces get a **free trial** (historically 31 days, up to 10 GB/day). Check the current offer on the pricing page.

**4. Connect to the Defender portal.**
Sentinel now lives in **security.microsoft.com**. Go to **System → Settings → Microsoft Sentinel → Connect a workspace**. After that, Sentinel menus (Incidents, Hunting, Analytics, Content hub, Workbooks, Watchlists) appear in the Defender portal's left navigation.

**5. Install content from the Content hub.**
Content hub → install the solutions **"Windows Security Events"**, **"Syslog"**, **"Microsoft Entra ID"**, **"Common Event Format"**. Each one gives you a **data connector**, analytics rule templates, workbooks and hunting queries.

**6. Free data to try straight away.** Connect **Azure Activity** (free) and, if you have a Microsoft 365 developer/test tenant, **Microsoft Entra ID** sign-in logs (needs an Entra ID P1/P2 licence for sign-in logs).

**7. (Optional) Load NovaTech data into Sentinel.**
Our files are in the past, but Azure Monitor wants recent timestamps. The loader shifts all timestamps to "now" and keeps the order and gaps. Steps:

1. Create a **Data Collection Endpoint** (Monitor → Data Collection Endpoints → Create, same region).
2. Workspace → **Tables → Create → New custom log (DCR-based)** → table `SecurityEvent` (Azure adds `_CL`) → create a new DCR → upload `data/sentinel/SecurityEvent.json` as the sample → keep the transformation `source` → Create. Repeat for each file.
3. **Entra ID → App registrations → New registration** → create a client secret. On each DCR: **Access control (IAM) → Add role assignment → Monitoring Metrics Publisher** → your app.
4. Copy `data/loaders/targets.example.json` to `targets.json`, then fill in each DCR's **Immutable ID** and stream name (`Custom-SecurityEvent_CL` ...).
5. Run:

```bash
pip install azure-identity azure-monitor-ingestion
export AZURE_TENANT_ID=... AZURE_CLIENT_ID=... AZURE_CLIENT_SECRET=... DCE_ENDPOINT=https://<dce>.centralindia-1.ingest.monitor.azure.com
python3 data/loaders/load_sentinel.py data/loaders/targets.json
```

In Sentinel the tables are called `SecurityEvent_CL`, `Syslog_CL` and so on (custom tables always end in `_CL`). Add `_CL` to the table names in this guide's queries, or keep practising in ADX, where the names match exactly.

> **Cost safety:** set a **daily cap** on the workspace (Workspace → Usage and estimated costs → Daily cap), and delete the resource group when you finish (`az group delete -n rg-soc-lab`).

### Production onboarding (theory you should be able to explain)

| Data | How it reaches Sentinel | Table |
|------|------------------------|-------|
| Windows Security events | **Windows Security Events via AMA** connector → DCR chooses *All / Common / Minimal / Custom (XPath)* | `SecurityEvent` |
| Windows forwarded events (WEF) | **Windows Forwarded Events** connector | `WindowsEvent` |
| Sysmon / other Windows logs | AMA + DCR with XPath, e.g. `Microsoft-Windows-Sysmon/Operational!*` | `Event` (parse with a function/ASIM parser) |
| Linux syslog | AMA on the Linux host + **Syslog via AMA** connector (facilities + severities in the DCR) | `Syslog` |
| Firewalls (CEF) | Device → syslog → **Linux log forwarder** (rsyslog + AMA) → **CEF via AMA** | `CommonSecurityLog` |
| Entra ID | Diagnostic settings (service-to-service) | `SigninLogs`, `AuditLogs`, `AADNonInteractiveUserSignInLogs` |
| Microsoft 365 / Defender XDR | Built-in connectors | `OfficeActivity`, `Device*`, `Email*`, `SecurityAlert` |
| On-prem or other-cloud servers | **Azure Arc** first (so AMA can be installed), then AMA + DCR | |
| Custom apps / files | Logs Ingestion API, or **custom text logs via AMA** (DCR + DCE) | `*_CL` |
| SaaS APIs | **Codeless Connector Platform (CCP)** connectors (older: Azure Functions connectors) | Vendor-specific |

---

## 3.4 Lab check: one query, three SIEMs

Run the same question everywhere to prove the lab works: **"How many failed Windows logons are there?"**

**Splunk**
```spl
index=windows sourcetype=novatech:winsec EventID=4625
| stats count
```

**Elastic (Kibana KQL in Discover, data view `novatech-windows`)**
```
event.code : "4625"
```
The hit count appears above the document table.

**Elastic (ES|QL)**
```esql
FROM novatech-windows
| WHERE event.code == "4625"
| STATS count = COUNT(*)
```

**Sentinel / ADX (KQL)**
```kql
SecurityEvent
| where EventID == 4625
| count
```

**Result in all three: `64`.** If you see 64 everywhere, your lab is ready. 🎉

### Remember it

| Step | Splunk | Elastic | Sentinel |
|------|--------|---------|----------|
| Install | `.deb`/`.tgz`/Docker; accept licence; admin password | start-local / packages; security auto-configured; enrolment tokens | Nothing to install. Workspace + "Add Sentinel" |
| Agent | Universal Forwarder + `outputs.conf` | Elastic Agent enrolled in Fleet | Azure Monitor Agent + DCR (Arc for non-Azure) |
| Data destination | Index (`indexes.conf`) | Index/data stream (template) | Table (built-in or `_CL`) |
| Web UI | :8000 | :5601 | portal.azure.com / security.microsoft.com |
| Verify ingestion | `\| tstats count by index, sourcetype` | `GET _cat/indices?v` | `union * \| summarize count() by Type` |
