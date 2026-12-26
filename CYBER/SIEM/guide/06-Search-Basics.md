# Chapter 6 — Search Basics: Filtering Events

Every investigation starts the same way: **pick the data, filter it, look at it.** This chapter covers filtering in every language. The next chapters add shaping, counting, parsing and joining.

> Set the time range to **2026-03-10 00:00 → 2026-03-12 00:00 UTC** (Splunk / Kibana time picker) before running these. In ADX no time filter is needed.

---

## 6.1 The shape of a query

All the "piped" languages work the same way: **data flows left to right through commands, like a Linux pipeline** (`cat | grep | sort | uniq -c`).

```
SPL      index=windows EventID=4625        | stats count by IpAddress      | sort -count
          └──── search (filter) ─────┘       └─ transform ──────────┘      └─ order ─┘

ES|QL    FROM novatech-windows | WHERE event.code == "4625" | STATS count = COUNT(*) BY source.ip | SORT count DESC

KQL      SecurityEvent | where EventID == 4625 | summarize count() by IpAddress | sort by count_ desc
```

**Kibana KQL** and **Lucene** are not piped. They are **filters only** (the search bar). They answer "which documents?". Counting and charting are done in the UI (Discover, Lens) or in ES|QL.

| Part | SPL | ES\|QL | KQL (Kusto) | Kibana KQL |
|------|-----|-------|-------------|------------|
| Choose data | `index=... sourcetype=...` | `FROM index-pattern` | `TableName` | Data view (dropdown) |
| Filter | the first `search` (implicit) or `\| search` / `\| where` | `\| WHERE` | `\| where` | the whole query |
| Pipe | `\|` | `\|` | `\|` | — |
| Comments | ` ```comment``` ` | `// comment` | `// comment` | — |
| Case of commands | lowercase | UPPERCASE by convention (case-insensitive) | lowercase (case-sensitive!) | `and`/`or`/`not` any case |

> **KQL (Kusto) is case-sensitive for everything**: table names, column names, operators and functions. `securityevent` ≠ `SecurityEvent`, and `Where` is an error. SPL commands are case-insensitive, but **field names are case-sensitive** in SPL too (`EventID` ≠ `eventid`).

---

## 6.2 Choose the data source

**Splunk:** always start with `index=` (and ideally `sourcetype=`). That is the biggest performance win.

```spl
index=windows sourcetype=novatech:winsec
```

**Elastic:** choose a data view (Kibana KQL) or `FROM` (ES|QL). Wildcards and lists work:

```esql
FROM novatech-windows, novatech-sysmon
FROM novatech-*
```

**Sentinel:** name the table. To search several tables use `union`, or `search` across all of them (slow, for hunting only):

```kql
SecurityEvent
union SecurityEvent, Sysmon_CL
search "198.51.100.77"          // every table, every column (slow!)
```

---

## 6.3 Free-text search

**Question: find every "Failed password" SSH line.**

**Splunk** (searches the raw text; quotes make it a phrase):

```spl
index=linux "Failed password"
```

**Elastic, Kibana KQL** (`message` is a `text` field, so the phrase is matched on words):

```
message : "Failed password"
```

**Elastic, ES|QL**

```esql
FROM novatech-linux
| WHERE message LIKE "Failed password*"
| STATS failed = COUNT(*)
```

**Sentinel / KQL**

```kql
Syslog
| where SyslogMessage startswith "Failed password"
| count
```

**Result: 165 events** in all of them.

**Free text without a field name:**

* SPL `index=linux deploy` matches the word anywhere in `_raw`.
* Kibana KQL `deploy` (no field) searches all fields.
* KQL `Syslog | where * has "deploy"` or `search in (Syslog) "deploy"`.

> **KQL string operators: know `has` vs `contains`.** `has` matches a **whole term** and uses the term index, so it is **fast**. `contains` matches **any substring**, so it is slower. `"Failed password for root" has "pass"` → **false**. `contains "pass"` → **true**. Prefer `has`, `has_any`, `startswith`. Case-sensitive versions end in `_cs` (`has_cs`, `contains_cs`). All of these are **case-insensitive** by default.

---

## 6.4 Field = value

**Question: failed Windows logons (4625).**

```spl
index=windows sourcetype=novatech:winsec EventID=4625
```

```
event.code : "4625"                                    ← Kibana KQL
event.code:4625                                        ← Lucene
```

```esql
FROM novatech-windows | WHERE event.code == "4625"
```

```kql
SecurityEvent | where EventID == 4625
```

**Result: 64 events.**

Note the **types**: in ECS `event.code` is a **keyword (string)**, so ES|QL needs `"4625"` in quotes. In Sentinel, `EventID` is an **int**, so you write `4625` without quotes. SPL does not care.

