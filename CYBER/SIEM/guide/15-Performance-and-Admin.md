# Chapter 15 — Performance, Administration and Best Practice

Interviewers check two more things: **can you write efficient queries**, and **do you understand how the platform is run** (health, licensing, retention, access)? This chapter covers both for each SIEM.

---

## 15.1 The universal rules of fast queries

1. **Filter by time first.** The smallest time range that answers the question.
2. **Filter by the "partition" next:** `index`/`sourcetype` (Splunk), index pattern/data stream (Elastic), table (KQL).
3. **Filter as early as possible**, before any transformation (`stats`, `eval`, `join`).
4. **Prefer exact/indexed matches** over leading wildcards and regex (`*admin` and `regex` scan everything).
5. **Reduce columns early** (`fields`, `KEEP`, `project`).
6. **Aggregate before joining.** Put the smaller table on the correct side.
7. **Use pre-computed data** when it exists (accelerated data models, summary indices, rollups/transforms, summary rules).

---

## 15.2 Splunk performance

### How a search runs (and why the order matters)

The search head sends the **first part** of the search (everything before the first *transforming* or *centralised* command) to the indexers in parallel (**map**). The results come back to the search head for the **reduce** part.

| Command type | Runs where | Examples |
|--------------|-----------|----------|
| **Streaming (distributable)** | On indexers, event by event | `search`, `where`, `eval`, `rex`, `fields`, `rename`, `lookup` (most) |
| **Transforming** | Partial on indexers, final on the search head | `stats`, `chart`, `timechart`, `top`, `rare` |
| **Centralised streaming** | Search head only, in order | `streamstats`, `transaction`, `head`, `dedup` (partly), `eventstats` |
| **Generating** | Start the search | `search`, `tstats`, `inputlookup`, `makeresults`, `rest` |

So: filter with `search`/`where` and drop fields **before** `transaction`/`streamstats`/`join`, or the search head has to process every raw event alone.

### Splunk do's and don'ts

| Slow | Fast | Why |
|------|------|-----|
| `index=* EventID=4625` | `index=windows sourcetype=novatech:winsec EventID=4625` | Only reads the needed buckets |
| `search ... \| search user=admin*` | `... user=admin*` in the base search | Filter at the indexers |
| `NOT user=svc*` alone | Add positive terms first | Negation can't use the index well |
| `\| transaction src` | `\| stats min(_time) max(_time) values(x) BY src` | `transaction` is memory-heavy |
| `\| join src [search ...]` | `\| stats ... BY src` over both sources, or a `lookup` | `join` subsearch has 50,000-row/60 s limits |
| `*admin*` | `admin*` or `TERM(admin.it)` | Leading wildcards can't use the lexicon |
| `\| table *` | `\| fields _time host user` | Less data moved |
| Verbose mode always | **Fast mode** for stats searches | Verbose extracts all fields |

**`tstats`: the fastest command.** It reads only the **tsidx index files** (indexed fields: `index`, `sourcetype`, `host`, `source`, `_time`, plus indexed extractions and **accelerated data models**). It never touches raw events.

```spl
| tstats count WHERE index=windows OR index=linux BY index sourcetype host
| tstats count WHERE index=network sourcetype=novatech:fw BY _time span=1h
```

### Data models and CIM

The **Common Information Model (CIM)** is Splunk's normalisation standard (like ECS for Elastic, ASIM for Sentinel). A **data model** is a CIM-shaped view (`Authentication`, `Network_Traffic`, `Endpoint`, `Web`, `DNS` ...). **Accelerating** it builds summary tsidx files in the background, and `tstats` on them is **10–100× faster** than raw searches. Splunk ES detections rely on this.

```spl
| tstats summariesonly=true count FROM datamodel=Authentication
    WHERE Authentication.action="failure" BY Authentication.src Authentication.user span=1h
| rename Authentication.* AS *
```

