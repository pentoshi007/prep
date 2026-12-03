# Chapter 11 — Lookups, Joins and Enrichment

An IP address alone means little. "**192.0.2.50 — known C2 server, contacted by Anita's Finance laptop AND the public web server**" means a lot. Enrichment adds **context**: threat intel, asset owner, user department, criticality. Joins **connect** different data sources.

| Need | SPL | ES\|QL | KQL (Kusto) / Sentinel |
|------|-----|-------|------------------------|
| Small reference table | Lookup (CSV / KV store) | Lookup index (`index.mode: lookup`) / enrich policy | **Watchlist** / `datatable` / `externaldata` / a table |
| Read the table | `\| inputlookup x.csv` | `FROM lookup-index` | `_GetWatchlist('x')` / table name |
| Enrich events | `\| lookup x key AS field OUTPUT cols` | `\| LOOKUP JOIN idx ON key` / `\| ENRICH policy ON key` | `\| lookup (T) on key` / `\| join kind=leftouter` |
| Write a table | `\| outputlookup x.csv` | index the results (`_bulk`) | Watchlist upload / `.set-or-append` (ADX) |
| Join two searches | `\| join type=inner key [search ...]` (limited) | `LOOKUP JOIN` (left join to a lookup index) | `\| join kind=... (T2) on key` |
| Stack results | `\| append [search ...]` / `multisearch` | `FROM a, b` | `union A, B` |
| Filter by another search | subsearch `[search ... \| fields key]` | — (two steps, or LOOKUP JOIN + WHERE) | `where key in ((T2 \| project key))` |

---

## 11.1 Look at the reference data

```spl
| inputlookup threat_intel.csv
```

```esql
FROM novatech-threatintel
```

```kql
ThreatIntel                         // Sentinel: _GetWatchlist('ThreatIntel')
```

All three return the 10 rows from Chapter 4.

**Where reference data lives**

* **Splunk:** CSV files in an app's `lookups/` folder plus a **lookup definition** in `transforms.conf` (`[threat_intel] filename = threat_intel.csv`), or the **KV store** for large or frequently updated tables. Splunk ES manages threat intel with its own framework (`threatintel` data model / `| from datamodel:...`).
* **Elastic:** a normal index used as (a) an **enrich policy** source (for `ENRICH` and the ingest `enrich` processor) or (b) a **lookup-mode index** (`index.mode: lookup`, single shard) for ES|QL `LOOKUP JOIN` (8.18/9.0+). Elastic Security stores threat intel in `logs-ti_*` indices from the **Threat Intel** integrations.
* **Sentinel:** **Watchlists** (CSV upload, up to a few MB in the UI; larger via Azure Storage) queried with `_GetWatchlist('alias')`. Each row also gets a `SearchKey` column (the key you chose at upload). **Threat-intel indicators** live in the TI tables (`ThreatIntelIndicators`, older `ThreatIntelligenceIndicator`) and are matched by the built-in **TI map** analytics rules.

---

## 11.2 Threat-intel matching: firewall traffic against IOCs

**Question: which firewall connections went to a known-bad IP?**

**Splunk**

```spl
index=network sourcetype=novatech:fw
| lookup threat_intel indicator AS dst_ip OUTPUT threat confidence
| where isnotnull(threat)
| stats count values(src_ip) AS sources BY dst_ip threat confidence action
```

`lookup <definition> <lookup_field> AS <event_field> OUTPUT <fields>`. Use `OUTPUTNEW` to avoid overwriting fields that already exist.

**Elastic: `LOOKUP JOIN`** (9.x)

```esql
FROM novatech-firewall
| EVAL indicator = TO_STRING(destination.ip)          // join keys must have the same name and type
| LOOKUP JOIN novatech-threatintel ON indicator
| WHERE threat IS NOT NULL
| STATS conns = COUNT(*), sources = VALUES(source.ip) BY indicator, threat, confidence, event.action
```

**Elastic: `ENRICH`** (older method, needs an enrich policy):