---

## 6.5 Boolean logic: AND, OR, NOT

**Question: successful logons by `admin.it` that did NOT come from Rahul's workstation (10.10.2.22).** (A privileged account used from an unusual host is classic lateral movement.)

```spl
index=windows sourcetype=novatech:winsec EventID=4624 TargetUserName="admin.it" NOT IpAddress="10.10.2.22"
| table _time host TargetUserName IpAddress LogonType AuthenticationPackageName
```

```
event.code : "4624" and user.name : "admin.it" and not source.ip : "10.10.2.22"       ← Kibana KQL
```

```esql
FROM novatech-windows
| WHERE event.code == "4624" AND user.name == "admin.it" AND source.ip != TO_IP("10.10.2.22")
| KEEP @timestamp, host.name, user.name, source.ip, winlog.event_data.LogonType, winlog.event_data.AuthenticationPackageName
```

```kql
SecurityEvent
| where EventID == 4624 and TargetUserName == "admin.it" and IpAddress != "10.10.2.22"
| project TimeGenerated, Computer, TargetUserName, IpAddress, LogonType, AuthenticationPackageName
```

**Result:**

| Time (UTC) | Host | User | Source IP | LogonType | Auth |
|-----------|------|------|-----------|-----------|------|
| 2026-03-11 10:30:05 | WIN-FS01 | admin.it | **10.10.2.21** | 3 | **NTLM** |
| 2026-03-11 10:41:10 | WIN-DC01 | admin.it | **10.10.2.21** | 3 | **NTLM** |

Two red flags: the admin account came from **Anita's** workstation, and it used **NTLM** where normal admin logons use Kerberos. That points to pass-the-hash or PsExec with a typed password.

### Operator rules you must know

| | SPL | Kibana KQL | ES\|QL | KQL (Kusto) |
|-|-----|-----------|--------|-------------|
| AND | space or `AND` | `and` | `AND` | `and` |
| OR | `OR` (**must be uppercase**) | `or` | `OR` | `or` |
| NOT | `NOT` / `!=` | `not` | `NOT` / `!=` | `not()` / `!=` / `!has` / `!in` |
| Grouping | `( )` | `( )` | `( )` | `( )` |

**SPL gotcha 1: `NOT field=x` vs `field!=x`**

* `NOT IpAddress="10.10.2.22"` returns events where IpAddress is anything else **or missing**.
* `IpAddress!="10.10.2.22"` returns only events that **have** an IpAddress that is not 10.10.2.22.

**SPL gotcha 2: precedence in the search command.** `NOT` is evaluated first, then `OR`, then `AND`. So `a b OR c` means `a AND (b OR c)`. Always use brackets. In `| where`, normal rules apply (AND before OR).

**KQL gotcha:** `not` is a function: `where not(TargetUserName startswith "admin")`.

---

## 6.6 Wildcards and "starts with"

**Question: failed logons for any user name starting with "admin".**

```spl
index=windows sourcetype=novatech:winsec EventID=4625 TargetUserName=admin*
| stats count by TargetUserName
```

```
event.code : "4625" and user.name : admin*                                    ← Kibana KQL
```

```esql
FROM novatech-windows
| WHERE event.code == "4625" AND user.name LIKE "admin*"
| STATS count = COUNT(*) BY user.name
```

```kql
SecurityEvent
| where EventID == 4625 and TargetUserName startswith "admin"
| summarize count() by TargetUserName
```

| user | count |
|------|------:|
| admin | 10 |
| administrator | 10 |

**Wildcard rules**

| | Trailing `admin*` | Leading `*admin` | Single character |
|-|-------------------|------------------|------------------|
| SPL | Fast | Works but slow (avoid) | — (use `like(f,"adm_n")` in `where`) |
| Kibana KQL | Fast | Works on keyword, slow (can be disabled) | — |
| Lucene | `admin*` | `*admin` | `adm?n` |
| ES\|QL | `LIKE "admin*"` | `LIKE "*admin"` | `LIKE "adm?n"` |
| KQL | `startswith "admin"` | `endswith "admin"` | `matches regex "^adm.n$"` |

---

## 6.7 Comparison and ranges

**Question: firewall sessions that sent more than 100 MB.**

```spl
index=network sourcetype=novatech:fw bytes_out>100000000
| table _time src_ip dst_ip dst_port bytes_out
```

```
source.bytes > 100000000                                                     ← Kibana KQL
source.bytes:>100000000          or         source.bytes:[100000000 TO *]   ← Lucene
```

```esql
FROM novatech-firewall | WHERE source.bytes > 100000000
| KEEP @timestamp, source.ip, destination.ip, destination.port, source.bytes
```