To use it, your sourcetypes must be **CIM-compliant** (field aliases/eval to `src`, `user`, `action`, plus **tags** via `eventtypes.conf` + `tags.conf`). This is why props.conf in our app adds `FIELDALIAS-src` and `EVAL-action`. The *CIM Validator* / *Add-on Builder* help check compliance.

### Other Splunk acceleration options

| Option | What it is |
|--------|------------|
| **Report acceleration** | Auto-summary for a saved transforming search |
| **Summary indexing** | A scheduled search writes results to a summary index (`collect`/`si*` commands) |
| **Data model acceleration** | tsidx summaries used by `tstats` / Pivot |
| **Base search + post-process** | Dashboards: one search, several panels |

### Job Inspector

**Job → Inspect Job** shows the time spent per phase (`command.search.rawdata`, `dispatch.stream.remote`, ...), scanned vs returned event counts, and **lispy** (the index-level filter Splunk built). If "scanned" is much bigger than "returned", improve the base search.

---

## 15.3 Splunk administration

### Licensing and data volume

* Splunk Enterprise licence = **GB ingested per day** (raw data size, before compression). Splunk Cloud may use ingest or **workload/SVC** pricing.
* Going over the licence creates a **licence warning**. Indexing never stops, but repeated warnings in a rolling window can **block searching** of non-internal indexes. The exact rule depends on the licence type and size (large Enterprise licences are not search-blocked). Interview answer: "Splunk keeps indexing; it can restrict search, never drops data."
* Check usage: **Settings → Licensing**, or:

```spl
index=_internal source=*license_usage.log type=Usage earliest=-1d
| stats sum(b) AS bytes BY idx st
| eval GB=round(bytes/1024/1024/1024,3) | sort - GB
```

### Retention and buckets

Data ages **hot → warm → cold → frozen** (deleted or archived) according to `indexes.conf`:

```ini
[windows]
homePath   = $SPLUNK_DB/windows/db          # hot + warm (fast disk)
coldPath   = $SPLUNK_DB/windows/colddb      # cold (cheaper disk)
thawedPath = $SPLUNK_DB/windows/thaweddb    # restored frozen data
frozenTimePeriodInSecs = 15552000            # 180 days, then freeze
maxTotalDataSizeMB = 500000                  # size cap (whichever limit hits first)
coldToFrozenDir = /archive/windows           # archive instead of delete
```

**SmartStore** puts warm buckets in S3-compatible object storage with a local cache (common in large/cloud deployments).

### Health and troubleshooting commands

| Need | Command / place |
|------|-----------------|
| Is data arriving? | `\| tstats latest(_time) AS last WHERE index=* BY index sourcetype \| eval lag_min=round((now()-last)/60)` |
| Forwarders reporting? | **Monitoring Console → Forwarders**, or `index=_internal sourcetype=splunkd group=tcpin_connections` |
| Parsing/timestamp errors | `index=_internal sourcetype=splunkd component IN (DateParserVerbose, LineBreakingProcessor, AggregatorMiningProcessor) log_level=WARN` |
| Which config wins? | `splunk btool props list novatech:winsec --debug` |
| Reload without restart | `\| rest /services/data/inputs/monitor`, `splunk reload deploy-server` |
| Indexing delay | `\| eval lag=_indextime-_time \| stats avg(lag) max(lag) BY sourcetype` |
| Internal indexes | `_internal` (Splunk logs), `_audit` (user actions/searches), `_introspection` (resources), `_telemetry` |

### Access control (RBAC)

**Roles** (`user`, `power`, `admin`, `sc_admin`, ES `ess_analyst`...) define **which indexes** a user can search (`srchIndexesAllowed`), **capabilities** (schedule searches, edit inputs), and **search limits** (concurrent searches, disk quota, time window). Knowledge objects have **permissions** (private / app / global, read/write per role). Audit with `index=_audit action=search`.

---

## 15.4 Elastic performance

### Query vs filter context