```json
PUT _enrich/policy/novatech-ti
{ "match": { "indices": "novatech-threatintel", "match_field": "indicator",
             "enrich_fields": ["indicator_type", "threat", "confidence"] } }

POST _enrich/policy/novatech-ti/_execute
```

```esql
FROM novatech-firewall
| EVAL indicator = TO_STRING(destination.ip)
| ENRICH novatech-ti ON indicator WITH threat, confidence
| WHERE threat IS NOT NULL
| STATS conns = COUNT(*) BY indicator, threat
```

(An enrich policy is a **snapshot**. Re-run `_execute` after the source index changes. `LOOKUP JOIN` always reads the current data.)

**Sentinel (KQL)**

```kql
let TI = ThreatIntel;      // Sentinel: let TI = _GetWatchlist('ThreatIntel');
CommonSecurityLog
| lookup kind=inner TI on $left.DestinationIP == $right.indicator
| summarize Conns = count(), Sources = make_set(SourceIP) by DestinationIP, threat, confidence, DeviceAction
```

**Result**

| Destination | Threat | Confidence | Action | Conns | Sources |
|-------------|--------|-----------:|--------|------:|---------|
| 192.0.2.50 | C2 server (beacon) | 90 | allow | 167 | **10.10.2.21, 10.10.3.10** |
| 192.0.2.80 | Exfiltration endpoint | 80 | allow | 12 | 10.10.2.21 |

**Important finding:** `10.10.3.10` is **web-prod-01**. The Linux server contacted the **same C2 server** (`wget http://192.0.2.50/x.sh` at 02:26). The SSH intrusion and the Windows phishing intrusion are **one campaign**. Enrichment connected two incidents that looked unrelated.

Match the **source** side too (`indicator AS src_ip` / `$left.SourceIP`). You get 198.51.100.150 (461 events: 400 denied scan + 61 RDP) and 198.51.100.77 (40 SSH sessions).

> **`lookup` vs `join` in KQL:** `lookup` is optimised for a **small dimension table on the right** (it is broadcast to every node) and defaults to `leftouter`. Use it for enrichment. Use `join` for two large fact tables.

---

## 11.3 Matching domains and hashes

**DNS against TI domains** (match on the registered domain):

```spl
index=network sourcetype=novatech:dns
| eval reg_domain = mvjoin(mvindex(split(query, "."), -2, -1), ".")
| lookup threat_intel indicator AS reg_domain OUTPUT threat
| where isnotnull(threat)
| stats count BY reg_domain threat client_ip
```

```esql
FROM novatech-dns
| EVAL indicator = dns.question.registered_domain
| LOOKUP JOIN novatech-threatintel ON indicator
| WHERE threat IS NOT NULL
| STATS queries = COUNT(*) BY indicator, threat, source.ip
```

```kql
let TI = ThreatIntel | where indicator_type == "domain";
DnsEvents
| extend RegDomain = strcat_array(array_slice(split(Name, "."), -2, -1), ".")
| join kind=inner TI on $left.RegDomain == $right.indicator
| summarize Queries = count() by RegDomain, threat, ClientIP
```

| Domain | Threat | Client | Queries |
|--------|--------|--------|--------:|
| cdn-update-svc.com | Malware download domain | 10.10.2.21 | 1 |
| cloudsync-dns.net | DNS tunnelling domain | 10.10.2.21 | 300 |

**File hashes against TI** (Sysmon `Hashes` = `SHA256=<UPPERCASE>`. TI has lowercase, so normalise case):

```spl
index=windows sourcetype=novatech:sysmon EventID=1
| rex field=Hashes "SHA256=(?<sha256>[A-F0-9]{64})"
| eval sha256 = lower(sha256)
| lookup threat_intel indicator AS sha256 OUTPUT threat
| where isnotnull(threat)
| table _time host Image threat
```

