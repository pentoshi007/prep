# Chapter 5 — Data Onboarding: Getting Logs In and Making Them Usable

"How would you onboard a new log source?" is one of the most common L1/L2 interview questions. The answer has the same shape in every SIEM:

```
1. Identify the source and format      (what is it? syslog? JSON? CSV? how much per day?)
2. Choose the collection method        (agent / syslog / API / HTTP)
3. Decide where it lands               (index / data stream / table) + retention + access
4. Parse it                            (timestamp, line breaking, fields)
5. Normalise it                        (CIM / ECS / ASIM field names)
6. Validate                            (count, time, fields, no duplicates, latency)
7. Use it                              (dashboards, detections, documentation)
```

This chapter does steps 2–6 for the NovaTech files in all three SIEMs.

---

## 5.1 Where the data lands

### Splunk: indexes and sourcetypes

* **Index** = *where* data is stored. It sets **retention** and **access control** (roles are granted per index). Create indexes per data domain or retention need, **not** per host.
* **Sourcetype** = *what format* the data is in. It decides **how it is parsed**. One index can hold many sourcetypes.

Our `indexes.conf`:

```ini
[windows]
homePath   = $SPLUNK_DB/windows/db          # hot + warm buckets
coldPath   = $SPLUNK_DB/windows/colddb      # cold buckets
thawedPath = $SPLUNK_DB/windows/thaweddb    # restored frozen buckets
frozenTimePeriodInSecs = 15552000           # 180 days, then freeze (delete/archive)
```

The UI way: **Settings → Indexes → New Index**. The CLI way: `splunk add index windows`.

### Elastic: indices, templates and mappings

Elastic needs to know each field's **type** before it stores data. Once a field is mapped you **cannot change its type** without reindexing (schema-on-write).

Our `index_template.json` (shortened):

```json
{
  "index_patterns": ["novatech-*"],                  ← applies to any new index matching this
  "priority": 500,
  "template": {
    "settings": { "number_of_shards": 1, "number_of_replicas": 0 },
    "mappings": {
      "dynamic_templates": [ { "strings_as_keyword": {
          "match_mapping_type": "string", "mapping": { "type": "keyword" } } } ],  ← new strings → keyword
      "properties": {
        "@timestamp":  { "type": "date" },
        "message":     { "type": "text", "fields": { "keyword": { "type": "keyword" } } },
        "source":      { "properties": { "ip": { "type": "ip" }, "geo": { "properties": {
                          "location": { "type": "geo_point" } } } } },
        "destination": { "properties": { "ip": { "type": "ip" } } }
      }
    }
  }
}
```

Why it matters:

* `source.ip` as type **`ip`** lets you do CIDR searches (`source.ip : "10.10.0.0/16"`) and use the ES|QL `CIDR_MATCH`. As a plain string you could not.
* `geo_point` lets Kibana **Maps** plot sign-ins.
* `keyword` for strings gives exact matching and aggregations. `message` stays `text` for full-text search.

Check a mapping: `GET novatech-windows/_mapping`. Production uses **data streams** (`logs-<dataset>-<namespace>`), **component templates** and **ILM policies**, all created automatically by Elastic Agent integrations.

### Sentinel: workspace tables

Every table has a **fixed schema**. Built-in tables (`SecurityEvent`, `Syslog` ...) are created by connectors. **Custom tables** end in `_CL` and you define their columns. Each table also has a **plan** (Analytics/Basic/Auxiliary) and a **retention** setting.

Every row automatically gets: `TimeGenerated`, `Type` (table name), `TenantId`, `_ResourceId`, `_IsBillable`, `_BilledSize`.

Change retention at **Log Analytics workspace → Tables → (table) → Manage table**.

---

## 5.2 Getting data in: the collection methods

### Splunk

