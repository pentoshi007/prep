# Chapter 7 — Selecting and Shaping Results

Raw events are noisy. Analysts **pick the columns that matter, rename them, compute new ones, sort, limit and de-duplicate**. This chapter is the "SELECT … ORDER BY … LIMIT" of SIEM languages.

| Need | SPL | ES\|QL | KQL (Kusto) | Kibana Discover |
|------|-----|-------|-------------|-----------------|
| Choose columns | `table a b c` / `fields a b` | `KEEP a, b, c` | `project a, b, c` | Add field as column |
| Remove columns | `fields - a b` | `DROP a, b` | `project-away a, b` | Remove column |
| Rename | `rename a AS b` | `RENAME a AS b` | `project-rename b = a` | Custom label (Lens) |
| Compute a field | `eval x = ...` | `EVAL x = ...` | `extend x = ...` | Runtime field |
| Sort | `sort - x` / `sort + x` | `SORT x DESC` | `sort by x desc` (`order by`) | Click column header |
| First N | `head 10` | `LIMIT 10` | `take 10` (any rows!) / `top 10 by x` | Sample size |
| Last N | `tail 10` | `SORT ... ASC \| LIMIT` | `top 10 by x asc` | — |
| Unique rows | `dedup a` | `STATS ... BY a` | `distinct a` | — |
| Latest row per group | `dedup a` (keeps newest) | `STATS MAX(@timestamp) BY a` | `summarize arg_max(TimeGenerated, *) by a` | — |
| Fill blanks | `fillnull value="-"` | `COALESCE(a, "-")` | `coalesce(a, "-")` | — |

---

## 7.1 Choose and order columns

**Question: show exactly what ran on WS-ANITA between 09:40 and 09:42 on Day 2.**

**Splunk**

```spl
index=windows sourcetype=novatech:winsec EventID=4688 host=WS-ANITA
    earliest="03/11/2026:09:40:00" latest="03/11/2026:09:42:00"
| table _time NewProcessName CommandLine ParentProcessName
| sort _time
```

* `table` keeps only these fields, **in this order**, and outputs a table.
* `fields` also selects fields but keeps the events as events, and it is faster (it runs on the indexers). Use `fields` early to cut data and `table` at the end for display.

**Elastic (ES|QL)**

```esql
FROM novatech-windows
| WHERE event.code == "4688" AND host.name == "WS-ANITA"
    AND @timestamp >= TO_DATETIME("2026-03-11T09:40:00Z") AND @timestamp < TO_DATETIME("2026-03-11T09:42:00Z")
| KEEP @timestamp, process.name, process.command_line, process.parent.name
| SORT @timestamp ASC
```

In **Discover** with Kibana KQL `event.code : "4688" and host.name : "WS-ANITA"`, click **"+" (add field as column)** on `process.name`, `process.command_line` and `process.parent.name`.

**Sentinel (KQL)**

```kql
SecurityEvent
| where TimeGenerated between (datetime(2026-03-11 09:40) .. datetime(2026-03-11 09:42))
| where EventID == 4688 and Computer == "WS-ANITA"
| project TimeGenerated, Process, CommandLine, ParentProcessName
| sort by TimeGenerated asc
```

**Result:**

| Time (UTC) | Process | CommandLine | Parent |
|-----------|---------|-------------|--------|
| 09:40:02 | cmd.exe | `cmd.exe /c` | **svchost-upd.exe** (AppData\Roaming) |
| 09:40:08 | whoami.exe | `whoami /all` | cmd.exe |
| 09:40:17 | net.exe | `net user /domain` | cmd.exe |
| 09:40:26 | net.exe | `net group "Domain Admins" /domain` | cmd.exe |
| 09:40:35 | nltest.exe | `nltest /dclist:novatech.local` | cmd.exe |
| 09:40:44 | ipconfig.exe | `ipconfig /all` | cmd.exe |
| 09:40:53 | systeminfo.exe | `systeminfo` | cmd.exe |
| 09:41:22 | OUTLOOK.EXE | `"OUTLOOK.EXE"` | explorer.exe |

Six discovery commands in 51 seconds, all children of a `cmd.exe` spawned by an executable in AppData. That is **hands-on-keyboard reconnaissance** (MITRE T1033, T1087.002, T1069.002, T1482, T1016, T1082). The Outlook launch is Anita's normal work.

---

## 7.2 Compute new fields (eval / EVAL / extend)

**Question: show the 5 largest firewall sessions, with size in MB.**

**Splunk**

```spl
index=network sourcetype=novatech:fw
| eval MB = round(bytes_out / 1024 / 1024, 1)
| sort - bytes_out
| head 5
| table _time src_ip dst_ip dst_port MB
| rename src_ip AS "Source", dst_ip AS "Destination", MB AS "Sent (MB)"
```

**Elastic (ES|QL)**

