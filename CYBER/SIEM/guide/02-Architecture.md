# Chapter 2 — Architecture: How Each SIEM Works Inside

Interviewers love "draw the architecture" and "what happens to a log from source to search". This chapter covers each SIEM in the same order:

1. Big picture
2. Components
3. Data path (how one event flows)
4. Storage and retention
5. Scaling and high availability
6. Ports, licensing and versions

The chapter ends with a **concept-mapping table** that links the three, so each one helps you remember the others.

---

## 2.1 Splunk

### Big picture

```
 DATA SOURCES                COLLECTION              INDEXING TIER            SEARCH TIER
 ─────────────               ──────────              ─────────────            ───────────
 Windows / Linux  ──►  Universal Forwarder ─┐
 Network devices  ──►  Syslog server + UF  ─┼──9997──► Indexer 1 ◄──┐       Search Head(s)
 Cloud APIs       ──►  Heavy Forwarder     ─┤         Indexer 2     ├─────►  (Splunk Web :8000)
 Apps (HTTP)      ──►  HEC :8088 ──────────┘         Indexer 3 ◄──┘        users run SPL here
                                                         ▲
             Deployment Server (manages forwarder configs)  Cluster Manager (manages indexer cluster)
             License Manager            Monitoring Console          Deployer (manages SH cluster)
```

### Components

| Component | What it does | Key points |
|-----------|-------------|-----------|
| **Universal Forwarder (UF)** | Light agent that **collects and sends** data | Does not parse (except structured data with `INDEXED_EXTRACTIONS`). Small footprint. No web UI. The most common component |
| **Heavy Forwarder (HF)** | Full Splunk instance that **parses, filters, routes and masks** data before sending | Used for API add-ons (for example, pulling cloud logs), dropping noisy events, routing to different indexers |
| **Indexer** | **Parses** and **stores** data in indexes, and **searches** its own data | Does the heavy lifting. Holds buckets |
| **Search Head (SH)** | UI and search coordinator | Sends the search to indexers, merges results (map-reduce), stores knowledge objects (saved searches, dashboards, lookups) |
| **Deployment Server (DS)** | Pushes apps/configs to forwarders | Forwarders "phone home". Groups are called **server classes** |
| **Cluster Manager** (formerly Cluster Master) | Manages an **indexer cluster** | Enforces replication/search factor, pushes indexer configs (configuration bundle) |
| **Deployer** | Pushes apps to a **search head cluster** | Separate from the deployment server |
| **License Manager** (formerly License Master) | Tracks daily ingest against the licence | |
| **Monitoring Console** | Health dashboards for the deployment | |
| **HTTP Event Collector (HEC)** | Token-based HTTP/JSON input on port 8088 | Used by apps, containers and cloud functions |

> **Interview trap:** "Does the Universal Forwarder parse data?" Answer: **No.** The UF only does **input** (it breaks data into 64 KB blocks and adds metadata such as host, source, sourcetype and index). Parsing happens on the **indexer or heavy forwarder**. The exception is structured data (`INDEXED_EXTRACTIONS` for CSV/JSON/W3C), which the UF *does* parse.

### Data path: the Splunk data pipeline

```
INPUT  ──►  PARSING  ──►  INDEXING  ──►  SEARCH
(UF/HF)     (HF or Indexer)  (Indexer)    (SH + indexers)

INPUT     : read file / port / script / HEC; tag host, source, sourcetype, index
PARSING   : 1) line breaking  (LINE_BREAKER, SHOULD_LINEMERGE)
            2) timestamp      (TIME_PREFIX, TIME_FORMAT, TZ, MAX_TIMESTAMP_LOOKAHEAD)
            3) annotate & transform: index-time field extraction, host/sourcetype override,
               masking with SEDCMD, routing/filtering to nullQueue (TRANSFORMS-)
INDEXING  : write compressed raw data + build tsidx (time-series index); licence is counted here
SEARCH    : search-time field extraction (EXTRACT/REPORT/KV_MODE), aliases, calculated fields,
            lookups, event types, tags → then your SPL commands
```