| Method | How | When |
|--------|-----|------|
| **Upload** (UI) | Settings → Add Data → **Upload** → pick file → set sourcetype (preview) → index → Submit | One-off files (max 500 MB), learning |
| **Monitor** | `inputs.conf` `[monitor:///path]` (UF or Splunk itself) | Continuous log files (our lab app) |
| **Oneshot** (CLI) | `splunk add oneshot <file> -index X -sourcetype Y` | One-time historical load |
| **Network** | `[udp://514]` / `[tcp://9514]` | Syslog (better: a syslog server like rsyslog or Splunk Connect for Syslog (SC4S) writing files that a UF monitors) |
| **Windows event log** | `[WinEventLog://Security]` on a UF | Windows hosts |
| **Scripted / modular inputs** | Add-ons from Splunkbase | APIs (cloud, SaaS) |
| **HEC** | HTTP POST with a token | Apps, containers, serverless |

Our lab app used **monitor**:

```ini
[monitor:///opt/novatech/raw/auth.log]
index = linux
sourcetype = linux_secure

[monitor:///opt/novatech/raw/nginx_access.log]
index = web
sourcetype = access_combined
host = web-prod-01          # fixed host value for this file
```

Equivalent **oneshot** load (only if you did *not* mount the app, or you'll get duplicates):

```bash
docker exec -u splunk splunk /opt/splunk/bin/splunk add oneshot /opt/novatech/raw/auth.log \
  -index linux -sourcetype linux_secure -auth admin:Novatech@2026
```

**HEC** example: send one event with curl:

```bash
# Settings → Data Inputs → HTTP Event Collector → Global Settings: Enable → New Token (index=cloud)
curl -k https://localhost:8088/services/collector/event \
  -H "Authorization: Splunk <your-token>" \
  -d '{"time": 1773222510, "host": "entra-id", "sourcetype": "novatech:signin", "index": "cloud",
       "event": {"UserPrincipalName": "test.user@novatech.example", "ResultType": "50126"}}'
# → {"text":"Success","code":0}
```

### Elastic

| Method | How | When |
|--------|-----|------|
| **Kibana file upload** | Home → **Upload a file** (or Integrations → Upload file). Kibana auto-detects the format and suggests a mapping and pipeline | Learning, one-off files (default limit 100 MB) |
| **Elastic Agent + integration** | Fleet → Agent policy → add integration (System, Windows, Nginx, Cisco ASA ...) | **Production standard**. Parsing, mapping, dashboards and rules included |
| **Beats** | `filebeat.yml` inputs + modules (`filebeat modules enable system nginx`) | Older or lightweight setups |
| **Logstash** | `input` → `filter` → `output` | Heavy transforms, many outputs, buffering |
| **`_bulk` API** | POST NDJSON | Scripts, our lab |

A Filebeat example (theory):

```yaml
filebeat.inputs:
  - type: filestream
    id: nginx-access
    paths: ["/var/log/nginx/access.log"]
output.elasticsearch:
  hosts: ["https://es01:9200"]
  pipeline: "novatech-nginx"        # run this ingest pipeline on every event
```

A Logstash pipeline for our firewall file:

```ruby
input  { file { path => "/data/raw/firewall.log" start_position => "beginning" sincedb_path => "/dev/null" } }
filter {
  grok { match => { "message" => "^%{TIMESTAMP_ISO8601:ts} %{HOSTNAME:[observer][name]} %{GREEDYDATA:kvpairs}" } }
  kv   { source => "kvpairs" remove_field => ["kvpairs"] }          # action=allow src_ip=... → fields
  date { match => ["ts", "ISO8601"] target => "@timestamp" }
  mutate {
    rename  => { "src_ip" => "[source][ip]"  "dst_ip" => "[destination][ip]"
                 "dst_port" => "[destination][port]"  "action" => "[event][action]" }
    convert => { "[destination][port]" => "integer"  "bytes_out" => "integer" }
  }
}
output { elasticsearch { hosts => ["http://localhost:9200"] index => "novatech-firewall-ls"
                         user => "elastic" password => "${ES_PASS}" } }
```

> Logstash uses `[source][ip]` bracket syntax for nested fields. Ingest pipelines and Kibana use dot notation `source.ip`.

### Sentinel

| Method | How | When |
|--------|-----|------|
| **Service-to-service connectors** | One click in the connector page (Entra ID, M365, Defender XDR, Azure Activity) | Microsoft sources |
| **AMA + DCR** | Install the Azure Monitor Agent (via Azure, or **Azure Arc** for on-prem/other clouds). A DCR selects what to collect | Windows events, Syslog, CEF (through a Linux forwarder), custom text files |
| **Logs Ingestion API** | HTTPS POST to a **DCE** → DCR → table | Custom apps, our optional loader |
| **Codeless Connector Platform (CCP)** | Connector defined as JSON that polls an API | SaaS sources |
| **Logstash output plugin** | `microsoft-sentinel-log-analytics-logstash-output-plugin` | Existing Logstash pipelines |
| **ADX ingestion (lab)** | Get data → file | Our KQL practice lab |

A DCR for Windows Security events with an **XPath** filter (only collect what you need, which saves money):

```
Security!*[System[(EventID=4624 or EventID=4625 or EventID=4688 or EventID=4720 or EventID=4728 or EventID=1102)]]
Microsoft-Windows-Sysmon/Operational!*[System[(EventID=1 or EventID=3 or EventID=10)]]
```

---

## 5.3 Parsing: making fields

### Splunk: `props.conf` and `transforms.conf` line by line

Our Windows JSON sourcetype:

```ini
[novatech:winsec]
SHOULD_LINEMERGE = false              # each line is its own event (don't merge lines)
LINE_BREAKER = ([\r\n]+)              # break events on newlines (the captured group is discarded)
TIME_PREFIX = "TimeCreated":\s*"      # regex: the timestamp starts right after this text
TIME_FORMAT = %Y-%m-%dT%H:%M:%S.%3NZ  # strptime format (%3N = milliseconds)
MAX_TIMESTAMP_LOOKAHEAD = 30          # only look 30 characters after TIME_PREFIX
TZ = UTC                              # the time zone of the data
KV_MODE = json                        # SEARCH-time JSON field extraction
TRANSFORMS-host = novatech_json_computer_host   # INDEX-time: rewrite host from the event
FIELDALIAS-cim = TargetUserName AS user IpAddress AS src Computer AS dest   # search-time alias
EVAL-action = case(EventID==4624,"success", EventID==4625,"failure")         # calculated field
```

```ini
# transforms.conf
[novatech_json_computer_host]
REGEX = "Computer":\s*"([^"]+)"      # capture the computer name
FORMAT = host::$1                     # write it as host=...
DEST_KEY = MetaData:Host              # into the event's host metadata
```

**The "Magic 8" props settings** (Splunk best practice for every sourcetype; interviewers love this):

1. `SHOULD_LINEMERGE` (false)
2. `LINE_BREAKER`
3. `TIME_PREFIX`
4. `TIME_FORMAT`
5. `MAX_TIMESTAMP_LOOKAHEAD`
6. `TRUNCATE` (max event length, default 10000)
7. `EVENT_BREAKER_ENABLE` (UF load balancing on event boundaries)
8. `EVENT_BREAKER`

Set them explicitly. Leaving Splunk to guess is slower and error-prone.

**Index-time vs search-time settings in props.conf:**

| Index-time (on indexer/HF, needs re-ingest to change) | Search-time (on search head, change anytime) |
|------------------------------------------------------|---------------------------------------------|
| `LINE_BREAKER`, `SHOULD_LINEMERGE`, `TRUNCATE` | `KV_MODE` |
| `TIME_PREFIX`, `TIME_FORMAT`, `TZ` | `EXTRACT-<name>` (inline regex) |
| `TRANSFORMS-<name>` (host/sourcetype/index override, routing, nullQueue) | `REPORT-<name>` (regex in transforms.conf) |
| `SEDCMD-<name>` (masking, e.g. credit card numbers) | `FIELDALIAS-<name>` |
| `INDEXED_EXTRACTIONS` (CSV/JSON/TSV/W3C) | `EVAL-<field>` (calculated fields) |
| | `LOOKUP-<name>` (automatic lookups) |

**Why prefer search-time extraction?** It is flexible (fix a regex and old data is fixed too), saves disk, and does not slow indexing. Use index-time only for things you must have at ingest: correct `host`, routing, masking, dropping noise.

Linux `linux_secure` search-time extractions in our app:

```ini
EXTRACT-ssh  = (?<ssh_result>Failed|Accepted) (?<auth_method>password|publickey) for (?:invalid user )?(?<user>\S+) from (?<src>\S+) port (?<src_port>\d+)
EXTRACT-sudo = sudo(?:\[\d+\])?:\s+(?<sudo_user>\S+) : TTY=\S+ ; PWD=\S+ ; USER=(?<run_as>\S+) ; COMMAND=(?<sudo_command>.+)$
```

`(?<name>...)` is a **named capture group**. Each group becomes a field. The same regex works in `| rex` at search time (Chapter 9).

**Masking with SEDCMD** (for example, hide passwords typed on command lines before they are stored):

```ini
SEDCMD-maskpass = s/-p \S+/-p ********/g
```

**Dropping noise at index time** (saves licence), for example the hourly CRON lines:

```ini
# props.conf                              # transforms.conf
[linux_secure]                            [drop_cron]
TRANSFORMS-null = drop_cron               REGEX = CRON\[\d+\]: pam_unix
                                          DEST_KEY = queue
                                          FORMAT = nullQueue
```

**Helpful UI tools:**

* **Field Extractor (IFX):** in search results, choose *Event Actions → Extract Fields* to build a regex by highlighting text.
* `splunk btool props list linux_secure --debug` shows the final merged config and which file each line came from.

**JSON trap:** don't set both `INDEXED_EXTRACTIONS = json` *and* `KV_MODE = json`, or every field appears **twice** (multivalue). Use one or the other (and if you use indexed extractions, set `KV_MODE = none` and `AUTO_KV_JSON = false` on the search head).

### Elastic: ingest pipelines (and runtime fields)

An **ingest pipeline** is an ordered list of **processors** that runs before a document is stored. Here is one for raw auth.log lines (paste into **Dev Tools**):

```json
PUT _ingest/pipeline/novatech-authlog
{
  "description": "Parse Ubuntu auth.log lines",
  "processors": [
    { "grok": {
        "field": "message",
        "patterns": ["^%{TIMESTAMP_ISO8601:_tmp.ts} %{HOSTNAME:host.name} %{DATA:process.name}(?:\\[%{NUMBER:process.pid:long}\\])?: %{GREEDYDATA:_tmp.msg}$"]
    }},
    { "grok": {
        "field": "_tmp.msg",
        "ignore_failure": true,
        "patterns": ["%{WORD:system.auth.ssh.event} %{WORD:system.auth.ssh.method} for (?:invalid user )?%{USERNAME:user.name} from %{IP:source.ip} port %{NUMBER:source.port:long}"]
    }},
    { "date":   { "field": "_tmp.ts", "formats": ["ISO8601"], "target_field": "@timestamp" } },
    { "set":    { "if": "ctx.system?.auth?.ssh?.event == 'Failed'", "field": "event.outcome", "value": "failure" } },
    { "set":    { "if": "ctx.system?.auth?.ssh?.event == 'Accepted'", "field": "event.outcome", "value": "success" } },
    { "remove": { "field": "_tmp" } }
  ],
  "on_failure": [ { "set": { "field": "error.message", "value": "{{ _ingest.on_failure_message }}" } } ]
}
```

**Test it before using it** with `_simulate`:

```json
POST _ingest/pipeline/novatech-authlog/_simulate
{ "docs": [ { "_source": { "message":
  "2026-03-11T02:24:51.816000+00:00 web-prod-01 sshd[4388]: Accepted password for deploy from 198.51.100.77 port 53321 ssh2" } } ] }
```

Result (`_source` part):

```json
{ "@timestamp": "2026-03-11T02:24:51.816Z",
  "host": { "name": "web-prod-01" },
  "process": { "name": "sshd", "pid": 4388 },
  "system": { "auth": { "ssh": { "event": "Accepted", "method": "password" } } },
  "user": { "name": "deploy" },
  "source": { "ip": "198.51.100.77", "port": 53321 },
  "event": { "outcome": "success" },
  "message": "2026-03-11T02:24:51.816000+00:00 web-prod-01 sshd[4388]: Accepted password for deploy ..." }
```

Use it by setting `?pipeline=novatech-authlog` on `_bulk`, or as the index's `index.default_pipeline` setting.

**Common processors:**

| Processor | Does | Splunk equivalent |
|-----------|------|-------------------|
| `grok` | Regex with named patterns (`%{IP:source.ip}`) | `EXTRACT`/`rex` |
| `dissect` | Split by fixed delimiters (faster than grok) | `DELIMS` |
| `kv` | key=value pairs | `KV_MODE=auto` |
| `csv` | CSV columns | `INDEXED_EXTRACTIONS=csv` |
| `json` | Parse a JSON string | `KV_MODE=json`/`spath` |
| `date` | Set `@timestamp` | `TIME_FORMAT` |
| `rename`, `set`, `remove`, `convert`, `lowercase` | Field management | `FIELDALIAS`, `EVAL-` |
| `geoip`, `user_agent` | Enrichment | `iplocation` |
| `enrich` | Join with an enrich index | automatic lookup |
| `script` (Painless) | Custom logic | `EVAL-` |
| `drop` | Discard the document | nullQueue |

**Grok vs dissect:** `dissect` (`%{ts} %{host} %{prog}: %{msg}`) does no regex, so it is faster, but it only works when the delimiters are fixed. Grok handles variable formats.

**Runtime fields: Elastic's schema-on-read.** In Kibana: **Data view → Add field**. For example, add a `long` field `dns_query_length` to the `novatech-dns` data view:

```painless
if (doc['dns.question.name'].size() > 0) {
  emit(doc['dns.question.name'].value.length());
}
```

It is computed at query time. No reindex is needed, but it is slower than an indexed field. You can also define them in ES|QL with `EVAL` (Chapter 7).

### Sentinel: DCR transformations and parser functions

**Option 1: transform at ingest (DCR transformation).** A KQL query where the input table is always called `source`:

```kql
// keep only interesting Windows events and drop a noisy column (saves cost)
source
| where EventID in (4624, 4625, 4648, 4672, 4688, 4698, 4720, 4728, 1102)
| project-away TokenElevationType
```

```kql
// parse a custom nginx text log into columns at ingest
source
| parse RawData with ClientIP " - - [" * "] \"" Method " " Uri " " * "\" " Status:int " " Bytes:long " \"" * "\" \"" UserAgent "\""
```

Transformations support a **subset** of KQL (`where`, `extend`, `project`, `parse`, `extract`, `iff`, `case` ...). They run once per record at ingest, so they **cannot** use `summarize`, `join`, or other tables.

**Option 2: parse at query time with a saved function (schema-on-read).** This is very common for `Syslog` and custom `_CL` tables. Write the parser once and save it as a **function**:

```kql
// Save as function "NginxAccess" (Sentinel: Logs → Save → Save as function; ADX: see below)
Nginx_CL
| parse RawData with ClientIP:string " - - [" TimeLocal:string "] \"" Method:string " " Uri:string " "
        Protocol:string "\" " Status:int " " Bytes:long " \"" Referer:string "\" \"" UserAgent:string "\""
| extend UriPath = tostring(split(Uri, "?")[0]), UriQuery = tostring(split(Uri, "?")[1])
| project TimeGenerated, Computer, ClientIP, Method, Uri, UriPath, UriQuery, Status, Bytes, Referer, UserAgent
```

In the ADX lab, create it with a control command:

```kql
.create-or-alter function with (folder="Parsers") NginxAccess() {
    Nginx_CL
    | parse RawData with ClientIP:string " - - [" TimeLocal:string "] \"" Method:string " " Uri:string " "
            Protocol:string "\" " Status:int " " Bytes:long " \"" Referer:string "\" \"" UserAgent:string "\""
    | extend UriPath = tostring(split(Uri, "?")[0]), UriQuery = tostring(split(Uri, "?")[1])
    | project TimeGenerated, Computer, ClientIP, Method, Uri, UriPath, UriQuery, Status, Bytes, Referer, UserAgent
}
```

Then `NginxAccess | take 5` works like a table. Create a second one for SSH:

```kql
.create-or-alter function with (folder="Parsers") SshAuth() {
    Syslog
    | where ProcessName == "sshd"
    | extend SshResult = extract(@"^(Failed|Accepted|Invalid)", 1, SyslogMessage),
             AuthMethod = extract(@"(password|publickey) for", 1, SyslogMessage),
             User = extract(@"(?:for|user) (?:invalid user )?(\S+) from", 1, SyslogMessage),
             SrcIP = extract(@"from (\d+\.\d+\.\d+\.\d+)", 1, SyslogMessage),
             SrcPort = toint(extract(@"port (\d+)", 1, SyslogMessage))
    | where isnotempty(SshResult)
    | project TimeGenerated, Computer, SshResult, AuthMethod, User, SrcIP, SrcPort, SyslogMessage
}
```

We use `NginxAccess` and `SshAuth` throughout the guide. **Create both now** in your ADX database (or Sentinel workspace).

**ASIM** works the same way at scale. Microsoft ships parser functions such as `_Im_Authentication` that read `SecurityEvent`, `SigninLogs`, `Syslog` and so on and output **one normalised schema**. One rule then covers every source:

```kql
_Im_Authentication(starttime=ago(1d), eventresult='Failure')
| summarize count() by SrcIpAddr, TargetUsername
```

---

## 5.4 Validate the onboarding

Always check: **count, time, host, fields, latency, duplicates.**

### Splunk

```spl
| tstats count min(_time) as first max(_time) as last where index=* by index, sourcetype, host
| convert ctime(first) ctime(last)
```

```spl
index=linux sourcetype=linux_secure
| eval lag_sec = _indextime - _time            ``` ingest latency ```
| stats count by host, ssh_result
```

| host | ssh_result | count |
|------|-----------|------:|
| db-prod-01 | Accepted | 6 |
| web-prod-01 | Accepted | 8 |
| web-prod-01 | Failed | 165 |

If `ssh_result` is empty for everything, the `EXTRACT-ssh` regex didn't apply. Check the sourcetype name and `btool`.

**Fast field checks:** `index=windows | fieldsummary | table field count distinct_count` or the **Fields sidebar** (click a field to see its top values).

### Elastic

```
GET novatech-linux/_count                                   → {"count": 525}
GET novatech-linux/_mapping/field/source.ip                → "type": "ip"
```

ES|QL check of parsing quality:

```esql
FROM novatech-linux
| STATS events = COUNT(*), with_user = COUNT(user.name), with_ip = COUNT(source.ip) BY host.name
```

| events | with_user | with_ip | host.name |
|-------:|----------:|--------:|-----------|
| 405 | 291 | 279 | web-prod-01 |
| 120 | 12 | 6 | db-prod-01 |

(`COUNT(field)` counts only documents where the field exists. CRON lines legitimately have no IP.)

Also use **Discover → field list → "Visualize"/top values**, and watch for `_grokparsefailure` / `error.message` fields.

### Sentinel / ADX

```kql
union withsource=Table SecurityEvent, Syslog, CommonSecurityLog, DnsEvents, SigninLogs
| summarize Rows = count(), First = min(TimeGenerated), Last = max(TimeGenerated) by Table
```

```kql
SshAuth
| summarize count() by Computer, SshResult
```

| Computer | SshResult | count_ |
|----------|-----------|-------:|
| db-prod-01 | Accepted | 6 |
| web-prod-01 | Accepted | 8 |
| web-prod-01 | Failed | 165 |
| web-prod-01 | Invalid | 106 |

In real Sentinel, also check **ingestion delay** and **cost**:

```kql
SecurityEvent
| extend IngestDelay = ingestion_time() - TimeGenerated
| summarize avg(IngestDelay), max(IngestDelay) by bin(TimeGenerated, 1h)

Usage                                   // billable volume per table, last 30 days
| where TimeGenerated > ago(30d) and IsBillable == true
| summarize GB = sum(Quantity) / 1024 by DataType
| order by GB desc
```

---

## 5.5 Common onboarding problems (interview favourites)

| Symptom | Likely cause | Fix (Splunk / Elastic / Sentinel) |
|---------|-------------|-----------------------------------|
| Events have the **wrong time** (in the future, or 5:30 h off) | Wrong/missing **time zone**. Syslog RFC 3164 has no year and no TZ | `TZ` in props / `timezone` option in the `date` processor / fix in the DCR or at the source |
| Events show **ingest time** instead of event time | Timestamp not recognised | `TIME_PREFIX`/`TIME_FORMAT` / `date` processor formats / set `TimeGenerated` in the DCR transform |
| **Multiline** events split (Java stack traces) or many events merged into one | Line breaking | `LINE_BREAKER`/`SHOULD_LINEMERGE` / Filebeat `multiline` / AMA custom log record delimiter |
| Fields missing | Extraction not applied / wrong sourcetype | btool, IFX / `_simulate` / test the `parse` in a query |
| **Duplicate** events | File re-read (rotated or copied), two inputs, or JSON double extraction | `crcSalt`, check inputs, `KV_MODE` / unique `_id` / DCR duplicates |
| `host` is the collector, not the real device | Syslog relay | Host override transform / `host.name` from the message / `Computer` vs `HostName` |
| Data stops arriving | Agent stopped, certs, network, licence/quota | `index=_internal` (forwarder `metrics.log`) / Fleet agent status / `Heartbeat` table and the DCR health |
| Mapping conflict (Elastic) | Same field as `keyword` in one index and `long` in another | Fix the template, reindex |
| Costs exploding (Sentinel) | Noisy table on the Analytics plan | DCR filtering, Basic/Auxiliary plan, drop columns |

### Remember it

| Task | Splunk | Elastic | Sentinel |
|------|--------|---------|----------|
| Create a container | `indexes.conf` / Settings → Indexes | Index template / data stream | Table (connector or `_CL`) |
| Label the format | sourcetype | `event.dataset` / integration | Table |
| Collect a file | `[monitor://]` in inputs.conf | Agent/Filebeat input | AMA custom text log + DCR |
| HTTP push | HEC | `_bulk` API | Logs Ingestion API (DCE + DCR) |
| Parse at ingest | `TRANSFORMS-`, `INDEXED_EXTRACTIONS` | Ingest pipeline (grok/dissect/kv/date) | DCR transformation (KQL) |
| Parse at search | `EXTRACT-`, `REPORT-`, `KV_MODE`, `rex` | Runtime fields, ES\|QL `GROK`/`DISSECT` | `parse`/`extract` + saved functions (ASIM) |
| Drop noise | nullQueue | `drop` processor | `where` in the DCR transform |
| Mask data | `SEDCMD` | `gsub`/`redact` processor | `extend`/`replace_regex` in the DCR |
| Validate | `tstats`, `fieldsummary`, btool | `_count`, `_mapping`, `_simulate` | `summarize count()`, `ingestion_time()`, `Usage` |