```esql
FROM novatech-firewall
| EVAL MB = ROUND(source.bytes / 1024.0 / 1024.0, 1)
| SORT source.bytes DESC
| LIMIT 5
| KEEP @timestamp, source.ip, destination.ip, destination.port, MB
| RENAME source.ip AS Source, destination.ip AS Destination
```

**Sentinel (KQL)**

```kql
CommonSecurityLog
| extend MB = round(SentBytes / 1024.0 / 1024.0, 1)
| top 5 by SentBytes desc
| project TimeGenerated, Source = SourceIP, Destination = DestinationIP, DestinationPort, ['Sent (MB)'] = MB
```

**Result:**

| Time (UTC) | Source | Destination | Port | Sent (MB) |
|-----------|--------|-------------|-----:|----------:|
| 2026-03-11 11:32:54 | 10.10.2.21 | 192.0.2.80 | 443 | 152.2 |
| 2026-03-11 11:25:54 | 10.10.2.21 | 192.0.2.80 | 443 | 152.0 |
| 2026-03-11 11:28:14 | 10.10.2.21 | 192.0.2.80 | 443 | 148.7 |
| 2026-03-11 11:22:24 | 10.10.2.21 | 192.0.2.80 | 443 | 148.6 |
| 2026-03-11 11:27:04 | 10.10.2.21 | 192.0.2.80 | 443 | 147.2 |

**Watch out for integer division.** In ES|QL and KQL, `long / long` = **integer division** (`5 / 2 = 2`). Divide by `1024.0` (a decimal) or convert with `todouble()` / `TO_DOUBLE()`. SPL always uses decimal arithmetic.

**Notes per language**

* SPL `eval` can create several fields at once: `| eval MB=bytes_out/1048576, dir=if(cidrmatch("10.0.0.0/8",dst_ip),"internal","outbound")`.
* KQL `top 5 by X` = `sort by X desc | take 5` in one step. **`take` alone returns arbitrary rows, not the first ones**. Never use `take` to mean "top".
* KQL column names with spaces or special characters need `['Sent (MB)']`. In ES|QL use backticks: `` `Sent MB` ``.
* SPL `rename` with wildcards: `rename winlog.event_data.* AS *`.

---

## 7.3 Conditional fields: if / case

**Question: label each logon type with a readable name.**

```spl
index=windows sourcetype=novatech:winsec EventID=4624
| eval logon_name = case(LogonType==2,"Interactive", LogonType==3,"Network",
                         LogonType==5,"Service", LogonType==10,"RDP", true(),"Other")
| stats count by logon_name
```

```esql
FROM novatech-windows
| WHERE event.code == "4624"
| EVAL lt = TO_INTEGER(winlog.event_data.LogonType)
| EVAL logon_name = CASE(lt == 2, "Interactive", lt == 3, "Network", lt == 5, "Service", lt == 10, "RDP", "Other")
| STATS count = COUNT(*) BY logon_name
```

```kql
SecurityEvent
| where EventID == 4624
| extend LogonName = case(LogonType == 2, "Interactive", LogonType == 3, "Network",
                          LogonType == 5, "Service", LogonType == 10, "RDP", "Other")
| summarize count() by LogonName
```

| logon_name | count |
|-----------|------:|
| Network | 166 |
| Interactive | 10 |
| Service | 2 |
| RDP | 2 |

| | Two-way if | Multi-way | Default branch |
|-|-----------|-----------|----------------|
| SPL | `if(cond, a, b)` | `case(c1,v1, c2,v2, ...)` | `true(), "Other"` (last pair) |
| ES\|QL | `CASE(cond, a, b)` | `CASE(c1, v1, c2, v2, ..., default)` | last single value |
| KQL | `iff(cond, a, b)` (also `iif`) | `case(c1, v1, c2, v2, ..., default)` | last value (required) |

> `winlog.event_data.LogonType` is stored as a **string** in Elastic (all Windows `event_data` values are strings in Winlogbeat style), so we convert it with `TO_INTEGER()`. Type conversion: SPL `tonumber()`/`tostring()`, ES|QL `TO_INTEGER()`/`TO_LONG()`/`TO_DOUBLE()`/`TO_STRING()`/`TO_IP()`/`TO_DATETIME()`, KQL `toint()`/`tolong()`/`todouble()`/`tostring()`/`todatetime()`.

---

## 7.4 De-duplicate and "latest record per group"

**Question: when and where did each account last log on?** (Useful when scoping a compromised account.)

**Splunk** (`dedup` keeps the **first event it sees** per value. Results come newest-first, so that is the latest.)

```spl
index=windows sourcetype=novatech:winsec EventID=4624
| dedup TargetUserName
| table TargetUserName _time host IpAddress
```

**Elastic (ES|QL)**: no `dedup`. Aggregate instead:

```esql
FROM novatech-windows
| WHERE event.code == "4624"
| STATS last_logon = MAX(@timestamp), hosts = VALUES(host.name) BY user.name
| SORT last_logon ASC
```

**Sentinel (KQL)**: `arg_max()` returns the **whole row** with the highest value. This is one of the most-used KQL functions:

```kql
SecurityEvent
| where EventID == 4624
| summarize arg_max(TimeGenerated, Computer, IpAddress) by TargetUserName
| sort by TimeGenerated asc
```

**Result:**

| User | Last logon (UTC) | Host | From |
|------|------------------|------|------|
| anita.sharma | 2026-03-11 10:47:05 | WIN-FS01 | 10.10.2.21 |
| admin.it | 2026-03-11 11:24:33 | WIN-DC01 | 10.10.2.22 |
| karan.mehta | 2026-03-11 12:36:30 | WIN-FS01 | 10.10.2.24 |
| priya.nair | 2026-03-11 12:40:09 | WIN-FS01 | 10.10.2.23 |
| rahul.verma | 2026-03-11 12:43:08 | WIN-DC01 | 10.10.2.22 |
| sneha.iyer | 2026-03-11 12:45:43 | WIN-FS01 | 10.10.2.25 |
| svc_backup | 2026-03-11 20:30:10 | WIN-FS01 | - |

Variations:

* `arg_max(TimeGenerated, *)` keeps every column. `arg_min()` gives the **first** row.
* SPL alternatives: `stats latest(_time) as last latest(host) as host by TargetUserName`, or `dedup TargetUserName sortby -_time`.
* ES|QL has no `arg_max`. `STATS ... BY` gives aggregates, so other columns must be aggregated too (`VALUES()`, `MAX()`). Newer versions add functions such as `TOP()`, but `MAX(@timestamp)` + `VALUES()` works everywhere.

**Unique values only**

```spl
index=windows sourcetype=novatech:winsec EventID=4688 host=WS-ANITA
| eval process = mvindex(split(NewProcessName, "\\"), -1)
| dedup process
| table process
```

```kql
SecurityEvent | where EventID == 4688 and Computer == "WS-ANITA" | distinct Process
```

```esql
FROM novatech-windows | WHERE event.code == "4688" AND host.name == "WS-ANITA"
| STATS BY process.name
```

**Result:** 17 distinct processes. EXCEL, OUTLOOK, chrome, ms-teams and notepad are normal. WINWORD, powershell, **svchost-upd.exe**, cmd, whoami, net, nltest, ipconfig, systeminfo, **rundll32**, **PsExec** and schtasks are all from the attack, and all ran only on Day 2.

---

## 7.5 Fill blanks, coalesce, and remove noise columns

**Question: one "user" column for all Windows events.** (Logon events use `TargetUserName`, other events use `SubjectUserName`.)

```spl
index=windows sourcetype=novatech:winsec
| eval actor = coalesce(TargetUserName, SubjectUserName)
| fillnull value="-" IpAddress
| fields - _raw Keywords Provider Channel
| table _time host EventID actor IpAddress
```

```esql
FROM novatech-windows
| EVAL actor = COALESCE(winlog.event_data.TargetUserName, winlog.event_data.SubjectUserName)
| EVAL ip = COALESCE(TO_STRING(source.ip), "-")
| KEEP @timestamp, host.name, event.code, actor, ip
```

```kql
SecurityEvent
| extend Actor = coalesce(TargetUserName, SubjectUserName),
         IpAddress = iff(isempty(IpAddress), "-", IpAddress)
| project-away Channel, EventSourceName
| project TimeGenerated, Computer, EventID, Actor, IpAddress
```

`coalesce()` returns the first non-empty argument. It is the same function name in all three languages.

---

## 7.6 Practice

1. The 10 most recent Sysmon network connections (EventID 3) from WS-ANITA with image, destination IP and port.
2. Add a field `direction` = `"inbound"` when the destination IP is `203.0.113.x`, otherwise `"outbound"`, then list 5 inbound sessions. (SPL `if(cidrmatch("203.0.113.0/24",dst_ip),...)`, KQL `iff(ipv4_is_in_range(...),...)`, ES|QL `CASE(CIDR_MATCH(...),...)`)
3. The first ever process creation for each workstation (use `arg_min` / `stats earliest()` / `MIN(@timestamp)`).
4. A clean table of nginx requests from `198.51.100.23` with only time, status and URI, newest first.

### Remember it

```
SPL:    ... | eval new=expr | table a b new | rename a AS A | sort - new | head 5 | dedup a
ES|QL:  ... | EVAL new = expr | KEEP a, b, new | RENAME a AS A | SORT new DESC | LIMIT 5
KQL:    ... | extend new = expr | project a, b, new | project-rename A = a | top 5 by new
KQL:    latest row per key →  summarize arg_max(TimeGenerated, *) by key
```