```kql
CommonSecurityLog
| where SentBytes > 100000000
| project TimeGenerated, SourceIP, DestinationIP, DestinationPort, SentBytes
```

**Result: 12 sessions**, all `10.10.2.21 → 192.0.2.80:443`, about 150 MB each. This is the exfiltration.

Comparison operators are the same everywhere: `=` / `==`, `!=`, `<`, `<=`, `>`, `>=`. Range ("between"):

* SPL `bytes_out>=1000 bytes_out<=5000`
* Lucene `[1000 TO 5000]`
* KQL `between (1000 .. 5000)`
* ES|QL `source.bytes >= 1000 AND source.bytes <= 5000`

---

## 6.8 Lists: IN

**Question: show all account-management and log-clearing events (4720, 4728, 4732, 1102).**

```spl
index=windows sourcetype=novatech:winsec EventID IN (4720, 4728, 4732, 1102)
| table _time host EventID SubjectUserName TargetUserName MemberName
```

```
event.code : (4720 or 4728 or 4732 or 1102)                                  ← Kibana KQL
```

```esql
FROM novatech-windows | WHERE event.code IN ("4720", "4728", "4732", "1102")
| KEEP @timestamp, host.name, event.code, user.name, winlog.event_data.TargetUserName, winlog.event_data.MemberName
```

```kql
SecurityEvent
| where EventID in (4720, 4728, 4732, 1102)
| project TimeGenerated, Computer, EventID, SubjectUserName, TargetUserName, MemberName
```

| Time | Host | EventID | By | Target | Member |
|------|------|---------|----|--------|--------|
| 03-10 05:10:12 | WIN-DC01 | 4720 | admin.it | new.joiner | |
| 03-10 05:10:53 | WIN-DC01 | 4728 | admin.it | Finance-Users | CN=new.joiner,... |
| 03-11 10:42:30 | WIN-DC01 | 4720 | admin.it | **helpdesk.temp** | |
| 03-11 10:42:55 | WIN-DC01 | 4728 | admin.it | **Domain Admins** | CN=helpdesk.temp,... |
| 03-11 11:52:03 | WIN-FS01 | **1102** | admin.it | | |

Same actor, same event IDs, but day 1 is a normal onboarding and day 2 is an attacker making a **Domain Admin**. **Context (which group?) decides the verdict.**

KQL also has `in~` (case-insensitive), `!in`, `has_any (...)` and `has_all (...)`.

---

## 6.9 IP ranges (CIDR)

**Question: any traffic to the `192.0.2.0/24` network.**

```spl
index=network sourcetype=novatech:fw dst_ip="192.0.2.0/24"
| stats count by dst_ip, dst_port, action
```

(`search` understands CIDR directly. Inside `where` use `cidrmatch("192.0.2.0/24", dst_ip)`.)

```
destination.ip : "192.0.2.0/24"                                              ← Kibana KQL (needs ip type)
```

```esql
FROM novatech-firewall
| WHERE CIDR_MATCH(destination.ip, "192.0.2.0/24")
| STATS count = COUNT(*) BY destination.ip, destination.port, event.action
```

```kql
CommonSecurityLog
| where ipv4_is_in_range(DestinationIP, "192.0.2.0/24")
| summarize count() by DestinationIP, DestinationPort, DeviceAction
```

| dst | port | action | count |
|-----|------|--------|------:|
| 192.0.2.50 | 443 | allow | 165 |
| 192.0.2.80 | 443 | allow | 12 |
| 192.0.2.50 | 80 | allow | 2 |
| 192.0.2.66 | 4444 | deny | 5 |

**Total 184.** Useful KQL extras: `ipv4_is_private(IP)`, `ipv4_is_match()`, and `ipv6_is_match()`.

---

## 6.10 Field exists / is empty

| | Exists | Missing / empty |
|-|--------|-----------------|
| SPL | `CommandLine=*` | `NOT CommandLine=*` / `where isnull(CommandLine)` |
| Kibana KQL | `process.command_line : *` | `not process.command_line : *` |
| Lucene | `_exists_:process.command_line` | `NOT _exists_:process.command_line` |
| ES\|QL | `WHERE process.command_line IS NOT NULL` | `IS NULL` |
| KQL | `where isnotempty(CommandLine)` | `isempty()` (empty string **or** null), `isnull()` (null only) |

---

## 6.11 Case sensitivity

| | Field names | Values in a search/filter |
|-|-------------|---------------------------|
| SPL `search` | Case-sensitive | **Case-insensitive** (`TargetUserName=ADMIN.IT` matches) |
| SPL `where` | Case-sensitive | **Case-sensitive** (use `lower()` or `like()`) |
| Kibana KQL on `keyword` | Case-sensitive | **Case-sensitive** (unless the field has a normalizer) |
| Kibana KQL on `text` | | Case-insensitive (analysed) |
| ES\|QL | Case-sensitive | `==` sensitive. Use `TO_LOWER(x) == "..."` |
| KQL | Case-sensitive | `==` sensitive, **`=~` insensitive**, `has`/`contains`/`startswith` insensitive, `*_cs` sensitive |