```kql
Sysmon_CL
| where EventID == 1
| extend Sha256 = tolower(extract(@"SHA256=([A-F0-9]{64})", 1, Hashes))
| join kind=inner (ThreatIntel | where indicator_type == "sha256") on $left.Sha256 == $right.indicator
| project TimeGenerated, Computer, Image, threat
```

```esql
FROM novatech-sysmon
| WHERE event.code == "1"
| EVAL indicator = process.hash.sha256
| LOOKUP JOIN novatech-threatintel ON indicator
| WHERE threat IS NOT NULL
| KEEP @timestamp, host.name, process.executable, threat
```

Result: `2026-03-11 09:13:02, WS-ANITA, C:\Users\anita.sharma\AppData\Roaming\svchost-upd.exe, Loader implant`.

---

## 11.4 Asset and identity enrichment

**Question: when `admin.it` logged on, which machine and which owner did the logon come from?**

```spl
index=windows sourcetype=novatech:winsec EventID=4624 TargetUserName="admin.it"
| lookup assets ip AS IpAddress OUTPUT host AS src_host owner AS src_owner department AS src_dept
| table _time host IpAddress src_host src_owner src_dept LogonType AuthenticationPackageName
```

```esql
FROM novatech-windows
| WHERE event.code == "4624" AND user.name == "admin.it"
| RENAME host.name AS target_host                  // keep it: the lookup index also has host.name
| EVAL host.ip = source.ip
| LOOKUP JOIN novatech-assets ON host.ip
| KEEP @timestamp, target_host, source.ip, host.name, owner, department
```

> `LOOKUP JOIN` **overwrites** fields with the same name. Our lookup index has `host.name`, so we renamed the event's own `host.name` first. Real ES|QL gotcha.

```kql
let Assets = Assets;                  // Sentinel: _GetWatchlist('Assets')
SecurityEvent
| where EventID == 4624 and TargetUserName == "admin.it"
| lookup kind=leftouter (Assets | project ip, SrcHost = host, SrcOwner = owner, SrcDept = department) on $left.IpAddress == $right.ip
| project TimeGenerated, Computer, IpAddress, SrcHost, SrcOwner, SrcDept, LogonType, AuthenticationPackageName
```

| Time (UTC) | Target | From IP | From host | Owner | Dept |
|-----------|--------|---------|-----------|-------|------|
| 03-10 04:07 → 03-11 08:57 (7 logons) | WIN-DC01 / WIN-FS01 | 10.10.2.22 | WS-RAHUL | rahul.verma | IT |
| **03-11 10:30:05** | **WIN-FS01** | **10.10.2.21** | **WS-ANITA** | **anita.sharma** | **Finance** |
| **03-11 10:41:10** | **WIN-DC01** | **10.10.2.21** | **WS-ANITA** | **anita.sharma** | **Finance** |
| 03-11 11:24:33 | WIN-DC01 | 10.10.2.22 | WS-RAHUL | rahul.verma | IT |

"IT admin account used from a **Finance** user's laptop" is a sentence a manager understands at once. That is the value of enrichment. A good detection rule: *privileged account logon from a host whose owner is not in IT*.

**Automatic lookups:** in Splunk, `props.conf` `LOOKUP-assets = assets ip AS src OUTPUT owner department` enriches every search automatically. Splunk ES's **Asset & Identity framework** does this at scale. In Elastic, an ingest `enrich` processor adds the fields at index time. In Sentinel, put the enrichment in a saved **function** or the analytics rule.

---

## 11.5 Joins

### KQL join kinds (asked in Sentinel interviews)

| `kind=` | Returns | Typical use |
|---------|---------|-------------|
| **`innerunique`** (**default!**) | Inner join, but **left keys are de-duplicated first** | Surprises people: duplicate left rows disappear |
| `inner` | All matching combinations | Most correlation queries. **Always write `kind=inner` explicitly** |
| `leftouter` | All left rows + matches (nulls if none) | Enrichment |
| `rightouter`, `fullouter` | All right / all rows | Reconciliation |
| `leftanti` | Left rows with **no** match | "Seen in A but not in B" (for example, hosts not sending logs, IOCs never seen) |
| `rightanti` | Right rows with no match | |
| `leftsemi` | Left rows **that have** a match (left columns only) | Filtering |
| `rightsemi` | Right rows that have a match | |