Internally the pipeline uses **queues**: parsing queue → aggregation queue (line merging, timestamps) → typing queue (regex replacement, annotation) → index queue. "Blocked queues" in `splunkd.log` are a classic performance problem.

The two files that control parsing:

* **`props.conf`**: settings per sourcetype, source or host (line breaking, timestamps, `KV_MODE`, `EXTRACT-`, `TRANSFORMS-`, `REPORT-`, `SEDCMD-`).
* **`transforms.conf`**: the regex rules that `props.conf` points to (field extraction, routing, host override, lookups).

You will write both in Chapter 5.

### Default fields on every event

| Field | Meaning |
|-------|---------|
| `_time` | Event timestamp (epoch) |
| `_raw` | The original event text |
| `host` | Where the event came from |
| `source` | File path / port / input (for example, `/var/log/auth.log`) |
| `sourcetype` | Format of the data (for example, `linux_secure`), **controls how it is parsed** |
| `index` | Where it is stored |
| `splunk_server` | Which indexer returned it |
| `linecount`, `punct`, `date_hour`, `date_wday` ... | Extra default fields |

### Storage: indexes and buckets

An **index** is a directory of **buckets**. Each bucket holds events for a time range.

| Bucket state | Writable? | Searchable? | Where | Notes |
|-------------|-----------|-------------|-------|-------|
| **Hot** | Yes | Yes | `homePath` (fast disk) | Newest data, currently being written |
| **Warm** | No | Yes | `homePath` | Rolled from hot (size/time/restart) |
| **Cold** | No | Yes | `coldPath` (cheaper disk) | Older data |
| **Frozen** | — | **No** | Deleted by default, or archived to `coldToFrozenDir` | Reached the retention limit |
| **Thawed** | No | Yes | `thawedPath` | Frozen data restored manually |

Inside a bucket:

* `rawdata/journal.zst` (or `.gz`): compressed raw events (typically about 15% of the original size)
* `*.tsidx`: **time-series index files**, an inverted index of terms → event locations (about 35% of the original)
* Bloom filters, plus `.data` metadata files (hosts/sources/sourcetypes)

Rule of thumb: **disk ≈ 50% of raw ingest** (15% raw + 35% index) per copy.

Key `indexes.conf` settings: `homePath`, `coldPath`, `thawedPath`, `maxTotalDataSizeMB`, `frozenTimePeriodInSecs` (retention, default about 6 years), `maxHotBuckets`, `maxDataSize`, `coldToFrozenDir`.