Example: count PowerShell process creations whatever the case:

```spl
index=windows sourcetype=novatech:winsec EventID=4688 NewProcessName="*\\powershell.exe"
```

```kql
SecurityEvent | where EventID == 4688 and Process =~ "PowerShell.exe" | count      // → 6
```

```esql
FROM novatech-windows | WHERE TO_LOWER(process.name) == "powershell.exe" | STATS COUNT(*)   // → 6
```

**Result: 6.** Four are Rahul's `disk_report.ps1` (benign), one is Anita's encoded command, and one is the `Compress-Archive` on WIN-FS01.

---

## 6.12 Time ranges inside the query

| Need | SPL | Kibana | ES\|QL | KQL |
|------|-----|--------|-------|-----|
| Last 24 h | `earliest=-24h` | Time picker "Last 24 hours" | `WHERE @timestamp > NOW() - 24 hours` | `where TimeGenerated > ago(24h)` |
| Yesterday (whole day) | `earliest=-1d@d latest=@d` | "Yesterday" | `WHERE @timestamp >= DATE_TRUNC(1 day, NOW()) - 1 day AND @timestamp < DATE_TRUNC(1 day, NOW())` | `where TimeGenerated between (startofday(ago(1d)) .. startofday(now()))` |
| Absolute | `earliest="03/11/2026:00:00:00" latest="03/12/2026:00:00:00"` | Absolute tab | `WHERE @timestamp >= TO_DATETIME("2026-03-11T00:00:00Z")` | `where TimeGenerated between (datetime(2026-03-11) .. datetime(2026-03-12))` |
| Last 15 min | `earliest=-15m` | "Last 15 minutes" | `NOW() - 15 minutes` | `ago(15m)` |

Splunk's `@` **snaps** to a unit: `-1d@d` = "go back one day, then round down to midnight". `@h` = top of the hour, `@w1` = Monday.

**Example: failed logons per day.**

```kql
SecurityEvent
| where EventID == 4625
| summarize count() by Day = startofday(TimeGenerated)
```

| Day | count |
|-----|------:|
| 2026-03-10 | 63 |
| 2026-03-11 | 1 |

> Always put the **time filter first** (KQL) and set the **narrowest time range** (all SIEMs). Time is the main index in every SIEM. Filtering by time skips whole buckets, shards or partitions.

---

## 6.13 Practice

Write each in all three languages before checking:

1. All Sysmon events with EventID 10 (process access). *(Answer: 1)*
2. Firewall `deny` events to port 4444. *(Answer: 5)*
3. nginx requests with status 403. *(Splunk `index=web status=403`. Answer: 3)*
4. Entra ID sign-ins that were **not** successful. *(SPL `index=cloud ResultType!=0`, KQL `SigninLogs | where ResultType != "0"`. Answer: 28)*
5. Linux lines from `useradd` or `usermod`. *(Answer: 2)*

### Remember it

| Task | SPL | Kibana KQL | ES\|QL | KQL (Kusto) |
|------|-----|-----------|-------|-------------|
| Equals | `f=v` | `f : v` | `f == "v"` | `f == "v"` |
| Not equals | `f!=v` / `NOT f=v` | `not f : v` | `f != "v"` | `f != "v"` |
| Case-insensitive equals | (default in search) | — | `TO_LOWER(f) == "v"` | `f =~ "v"` |
| Contains word | `"word"` | `f : word` (text) | `f LIKE "*word*"` | `f has "word"` |
| Substring | `f=*sub*` | `f : *sub*` | `LIKE "*sub*"` | `contains "sub"` |
| Starts with | `f=abc*` | `f : abc*` | `LIKE "abc*"` | `startswith "abc"` |
| Regex | `\| regex f="^a.c"` | Lucene `f:/a.c/` | `RLIKE "a.c"` | `matches regex "a.c"` |
| In list | `f IN (a,b)` | `f : (a or b)` | `f IN ("a","b")` | `f in ("a","b")` |
| Range | `f>1 f<9` | `f > 1 and f < 9` | `f > 1 AND f < 9` | `f between (1 .. 9)` |
| CIDR | `f="10.0.0.0/8"` | `f : "10.0.0.0/8"` | `CIDR_MATCH(f, "10.0.0.0/8")` | `ipv4_is_in_range(f, "10.0.0.0/8")` |
| Exists | `f=*` | `f : *` | `f IS NOT NULL` | `isnotempty(f)` |