Tiny demo you can run in ADX (no tables needed):

```kql
let A = datatable(ip:string, host:string) ["10.0.0.1","pc1", "10.0.0.1","pc1-dup", "10.0.0.2","pc2"];
let B = datatable(ip:string, bad:bool) ["10.0.0.1", true, "10.0.0.9", true];
A | join B on ip                     // innerunique → 1 row  (pc1 only; pc1-dup dropped!)
// A | join kind=inner B on ip       // → 2 rows (pc1, pc1-dup)
// A | join kind=leftanti B on ip    // → pc2
```

**Performance rule:** put the **smaller** table on the **left** of `join` (or use `hint.strategy=broadcast` when the right side is small). Filter and `project` both sides **before** joining, and **`summarize` before join** when you can.

### Splunk `join`: and why experts avoid it

```spl
index=linux sourcetype=linux_secure ssh_result=Accepted
| join type=inner src
    [ search index=linux sourcetype=linux_secure ssh_result=Failed
      | stats count AS failures BY src
      | where failures >= 10 ]
| table _time host user src failures
```

Result: 2 rows (deploy and sysupdate from 198.51.100.77, failures = 120).

Limits: the subsearch returns at most **50,000 rows** and has a time limit (default **60 seconds**). Beyond that, results are **silently truncated**. `join` runs on the search head. **Prefer `stats` over a combined search** (Chapter 10.6) or `lookup`. Saying this in an interview is a plus.

### ES|QL

ES|QL's join is **`LOOKUP JOIN`**: a **left outer join** against a **lookup-mode index**. There is no general "join two big indices" in ES|QL, by design (it is not a relational database). For event-to-event correlation in Elastic use **EQL sequences**, **`STATS ... BY` over multiple indices** (`FROM a, b`), or **transforms**.

---

## 11.6 Subsearches / "in" filters

**Question: every firewall event to any IP that the malicious domain resolved to.**

```spl
index=network sourcetype=novatech:fw
    [ search index=network sourcetype=novatech:dns query="cdn-update-svc.com"
      | fields answer | rename answer AS dst_ip ]
| stats count BY src_ip dst_ip dst_port
```

The subsearch in `[ ]` runs **first**. Its result becomes `(dst_ip="192.0.2.50")` and is pasted into the outer search. `| format` shows what it expands to.

```kql
let BadIPs = DnsEvents | where Name == "cdn-update-svc.com" | distinct IPAddresses;
CommonSecurityLog
| where DestinationIP in (BadIPs)
| summarize count() by SourceIP, DestinationIP, DestinationPort
```

```esql
// ES|QL: run the DNS query first, then plug the answer in (or LOOKUP JOIN against a lookup index you maintain)
FROM novatech-firewall
| WHERE destination.ip == TO_IP("192.0.2.50")
| STATS count = COUNT(*) BY source.ip, destination.ip, destination.port
```

| src | dst | port | count |
|-----|-----|-----:|------:|
| 10.10.2.21 | 192.0.2.50 | 443 | 165 |
| 10.10.2.21 | 192.0.2.50 | 80 | 1 |
| 10.10.3.10 | 192.0.2.50 | 80 | 1 |

---

## 11.7 Union / append: one IOC across every log source

**Question: where does `192.0.2.50` appear anywhere?** This is the "**pivot on an IOC**" step of every investigation.

```spl
index=* "192.0.2.50"
| stats count min(_time) AS first max(_time) AS last BY index sourcetype
| convert ctime(first) ctime(last)
```

```kql
search "192.0.2.50"
| summarize Count = count(), First = min(TimeGenerated), Last = max(TimeGenerated) by $table
```