Built-in indexes: `main` (default), `_internal` (Splunk's own logs), `_audit` (user and search activity), `_introspection` (performance), `summary` (summary indexing).

### How a search runs (map-reduce)

1. You run SPL on the **search head**.
2. The SH splits the search. **Streaming** commands (`search`, `where`, `eval`, `rex`, `fields`) run **on the indexers in parallel** (the map phase).
3. Indexers use **tsidx + bloom filters + time range** to open only the buckets that matter.
4. **Transforming** commands (`stats`, `chart`, `timechart`, `top`) do a pre-aggregation on the indexers, then a final merge on the SH (the reduce phase).

| Command type | Examples | Runs on |
|-------------|----------|---------|
| Generating | `search` (implicit), `tstats`, `inputlookup`, `makeresults`, `rest` | Start of a search |
| Distributable streaming | `eval`, `where`, `rex`, `fields`, `rename`, `lookup` (non-local) | Indexers |
| Centralized streaming | `head`, `streamstats`, `transaction` (mostly), `dedup` (partly) | Search head |
| Transforming | `stats`, `chart`, `timechart`, `top`, `rare` | Indexers (partial) + SH (final) |
| Dataset processing | `sort`, `eventstats`, `join` | Search head |

**Search modes:** **Fast** (no field discovery), **Smart** (default; field discovery only for non-transforming searches), **Verbose** (everything; slowest).

### Scaling and high availability

**Indexer clustering:**

* **Replication Factor (RF):** how many **copies of the raw data** exist across peers (default 3). The cluster survives RF − 1 peer failures.
* **Search Factor (SF):** how many of those copies are **searchable** (have tsidx files) (default 2). SF ≤ RF.
* The **Cluster Manager** keeps the cluster complete. **Peers** replicate buckets to each other. A **multisite** cluster spreads copies across data centres (`site_replication_factor`).
* **Forwarder load balancing:** UFs rotate between indexers (`autoLBFrequency`). **Indexer acknowledgement** (`useACK=true`) guarantees delivery.

**Search head clustering (SHC):**

* At least 3 members. A **captain** is elected (RAFT consensus) and schedules searches and replicates knowledge objects.
* Apps are pushed by the **Deployer**. The KV store is replicated.

### Ports

| Port | Use |
|------|-----|
| 8000 | Splunk Web |
| 8089 | splunkd management/REST API (also DS, CM, license traffic) |
| 9997 | Forwarder → indexer data (convention) |
| 8088 | HTTP Event Collector |
| 514 | Syslog (if Splunk listens directly; not recommended in production) |
| 8191 | KV store |
| 9887 | Indexer cluster replication (convention) |
| 8065 | App server (internal Python) |

### Licensing and editions

* **Splunk Enterprise:** licensed by **daily ingest volume (GB/day)** or by **workload/compute (SVC)**. Exceeding the licence produces a warning. Repeated violations used to block search; current versions do not block search for most licence types.
* **Trial:** 60 days of Enterprise, up to 500 MB/day. After that, the **Free** licence: 500 MB/day, no users/authentication, no alerting, no distributed search.
* **Splunk Cloud Platform:** the SaaS version (Victoria / Classic experience).
* **Premium apps:** **Splunk Enterprise Security (ES)** is the SIEM app (notables/findings, correlation searches, risk-based alerting, incident review, asset and identity framework). **Splunk SOAR** handles automation. **UBA** handles behaviour analytics.
* Splunk has been part of **Cisco** since 2024. Splunk 10.x is the current major release line. The SPL in this guide works on 9.x and 10.x.

### Knowledge objects (often asked)

Field extractions, **field aliases**, **calculated fields** (`EVAL-` in props), **lookups**, **event types** (saved search filters), **tags**, **macros**, **saved searches/reports/alerts**, **data models**, **workflow actions**, dashboards. Each has a **permission scope**: private, app, or global (system).

---

## 2.2 Elastic Stack (ELK) and Elastic Security

### Big picture

```
 DATA SOURCES              COLLECTION / PROCESSING                STORAGE + SEARCH         UI
 ───────────               ──────────────────────                ────────────────         ──
 Hosts      ──► Elastic Agent (managed by Fleet Server :8220) ─┐
 Hosts      ──► Beats (Filebeat, Winlogbeat, Packetbeat) ──────┼──► Ingest pipelines ──► Elasticsearch ◄──► Kibana :5601
 Syslog/API ──► Logstash (input → filter → output) ────────────┘    (on ingest nodes)     cluster :9200     (Discover, Dashboards,
                                                                                            (Lucene)         Security app)
```

"ELK" = **E**lasticsearch + **L**ogstash + **K**ibana. Add Beats and you get the "Elastic Stack". **Elastic Security** = the SIEM and endpoint (Elastic Defend) features inside Kibana.

### Components

| Component | What it does |
|-----------|-------------|
| **Elasticsearch** | Distributed search and analytics engine built on **Apache Lucene**. Stores JSON **documents** in **indices**. REST API on 9200 |
| **Kibana** | Web UI: Discover, Dashboards, Lens, Maps, Dev Tools, Stack Management, **Security app** (alerts, rules, timelines, cases) |
| **Elastic Agent** | One unified agent. Uses **integrations** (System, Windows, Nginx, AWS ...) that come with ready-made parsing pipelines, dashboards and mappings. Can also run **Elastic Defend** (EDR) |
| **Fleet / Fleet Server** | Central management of Elastic Agents (agent policies) from Kibana, similar to the Splunk Deployment Server |
| **Beats** | Older single-purpose shippers: **Filebeat** (files), **Winlogbeat** (Windows event logs), **Packetbeat** (network), **Auditbeat** (auditd/FIM), **Metricbeat** (metrics), **Heartbeat** (uptime) |
| **Logstash** | Heavy ETL pipeline: `input {}` → `filter {}` (grok, mutate, date, geoip, kv) → `output {}`. Has a persistent queue. Similar to a Splunk Heavy Forwarder |
| **Ingest pipelines** | Lightweight processing **inside Elasticsearch** (ingest nodes) using processors such as `grok`, `dissect`, `kv`, `csv`, `date`, `rename`, `set`, `geoip`, `user_agent`, `script` |

### Core data concepts (learn these words)

| Elastic term | Rough database / Splunk analogy | Explanation |
|--------------|---------------------------------|-------------|
| **Document** | Row / event | One JSON object |
| **Field** | Column / field | Key in the JSON |
| **Index** | Table / Splunk index | Collection of documents with a **mapping** |
| **Mapping** | Schema | Field data types: `keyword`, `text`, `ip`, `date`, `long`, `geo_point`, `wildcard` ... |
| **Shard** | Partition | An index is split into **primary shards**. Each shard is a Lucene index |
| **Replica** | Copy | A copy of a primary shard on another node (HA + more search capacity) |
| **Segment** | — | Immutable piece of a shard. Many small segments are merged over time |
| **Data stream** | Splunk index with automatic rollover | Append-only time-series abstraction over hidden **backing indices** (`.ds-logs-nginx.access-default-2026.03.11-000001`) |
| **Index template** | Splunk `indexes.conf` + `props` | Mappings and settings applied to new indices matching a pattern |
| **Data view** (formerly index pattern) | — | Kibana's pointer to one or more indices (`novatech-*`) plus the time field |

### `text` vs `keyword` (asked very often)

| | `text` | `keyword` |
|-|--------|-----------|
| Stored as | **Analysed**: split into lowercase tokens (`"Failed password for root"` → `failed`, `password`, `for`, `root`) | Exact whole value (`"Failed password for root"`) |
| Good for | Full-text search (`message: password`) | Exact match, aggregations, sorting, terms |
| Case-sensitive? | No (after analysis) | **Yes** |
| Aggregations? | No (unless fielddata is enabled; don't do it) | Yes (uses **doc values**, a columnar store) |

Dynamic mapping turns a new string into **`text` with a `.keyword` sub-field**. That is why you often see `user.name.keyword` in Kibana.

**Inverted index:** a map of term → list of documents containing it. This is why searching for a word across billions of documents is fast. **Doc values** are a column-oriented structure used for sorting and aggregations.

### Data path: how a document becomes searchable

```
Agent/Beat/Logstash ──HTTP bulk──► coordinating node ──► ingest pipeline (parse, enrich)
   ──► routed to primary shard (hash of _id % number_of_primary_shards)
   ──► written to in-memory buffer + TRANSLOG (durability)
   ──► REFRESH (default every 1s) creates a new segment → document is now SEARCHABLE  ("near real-time")
   ──► replicated to replica shards
   ──► FLUSH: Lucene commit to disk, translog trimmed
   ──► MERGE: small segments merged in the background
```

### Node roles

| Role | Job |
|------|-----|
| `master` (master-eligible) | Cluster state: indices, mappings, shard allocation. Use **3 master-eligible nodes** to avoid **split-brain** (voting quorum) |
| `data_hot` / `data_content` | Fast SSD, new data, indexing + heavy search |
| `data_warm` | Older, read-mostly data |
| `data_cold` | Rarely searched, can use searchable snapshots |
| `data_frozen` | Fully on object storage (S3/Azure Blob) via searchable snapshots, cheapest |
| `ingest` | Runs ingest pipelines |
| `ml` | Machine-learning jobs (anomaly detection) |
| coordinating-only | Routes requests and merges results (like a Splunk search head) |
| `transform`, `remote_cluster_client` | Transforms; cross-cluster search |

### Storage lifecycle: ILM

**Index Lifecycle Management (ILM)** moves data through phases automatically:

```
HOT (write, rollover at 50 GB or 30 days) → WARM (read-only, shrink/forcemerge) → COLD (searchable snapshot)
→ FROZEN (object storage, partially cached) → DELETE
```

Compare with Splunk: hot/warm/cold/frozen buckets. The names are almost identical, which makes them easy to remember. Newer deployments can use **data stream lifecycle (DSL)**, a simpler retention-only option.

### Search: the query languages

| Language | Where | Example | Use |
|----------|-------|---------|-----|
| **Kibana KQL** | Kibana search bar (Discover, dashboards, rules) | `event.code : "4625" and source.ip : 198.51.100.150` | Quick filtering. No aggregation, **no regex** |
| **Lucene query syntax** | Kibana (switch language), `query_string` | `event.code:4625 AND user.name:/adm.*/` | Filtering with regex, fuzzy and proximity |
| **Query DSL** | REST API (`GET index/_search`) | `{"query":{"bool":{"filter":[...]}}}` | What everything compiles to. Full power |
| **ES\|QL** | Discover, Dev Tools, rules, dashboards | `FROM novatech-windows \| STATS c=COUNT(*) BY source.ip` | Piped analytics, similar to SPL and Kusto. **GA since 8.14** |
| **EQL** | Security app, Dev Tools | `sequence by host.name [process where ...] [network where ...]` | Event sequences and process trees |
| **SQL** | `_sql` API | `SELECT ...` | Familiar for SQL users |

**Query context vs filter context** in the DSL: `must`/`should` **score** relevance. `filter`/`must_not` give a **yes/no** answer, are **cached** and are **faster**. Security searches should use filter context.

### Scaling and HA

* **Shards:** set at index creation (primaries can't change without reindex/split/shrink). **Replicas** can change at any time.
* Sizing rule of thumb: **10–50 GB per shard**. Avoid **oversharding** (thousands of tiny shards waste heap).
* **Cluster health:** 🟢 green (all shards assigned) / 🟡 yellow (all primaries OK, some replicas unassigned; normal on a single node) / 🔴 red (a primary is missing, so data is unavailable).
* **Cross-cluster search (CCS)** and **cross-cluster replication (CCR)** for multi-region setups.
* **Snapshots** to S3/Azure/GCS for backup.

### Ports

| Port | Use |
|------|-----|
| 9200 | Elasticsearch REST API (HTTP) |
| 9300 | Node-to-node transport |
| 5601 | Kibana |
| 5044 | Beats → Logstash (convention) |
| 8220 | Fleet Server |
| 9600 | Logstash monitoring API |

### Licensing and deployment

* **Self-managed:** **Free & Open ("Basic")** includes Elasticsearch, Kibana, Discover, **Elastic Security SIEM with detection rules**, Timelines, Cases and basic Elastic Defend. **Platinum/Enterprise** (paid; 30-day trial available) add **ML anomaly detection**, some advanced rule features and connectors, searchable snapshots (Enterprise), and more.
* **Elastic Cloud Hosted** (managed clusters) and **Elastic Cloud Serverless** (Security projects, no cluster management).
* Licence: Elastic License 2.0 / SSPL, and since 2024 also **AGPL** as an option for the source code.
* Current major line: **9.x** (9.0 released in 2025). Everything here also works on late 8.x versions, except where noted (for example, `LOOKUP JOIN` needs 8.18/9.0+).

### Elastic Security pieces

| Piece | What it is |
|-------|-----------|
| **Detection rules** | Run on a schedule. Types: Custom query (KQL/Lucene), Threshold, **EQL** (sequences), **ES\|QL**, Indicator match (threat intel), New terms, Machine learning. 1,000+ **prebuilt rules** mapped to MITRE |
| **Alerts** | Created by rules, stored in `.alerts-security.alerts-*` |
| **Timeline** | Investigation workspace (add events, notes, pin) |
| **Cases** | Case management (can push to Jira/ServiceNow) |
| **Entity analytics** | Host/user risk scores, asset criticality |
| **Attack Discovery / AI Assistant** | LLM-based alert summarisation (paid tiers) |

---

## 2.3 Microsoft Sentinel

### Big picture

```
 DATA SOURCES                         CONNECTORS                      LOG ANALYTICS WORKSPACE           MICROSOFT SENTINEL
 ─────────────                        ──────────                      ───────────────────────           ──────────────────
 Microsoft 365 / Entra ID / Defender ─► service-to-service connectors ─┐
 Azure resources                     ─► diagnostic settings          ─┤      Tables:                     Analytics rules → Alerts → INCIDENTS
 Windows VMs / on-prem servers       ─► Azure Monitor Agent (AMA) + DCR─┼──►  SecurityEvent, Syslog,   ◄──► Hunting, Workbooks, UEBA,
 Linux / firewalls (Syslog, CEF)     ─► AMA on a Linux log forwarder  ─┤      CommonSecurityLog,          Threat intelligence, Watchlists,
 Any app / SaaS                      ─► Logs Ingestion API / CCP     ─┘      SigninLogs, *_CL ...        Automation rules + Playbooks (Logic Apps)
                                                                         (queried with KQL)                → now inside the Microsoft Defender portal
```

Sentinel is **SaaS and cloud-native**. There are no servers to install, scale or patch. You pay for **data ingested and retained**. Microsoft runs the storage engine (the Azure Data Explorer / Kusto technology behind Log Analytics).

> **Portal change (2024–2026):** Sentinel is now part of the **unified Microsoft Defender portal** (`security.microsoft.com`) together with Defender XDR. Microsoft has announced that the Sentinel experience in the Azure portal will be retired. New customers are onboarded directly to the Defender portal. The concepts and KQL are the same in both portals. Only the menu locations change.

### Components

| Component | What it does | Splunk / Elastic analogy |
|-----------|-------------|--------------------------|
| **Log Analytics workspace** | The data store. Data is organised in **tables** with fixed schemas. Queried with KQL | Indexes / indices |
| **Tables** | `SecurityEvent`, `Syslog`, `CommonSecurityLog`, `SigninLogs`, `AuditLogs`, `DeviceProcessEvents` (Defender), custom `*_CL` | Index + sourcetype |
| **Data connectors** | Bring data in. Installed from the **Content hub** as part of solutions | TAs / Integrations |
| **Azure Monitor Agent (AMA)** | Agent for Windows/Linux. Replaced the legacy Log Analytics agent (MMA/OMS), which was retired in **Aug 2024** | UF / Elastic Agent |
| **Data Collection Rule (DCR)** | Defines **what** to collect (for example, which event IDs, which syslog facilities), optional **KQL transformation** (filter or modify at ingest), and **destination** table | `inputs.conf` + `props/transforms` / ingest pipeline |
| **Data Collection Endpoint (DCE)** | HTTPS endpoint used by some ingestion paths (Logs Ingestion API, custom text logs) | HEC |
| **Analytics rules** | Detection logic (KQL) that creates **alerts**, grouped into **incidents** | Correlation searches / detection rules |
| **Incidents** | Case object with alerts, entities, owner, status, severity, comments, tasks | Notables/findings / Elastic Cases |
| **Entities** | Account, Host, IP, URL, File, Process ... mapped from query columns | ES asset & identity / ECS fields |
| **Workbooks** | Interactive dashboards (Azure Monitor Workbooks) | Dashboards |
| **Hunting** | Saved hunting queries, **bookmarks**, livestream, hunts | Saved searches / Timelines |
| **Notebooks** | Jupyter notebooks (MSTICPy) | — |
| **Watchlists** | CSV lists (VIP users, allowed IPs, assets) queried with `_GetWatchlist()` | Lookups / enrich |
| **Threat intelligence** | IOCs from TAXII feeds, Defender TI, upload. Tables `ThreatIntelIndicators` / `ThreatIntelObjects` (the older one is `ThreatIntelligenceIndicator`) | Threat intel lookups / indicator index |
| **UEBA** | Behaviour baselines; tables `BehaviorAnalytics`, `IdentityInfo`, `UserPeerAnalytics` | Splunk UBA / Elastic ML |
| **Automation rules** | Simple, centrally managed actions on incidents (assign, tag, change severity, close, run playbook) | — |
| **Playbooks** | **Azure Logic Apps** workflows (SOAR): block IP, disable user, post to Teams | Splunk SOAR |
| **Content hub** | Marketplace of **solutions** (connectors + rules + workbooks + parsers + playbooks) | Splunkbase / Elastic integrations |
| **ASIM** | Normalisation parsers: `_Im_Authentication`, `_Im_NetworkSession`, `_Im_ProcessEvent` ... | CIM data models / ECS |
| **Repositories** | Deploy content from GitHub/Azure DevOps (detection-as-code) | — |

### Data path

```
Source ──► Connector/agent ──► (DCR transformation: KQL filter/parse at ingest) ──► table in workspace
       ──► Analytics rule runs on schedule (e.g. every 5 min, looking back 1 h)
       ──► results above threshold ──► ALERT (SecurityAlert table) ──► INCIDENT (SecurityIncident table)
       ──► Automation rule ──► Playbook (Logic App) ──► analyst investigates in the incident page
```

### Storage: table plans and retention

| Plan / tier | Use | Query ability | Cost |
|-------------|-----|---------------|------|
| **Analytics** | Security-relevant, frequently queried data | Full KQL, alerts, all features | Highest |
| **Basic** | High-volume, low-value logs (verbose firewall, debug) | Limited KQL, 30-day interactive, pay per query | Lower |
| **Auxiliary** | Very high-volume, rarely needed logs | Limited KQL, slow, pay per query | Lowest |
| **Sentinel data lake** (2025) | Long-term, cheap storage for large-scale hunting and AI/analytics jobs | Lake queries/jobs, KQL & notebooks | Low |

* **Interactive retention:** Analytics tables get **90 days free with Sentinel** and can be extended up to **2 years**.
* **Long-term retention (archive):** up to **12 years** total. Restore or **search jobs** to bring it back.
* **Free data:** Azure Activity, Office 365 audit (Exchange/SharePoint/Teams), and Defender alerts/incidents are ingested free.
* **Pricing:** pay-as-you-go **per GB**, or **commitment tiers** (100 GB/day, 200 GB/day ...) for a discount.

### Scaling and HA

Fully managed by Microsoft. You choose the **workspace region** (for example, *Central India* for data residency). Large companies use **multiple workspaces** (per region or per subsidiary) and query across them with `workspace("name").Table` / `union`. MSSPs use **Azure Lighthouse** to manage customer workspaces from one tenant. That is a very common setup in Indian MSSPs.

### Roles (RBAC)

**Microsoft Sentinel Reader** (view), **Responder** (manage incidents), **Contributor** (create rules and workbooks), **Automation Contributor** (attach playbooks to automation rules), **Playbook Operator** (run playbooks). In the Defender portal, **Unified RBAC** can also be used.

### Analytics rule types

| Type | Idea |
|------|------|
| **Scheduled** | Your KQL runs every N minutes/hours over a lookback window (up to 14 days). Most common |
| **NRT (near-real-time)** | Runs every minute. Simpler queries. Limited number per workspace |
| **Microsoft Security** | Creates incidents from Defender/Entra alerts (less needed in the unified portal, where Defender XDR correlation does this) |
| **Fusion / multistage attack detection** | ML correlates low-fidelity signals into high-fidelity multi-stage incidents |
| **ML Behavior Analytics** | Built-in anomaly models (for example, anomalous SSH or RDP logins) |
| **Threat Intelligence** | Matches TI indicators against your logs |
| **Anomaly** | Configurable ML anomaly templates |

---

## 2.4 Side-by-side: the same concept under different names

Learn this table well. It is the key to switching between SIEMs.

| Concept | Splunk | Elastic | Sentinel |
|---------|--------|---------|----------|
| Where data lives | **Index** (`index=windows`) | **Index / data stream** (`novatech-windows`, `logs-*`) | **Workspace → table** (`SecurityEvent`) |
| Data format label | **sourcetype** | `event.dataset` / `data_stream.dataset` | Table name / `Type` column |
| One record | Event | Document | Row / record |
| Timestamp field | `_time` | `@timestamp` | `TimeGenerated` |
| Original text | `_raw` | `message` / `event.original` | `RawData`, `SyslogMessage` |
| Host field | `host` | `host.name` | `Computer` |
| Collection agent | Universal Forwarder | Elastic Agent / Beats | Azure Monitor Agent (AMA) |
| Agent management | Deployment Server | Fleet | DCRs + Azure Arc / Azure Policy |
| Heavy pre-processing | Heavy Forwarder | Logstash | Logstash plugin / DCR transformation |
| HTTP ingestion | HEC (8088) | `_bulk` API | Logs Ingestion API (via DCE) |
| Parsing config | `props.conf` / `transforms.conf` | Mapping + ingest pipeline | DCR transformation / KQL parsers (functions) |
| Schema | CIM | ECS | ASIM |
| Main query language | **SPL** | **ES\|QL**, Kibana KQL, Lucene, EQL | **KQL (Kusto)** |
| Search UI | Search & Reporting app | Discover | Logs / Advanced hunting |
| Saved filter / snippet | Macro, event type | Saved query | Function (saved KQL) |
| Lookup table | Lookup (CSV / KV store) | Enrich policy / lookup index | Watchlist / `datatable` / `externaldata` |
| Detections | Alerts, ES correlation searches (detections) | Detection rules | Analytics rules |
| Alert object | Triggered alert / ES finding (notable) | Alert | Alert → **Incident** |
| Dashboard | Dashboard Studio / Classic (Simple XML) | Kibana dashboard / Lens | Workbook |
| SOAR | Splunk SOAR | Connectors / Tines / Shuffle (external) | Playbooks (Logic Apps) + automation rules |
| UEBA | Splunk UBA / ES risk | ML jobs, entity risk scoring | UEBA |
| Storage tiers | hot → warm → cold → frozen → thawed | hot → warm → cold → frozen → delete (ILM) | Analytics → Basic/Auxiliary → long-term retention / data lake |
| HA unit | Indexer cluster (RF/SF) | Shards + replicas | Managed by Microsoft |
| Licence model | GB/day or workload | Resource-based (self-managed nodes) / cloud consumption | Pay per GB ingested + retention |
| Deployment | On-prem or Splunk Cloud | On-prem, Elastic Cloud, Serverless | SaaS only (Azure) |

### Strengths and weaknesses (if asked "compare them")

| | Strengths | Weaknesses |
|-|-----------|-----------|
| **Splunk** | Most powerful and mature query language (SPL), huge app ecosystem, flexible schema-on-read, market leader in large enterprises | Expensive per GB, needs infrastructure skills on-prem |
| **Elastic** | Free core, very fast search, open source roots, built-in EDR (Elastic Defend), flexible deployment | Mapping/shard management is hard at scale, several query languages to learn |
| **Sentinel** | No infrastructure, native integration with Microsoft 365/Entra/Defender (free ingest for some data), Logic Apps SOAR, scales automatically | Azure-only, cost grows quickly with volume, less control over storage, depends on the Microsoft ecosystem |

---

## 2.5 Quick self-check

1. Draw Splunk's distributed architecture. Where does parsing happen? What does the UF do?
2. Explain hot/warm/cold/frozen/thawed buckets, and the Elastic ILM equivalent.
3. What are the RF and SF in Splunk? With RF=3 and SF=2, how many indexers can fail without data loss?
4. What is a shard? What is a replica? Why can't you change the primary shard count easily?
5. `text` vs `keyword`: which one can you aggregate on, and why?
6. What happens to a document between `_bulk` and being searchable? (refresh, translog)
7. In Sentinel, what is a DCR and what can a transformation do?
8. What is the difference between an alert and an incident in Sentinel?
9. Name three Sentinel table plans and when you would use each.
10. Fill in the blank: `_time` ↔ `@timestamp` ↔ `________`; `sourcetype` ↔ `________` ↔ table name.