```json
GET novatech-windows/_search
{ "query": { "bool": {
    "filter":   [ { "term": { "event.code": "4625" } },
                  { "range": { "@timestamp": { "gte": "2026-03-10", "lt": "2026-03-12" } } } ],
    "must_not": [ { "term": { "source.ip": "127.0.0.1" } } ]
} } }
```

* **filter** = yes/no, **no scoring**, **cached**. Use it for every SIEM search (we don't need relevance ranking).
* **must/should** = scored (full-text relevance). Kibana puts KQL in filter context anyway.

### Elastic do's and don'ts

| Slow | Fast | Why |
|------|------|-----|
| `FROM *` / `logs-*` on everything | Specific index/data stream + a time filter first | Fewer shards to search |
| Leading wildcard `*admin` on `keyword` | `wildcard` field type, or exact `term` | Leading wildcards scan the term dictionary |
| Regex on `text` fields | `keyword` fields, `CIDR_MATCH`, structured fields parsed at ingest | Parse once, not every query |
| Runtime fields / `GROK` in every query | Ingest pipeline extraction | Runtime work at query time is costly |
| `terms` agg on `text` | Aggregate on `keyword` | `text` can't be aggregated (fielddata) |
| Huge `size` / deep pagination | `search_after` + PIT, or ES\|QL `STATS` | Avoid memory pressure |
| Many tiny shards | Shards of ~10–50 GB, ILM rollover | Every shard costs heap and threads |

**Profile a query:** add `"profile": true` to a `_search`, or use **Dev Tools → Search Profiler** (time per query component per shard). ES|QL: `POST _query?pretty` with `"profile": true`.

### Shards, replicas, and mappings

* An index is split into **primary shards** (set at creation) with **replicas** (copies on other nodes for high availability and read throughput).
* **Mapping explosion:** too many unique fields (> 1,000 by default, `index.mapping.total_fields.limit`) → use explicit mappings/ECS, `flattened` fields, or `dynamic: false`.
* **keyword vs text:** `keyword` = exact, sortable, aggregatable (IP strings, usernames, hosts). `text` = analysed for full-text search (messages). ECS often uses multi-fields (`message` text + `.keyword`).

### Pre-computed data

| Feature | Use |
|---------|-----|
| **Transforms** (pivot/latest) | Build entity-centric summary indices (bytes per host per day) |
| **Rollups** (deprecated in favour of downsampling) | — |
| **Downsampling** | Time-series data streams: keep hourly averages of old metrics |
| **Enrich policies** | Lookup at ingest time (asset criticality into each event) |

---

## 15.5 Elastic administration

### Data lifecycle (ILM) and data tiers

```json
PUT _ilm/policy/novatech-logs
{ "policy": { "phases": {
    "hot":    { "actions": { "rollover": { "max_primary_shard_size": "50gb", "max_age": "1d" } } },
    "warm":   { "min_age": "7d",   "actions": { "shrink": { "number_of_shards": 1 }, "forcemerge": { "max_num_segments": 1 } } },
    "cold":   { "min_age": "30d",  "actions": { "searchable_snapshot": { "snapshot_repository": "s3-repo" } } },
    "frozen": { "min_age": "90d",  "actions": { "searchable_snapshot": { "snapshot_repository": "s3-repo" } } },
    "delete": { "min_age": "180d", "actions": { "delete": {} } }
} } }
```

**Data tiers:** hot (fast SSD, indexing + recent search) → warm → cold (searchable snapshots, fewer replicas) → frozen (data mostly in object storage, cached on demand) → delete. Equivalent to Splunk hot/warm/cold/frozen buckets and Sentinel analytics → data lake/archive.

**Data streams** (`logs-system.auth-default`) are append-only aliases over hidden backing indices (`.ds-logs-...-000001`) that ILM rolls over automatically. Elastic Agent integrations write to data streams named `type-dataset-namespace`.

### Health and troubleshooting

| Need | API |
|------|-----|
| Cluster health (green/yellow/red) | `GET _cluster/health` |
| Nodes, heap, disk | `GET _cat/nodes?v&h=name,node.role,heap.percent,disk.used_percent,cpu` |
| Index sizes and doc counts | `GET _cat/indices/novatech-*?v&s=index` |
| Shards and why unassigned | `GET _cat/shards?v`, `GET _cluster/allocation/explain` |
| Is data arriving? | ES\|QL: `FROM logs-* \| STATS last = MAX(@timestamp) BY data_stream.dataset` |
| Ingest pipeline errors | `GET _nodes/stats/ingest`, the `error.message` field we set in `on_failure` |
| Fleet agents | **Fleet → Agents** (healthy/unhealthy/offline, policy version) |
| Slow queries | Slow log (`index.search.slowlog.threshold.query.warn: 5s`) |

**Yellow** = all primaries are assigned but some replicas are not (normal on a single-node lab). **Red** = at least one primary shard is missing, so data is unavailable.

### Security and access

* **Users, roles, API keys** (Stack Management → Security). Roles grant **index privileges** (`read` on `novatech-*`), **cluster privileges**, and **Kibana feature privileges** per **space**.
* **Document-level and field-level security** (hide events or fields per role, for example mask `user.name` for an external MSSP).
* **Spaces** separate Kibana objects (dashboards, rules) per team or customer.
* **Audit logging** (`xpack.security.audit.enabled: true`).
* Licensing: **Free/Basic** has core SIEM features (detections, timelines, cases). **Platinum/Enterprise** (or Elastic Cloud tiers / Serverless Security Complete) adds ML anomaly detection, some response actions, searchable snapshots, cross-cluster features, and more.

---

## 15.6 KQL (Sentinel / Log Analytics) performance

| Slow | Fast | Why |
|------|------|-----|
| No time filter | `where TimeGenerated > ago(1d)` **first** | Data is partitioned by time |
| `search "x"` / `union *` | Specific table + column filter | Scans every table and column |
| `contains "admin"` | `has "admin"` (whole term) | `has` uses the term index; `contains` scans substrings |
| `=~` / `in~` everywhere | Case-sensitive `==` / `in` when you know the case | Faster comparisons |
| `matches regex` early | Cheap `has`/`==` filters first, regex last | Regex is CPU-heavy |
| `extend` / `parse` before `where` | `where` on raw columns first, then parse | Parse fewer rows |
| `join` big tables | Filter + `summarize` both sides first. Put the **smaller table on the left** (default `innerunique` dedups the left). Use `lookup` for small dimension tables | Less data shuffled |
| `distinct` + `count` | `dcount()` (approximate, fast) | One pass |
| Calling `now()`/`ago()` in a loop | Compute once with `let` | Same value |

**Query stats:** in the Log Analytics query editor, open **Query details** (CPU time, data scanned, peak memory). On ADX: `.show queries` / the query **Stats** tab.

---

## 15.7 Sentinel administration and cost

### Cost model

* Sentinel and Log Analytics charge per **GB ingested** (pay-as-you-go or **commitment tiers** of 100 GB/day and up, with discounts). Sentinel is a charge **on top of** Log Analytics ingestion (unified pricing in newer offers).
* **Free data sources**: Azure Activity, Office 365 audit (Exchange/SharePoint/Teams), Microsoft Defender XDR **alerts/incidents**, Sentinel health, etc. (Raw Defender XDR event tables are not free.)
* **Table plans:**

| Plan | Cost | Query | Retention (interactive) | Use for |
|------|------|-------|------------------------|---------|
| **Analytics** | Highest | Full KQL, analytics rules | 90 days included (up to 2 years) | Security-relevant logs used by detections |
| **Basic** | Lower | Limited KQL, single table, pay per query | 30 days | High-volume verbose logs used for investigation |
| **Auxiliary / Data lake** | Lowest | Slower queries/jobs, summary rules | Long-term | Compliance, audit, rarely-queried logs |

* **Total retention** up to **12 years** (long-term retention/archive). Restore archived data or run **search jobs** to query it.
* Cut cost by **filtering in DCR transformations** (drop noisy events/columns before ingestion), choosing the right table plan, and using **summary rules** to aggregate verbose logs into small analytics tables.

```kql
// Which tables cost the most (billable GB in the last 30 days)?
Usage
| where TimeGenerated > ago(30d) and IsBillable == true
| summarize GB = sum(Quantity) / 1024 by DataType
| order by GB desc
```

### Health and troubleshooting

| Need | KQL / place |
|------|-------------|
| Is data arriving per table? | `union withsource=T * \| where TimeGenerated > ago(1d) \| summarize last = max(TimeGenerated), n = count() by T` |
| Agent (AMA) heartbeat | `Heartbeat \| summarize last = max(TimeGenerated) by Computer \| where last < ago(15m)` |
| Ingestion delay | `T \| extend delay = ingestion_time() - TimeGenerated \| summarize avg(delay), max(delay)` |
| Connector status | Sentinel → **Data connectors** page, `SentinelHealth` table (enable health monitoring) |
| Analytics rule failures | `SentinelHealth \| where SentinelResourceType == "Analytics Rule" and Status != "Success"` |
| Who did what (audit) | `SentinelAudit`, `AzureActivity`, `LAQueryLogs` (query auditing) |

### Access (Azure RBAC)

| Role | Can do |
|------|--------|
| **Microsoft Sentinel Reader** | View data, incidents, workbooks |
| **Microsoft Sentinel Responder** | Reader + manage incidents (assign, status, comment) |
| **Microsoft Sentinel Contributor** | Responder + create/edit analytics rules, workbooks, connectors |
| **Microsoft Sentinel Playbook Operator** | Run playbooks |
| **Logic App Contributor** | Create/edit playbooks |
| **Log Analytics Reader/Contributor** | Workspace-level data access |

**Table-level** and **resource-context** RBAC limit which tables or which Azure resources' logs a user can query. **Azure Lighthouse** lets an MSSP manage many customer workspaces from one tenant. **Workspace design:** one central workspace per region/tenant is the usual starting point. Split for data sovereignty, billing, or strict access separation.

---

## 15.8 Best practices checklist (all SIEMs)

| Area | Practice |
|------|----------|
| **Data** | Onboard by use case (what will you detect?), not "log everything". Normalise (CIM/ECS/ASIM). Timestamps in UTC. Sync clocks with NTP |
| **Coverage** | Map data sources and rules to MITRE ATT&CK (Splunk ES/SSE, Elastic coverage overview, Sentinel MITRE page). Close the gaps that matter |
| **Quality** | Monitor parsing errors, ingestion delay, silent sources ("no data for 1 h" alert) |
| **Detections** | Detection-as-code, peer review, test with attack simulation, track FP rates |
| **Retention** | Meet legal needs (CERT-In: 180 days in India, PCI DSS: 1 year with 3 months online, ISO 27001/RBI/SEBI rules as applicable) |
| **Security of the SIEM** | MFA, least-privilege roles, audit logging, protect forwarder/agent configs and API keys, separate admin accounts |
| **Cost** | Filter at the source/DCR, tier old data, summarise verbose logs |
| **People/process** | Runbooks per alert, shift handover notes, metrics (MTTD, MTTR, alerts per analyst, FP rate) |

### Remember it

```
Fast queries: time → index/table → filter early → exact matches → fewer columns → aggregate before join
Splunk:  streaming vs transforming, tstats + accelerated data models (CIM), Job Inspector, buckets hot→warm→cold→frozen, licence = GB/day
Elastic: filter context, keyword vs text, shards/replicas, ILM + data tiers, _cat APIs, green/yellow/red
Sentinel: TimeGenerated first, has > contains, small table left in joins, table plans (Analytics/Basic/Aux), Usage table, SentinelHealth, Azure RBAC roles
```