(Better for production: an explicit `union` of the tables and columns you care about. `search` scans everything.)

```kql
union
  (CommonSecurityLog | where DestinationIP == "192.0.2.50" | extend Src = "Firewall"),
  (DnsEvents         | where IPAddresses has "192.0.2.50" | extend Src = "DNS"),
  (Sysmon_CL         | where DestinationIp == "192.0.2.50" or QueryResults == "192.0.2.50" | extend Src = "Sysmon"),
  (Syslog            | where SyslogMessage has "192.0.2.50" | extend Src = "Linux")
| summarize Count = count(), First = min(TimeGenerated), Last = max(TimeGenerated) by Src
```

```
"192.0.2.50"                                       ← Kibana KQL on data view novatech-* (free-text, all fields)
```

| Source | Count | First (UTC) | Last (UTC) |
|--------|------:|-------------|------------|
| Linux (auth.log `wget`) | 1 | 03-11 02:26:10 | 03-11 02:26:10 |
| DNS (answer) | 1 | 03-11 09:12:45 | 03-11 09:12:45 |
| Sysmon (DNS query + network) | 12 | 03-11 09:12:45 | 03-11 09:24:09 |
| Firewall | 167 | 03-11 02:26:10 | 03-11 11:59:09 |

The very **first** contact with the C2 came from the **Linux** server at 02:26, seven hours before the phishing document was opened. This is the kind of insight that makes an incident report strong.

**Splunk append variants:**

* `append [search ...]`: adds rows from a subsearch (subsearch limits apply).
* `multisearch [search A] [search B]`: runs streaming searches in parallel, with no limits.
* `appendcols`: adds columns, row by row.

---

## 11.8 Writing lookups / watchlists: save your findings

**Question: save all attacker IPs into a reusable list.**

```spl
index=linux sourcetype=linux_secure ssh_result=Failed
| stats count BY src | where count >= 20
| eval reason = "ssh-bruteforce", added = strftime(now(), "%F")
| outputlookup append=true blocked_ips.csv
```

Later: `index=network [| inputlookup blocked_ips.csv | fields src | rename src AS src_ip]`.

**Sentinel:** Watchlists → **New** → upload a CSV (alias `BlockedIPs`, SearchKey `ip`), or create/update one with the API or a playbook. Use it with `_GetWatchlist('BlockedIPs')`. In ADX you can save query results to a table:

```kql
.set-or-append BlockedIPs <| SshAuth | where SshResult == "Failed" | summarize n = count() by SrcIP | where n >= 20
```

**Elastic:** index the rows (`POST novatech-blocked/_doc {...}`) or create an alert-driven list. Elastic Security also has **Value lists** (Rules → Manage value lists) used in rule **exceptions** (for example, "never alert on these scanner IPs").

---

## 11.9 Practice

1. Enrich every Windows 4688 event with the user's department from `users.csv`. Which departments ran `net.exe`?
2. Use a `leftanti` join to list assets in `Assets` that sent **no** Windows logs. *(db-prod-01 and web-prod-01 are Linux, so they appear. That is the right answer.)*
3. With a subsearch, find every Linux log line from IPs that also appear in the nginx log. *(No overlap: different attackers.)*
4. Use `union` to build a single timeline (time, source, host, summary) of everything WS-ANITA / 10.10.2.21 did between 09:12 and 09:14.

### Remember it

```
SPL    | lookup threat_intel indicator AS dst_ip OUTPUT threat       | inputlookup x.csv | outputlookup x.csv
       subsearch [search ... | fields f]  (limits!)   prefer stats over join
ES|QL  | LOOKUP JOIN lookup-index ON same_name_field   (left join; overwrites same-named fields)
       | ENRICH policy ON field WITH a, b               (policy must be executed)
KQL    | lookup kind=leftouter (T) on $left.a == $right.b        (small right table)
       | join kind=inner (T) on key   ← always say kind=; default is innerunique
       | where x in ((T | project x))   union A, B   _GetWatchlist('alias')
```
