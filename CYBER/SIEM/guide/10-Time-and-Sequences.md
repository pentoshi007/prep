# Chapter 10 — Time, Order and Sequences

Attacks are **stories in time**: failures *then* success, Word *then* PowerShell *then* network, a connection *every 60 seconds*, a login in Bengaluru *then* Amsterdam 53 minutes later. This chapter teaches time functions and the techniques that compare an event with the events **before** it.

---

## 10.1 Time functions cheat table

| Need | SPL | ES\|QL | KQL (Kusto) |
|------|-----|-------|-------------|
| Event time field | `_time` (epoch seconds) | `@timestamp` | `TimeGenerated` (datetime) |
| Now | `now()` | `NOW()` | `now()` |
| Relative | `relative_time(now(), "-1d@d")` | `NOW() - 1 day` | `ago(1d)`, `startofday(ago(1d))` |
| Format to text | `strftime(_time, "%Y-%m-%d %H:%M")` | `DATE_FORMAT("yyyy-MM-dd HH:mm", @timestamp)` | `format_datetime(TimeGenerated, "yyyy-MM-dd HH:mm")` |
| Parse text → time | `strptime(s, "%d/%m/%Y")` | `DATE_PARSE("dd/MM/yyyy", s)` | `todatetime(s)` |
| Hour of day | `strftime(_time, "%H")` / `date_hour` | `DATE_EXTRACT("hour_of_day", @timestamp)` | `hourofday(TimeGenerated)` |
| Day of week | `strftime(_time, "%A")` | `DATE_FORMAT("EEEE", @timestamp)` | `dayofweek(TimeGenerated)` (a timespan: 0d = Sunday) |
| Round down | `bin _time span=1h` | `DATE_TRUNC(1 hour, @timestamp)` / `BUCKET()` | `bin(TimeGenerated, 1h)` / `startofday()` |
| Difference | `_time - other` (seconds) | `DATE_DIFF("second", a, b)` | `datetime_diff("second", b, a)` or `(b - a) / 1s` |
| Add | `_time + 3600` | `@timestamp + 1 hour` | `TimeGenerated + 1h`, `datetime_add("hour", 1, t)` |
| UTC → IST | `strftime(_time + 19800, ...)` (or user TZ preference) | `@timestamp + 5 hours + 30 minutes` | `datetime_utc_to_local(TimeGenerated, "Asia/Kolkata")` |
| Epoch → time | already epoch | `TO_DATETIME(epoch_ms)` | `unixtime_seconds_todatetime(x)` |

> **Time zones:** Splunk stores `_time` as UTC epoch and **displays** it in each user's preferred time zone (Settings → Preferences). Elastic stores UTC and Kibana displays in the browser's time zone (Advanced settings `dateFormat:tz`). Sentinel stores UTC and the portal can display local time, but **KQL results are UTC**. When writing a ticket, always state the time zone.

---

## 10.2 Time-of-day filters: logins outside business hours

**Question: successful SSH logins outside 09:00–19:30 IST (03:30–14:00 UTC).**

```spl
index=linux sourcetype=linux_secure ssh_result=Accepted
| eval hour = tonumber(strftime(_time, "%H"))        ``` %H uses your display time zone; set it to UTC ```
| where hour < 3 OR hour >= 14
| eval ist = strftime(_time + 19800, "%Y-%m-%d %H:%M:%S IST")
| table _time ist host user src auth_method
```

```esql
FROM novatech-linux
| WHERE system.auth.ssh.event == "Accepted"
| EVAL hour = DATE_EXTRACT("hour_of_day", @timestamp)
| WHERE hour < 3 OR hour >= 14
| EVAL ist = DATE_FORMAT("yyyy-MM-dd HH:mm:ss", @timestamp + 5 hours + 30 minutes)
| KEEP @timestamp, ist, host.name, user.name, source.ip, system.auth.ssh.method
```

```kql
SshAuth
| where SshResult == "Accepted"
| where hourofday(TimeGenerated) < 3 or hourofday(TimeGenerated) >= 14
| extend IST = datetime_utc_to_local(TimeGenerated, "Asia/Kolkata")
| project TimeGenerated, IST, Computer, User, SrcIP, AuthMethod
```

| UTC | IST | Host | User | From | Method |
|-----|-----|------|------|------|--------|
| 2026-03-11 02:24:51 | 2026-03-11 07:54:51 | web-prod-01 | deploy | 198.51.100.77 | **password** |

One row, and three things are wrong with it: the time is unusual, the login came from the internet, and it used **password** auth where admins use public keys.

---

## 10.3 First seen: something new on a host

"New" is a strong hunting signal (the idea behind Elastic's *New Terms* rules and Splunk ES "first seen" searches).

**Question: which processes ran on a host for the first time on Day 2?**

```spl
index=windows sourcetype=novatech:winsec EventID=4688
| eval process = mvindex(split(NewProcessName, "\\"), -1)
| stats min(_time) AS first_seen BY host process
| where first_seen >= strptime("2026-03-11 00:00:00", "%Y-%m-%d %H:%M:%S")
| convert ctime(first_seen)
| sort first_seen
```

```esql
FROM novatech-windows
| WHERE event.code == "4688"
| STATS first_seen = MIN(@timestamp) BY host.name, process.name
| WHERE first_seen >= TO_DATETIME("2026-03-11T00:00:00Z")
| SORT first_seen
```

```kql
SecurityEvent
| where EventID == 4688
| summarize FirstSeen = min(TimeGenerated) by Computer, Process
| where FirstSeen >= datetime(2026-03-11)
| sort by FirstSeen asc
```

**Result: 21 host+process pairs.**

* 7 are **benign** (for example, Sneha simply didn't open Outlook on Day 1, and Karan opened Excel and Notepad for the first time).
* 14 are the attack: on WS-ANITA, WINWORD, powershell, **svchost-upd.exe**, cmd, whoami, net, nltest, ipconfig, systeminfo, **rundll32**, **PsExec** and **schtasks**. On WIN-FS01, cmd and powershell.

**Lesson:** "first seen" alone is noisy with a short baseline (here only 1 day). Real rules use **14–30 days of history** and combine it with **rarity across hosts** (how many hosts ever ran this?) and **suspicious paths/names**.

---

## 10.4 Comparing each event with the previous one: beaconing

Malware "phones home" on a timer (for example, every 60 s ± a few seconds of random **jitter**). Humans browse irregularly. So: **for each src → dst pair, measure the gaps between connections. Many connections with very regular gaps = beacon.**

**Splunk: `streamstats`** (a running calculation in event order):

```spl
index=network sourcetype=novatech:fw action=allow
| sort 0 _time
| streamstats current=f last(_time) AS prev_time BY src_ip dst_ip dst_port
| eval gap = _time - prev_time
| stats count AS conns avg(gap) AS avg_gap stdev(gap) AS std_gap BY src_ip dst_ip dst_port
| where conns >= 20
| eval jitter = round(std_gap / avg_gap, 3), avg_gap = round(avg_gap, 1), std_gap = round(std_gap, 2)
| where jitter < 0.1
| sort jitter
```

* `sort 0 _time`: oldest first (`0` = no row limit, otherwise sort stops at 10,000).
* `streamstats current=f last(_time) AS prev_time BY ...`: for each event, the time of the **previous** event of the same pair.
* `jitter` = standard deviation ÷ mean (coefficient of variation). Close to 0 = machine-like regularity.

**Sentinel: `prev()`** on serialized (sorted) rows:

```kql
CommonSecurityLog
| where DeviceAction == "allow"
| sort by SourceIP asc, DestinationIP asc, DestinationPort asc, TimeGenerated asc
| extend Gap = iff(SourceIP == prev(SourceIP) and DestinationIP == prev(DestinationIP)
                   and DestinationPort == prev(DestinationPort),
                   datetime_diff("second", TimeGenerated, prev(TimeGenerated)), long(null))
| summarize Conns = count(), AvgGap = round(avg(Gap), 1), StdGap = round(stdev(Gap), 2)
            by SourceIP, DestinationIP, DestinationPort
| where Conns >= 20
| extend Jitter = round(StdGap / AvgGap, 3)
| where Jitter < 0.1
```

`prev(col)` / `next(col)` only work on **serialized** rows. `sort`, `serialize` and `top` serialize the output.

**Elastic: ES|QL has no "previous row" function.** You can still compute the **average** gap per pair (span ÷ (count − 1)), but not the standard deviation of gaps:

```esql
FROM novatech-firewall
| WHERE event.action == "allow"
| STATS conns = COUNT(*), first = MIN(@timestamp), last = MAX(@timestamp)
        BY source.ip, destination.ip, destination.port
| WHERE conns >= 20
| EVAL avg_gap_s = ROUND(DATE_DIFF("second", first, last) * 1.0 / (conns - 1), 1)
| SORT avg_gap_s
```

For true jitter analysis in Elastic, use the **ML anomaly detection** jobs, a **transform**, or Elastic's prebuilt *Network Beaconing Identification* package. This is a known gap that is worth mentioning in interviews.

**Result (Splunk/KQL):**

| Source | Destination | Port | Conns | Avg gap (s) | Std (s) | Jitter |
|--------|-------------|-----:|------:|------------:|--------:|-------:|
| 198.51.100.77 | 203.0.113.10 | 22 | 40 | 22.0 | 0.00 | 0.000 |
| **10.10.2.21** | **192.0.2.50** | **443** | **165** | **60.0** | **2.78** | **0.046** |

* **10.10.2.21 → 192.0.2.50:443:** a classic C2 beacon. 165 connections at 60 s ± ~3 s for almost 3 hours.
* **198.51.100.77 → web:22:** perfectly regular too. That is the automated **SSH brute-force tool**. Periodicity catches any automation, so always check the direction and context.
* Normal browsing pairs (for example, 10.10.2.25 → 20.190.159.0) have jitter > 2. They are irregular, as humans are.

---

## 10.5 Grouping events into sessions: transaction / row_window_session

**Question: group failed SSH attempts into "attack sessions" per source (a new session starts after a 5-minute pause).**

```spl
index=linux sourcetype=linux_secure ssh_result=Failed
| transaction src maxpause=5m
| table src _time duration eventcount
| sort - eventcount
```

`transaction` creates one combined event per group with `duration` (seconds) and `eventcount`. Options: `maxspan`, `maxpause`, `startswith`, `endswith`.

> **Performance:** `transaction` is expensive (it runs on the search head and keeps state in memory). When you only need counts and times, `stats ... BY` is much faster: `stats count min(_time) max(_time) BY src`. Interviewers like this point.

```kql
SshAuth
| where SshResult == "Failed"
| sort by SrcIP asc, TimeGenerated asc
| extend SessionId = row_window_session(TimeGenerated, 1d, 5m, SrcIP != prev(SrcIP))
| summarize Attempts = count(), Start = min(TimeGenerated), End = max(TimeGenerated) by SrcIP, SessionId
| extend DurationMin = round((End - Start) / 1m, 1)
| sort by Attempts desc
```

`row_window_session(time, maxTotalSpan, maxGap, restartCondition)` returns the start time of each row's session.

```esql
// ES|QL: no session function. Fixed time buckets are the usual approximation:
FROM novatech-linux
| WHERE system.auth.ssh.event == "Failed"
| STATS attempts = COUNT(*), start = MIN(@timestamp), end = MAX(@timestamp) BY source.ip, window = BUCKET(@timestamp, 30 minutes)
| SORT attempts DESC
```

**Result (sessions):**

| Source | Attempts | Start (UTC) | Duration (min) |
|--------|---------:|-------------|---------------:|
| **198.51.100.77** | **120** | 03-11 02:10:07 | **14.3** |
| 198.51.100.11 | 8 | 03-10 15:37:23 | 0.5 |
| 198.51.100.180 | 6 | 03-10 18:58:37 | 0.3 |
| 198.51.100.180 | 6 | 03-11 11:46:55 | 0.4 |
| 198.51.100.45 | 7 | 03-11 20:53:05 | 0.5 |
| ... (4 more short scanner sessions) | 4–5 | | ≤ 0.3 |

---

## 10.6 A followed by B: failures then success

This is the most-asked correlation in SOC interviews: **"How would you detect a successful brute force?"**

**Splunk: the `stats` way (fast, preferred)**

```spl
index=linux sourcetype=linux_secure ssh_result=*
| stats count(eval(ssh_result="Failed")) AS failures
        count(eval(ssh_result="Accepted")) AS successes
        values(eval(if(ssh_result="Accepted", user, null()))) AS success_users
        min(eval(if(ssh_result="Accepted", _time, null()))) AS first_success BY src
| where failures >= 10 AND successes > 0
| convert ctime(first_success)
```

| src | failures | successes | success_users | first_success |
|-----|---------:|----------:|---------------|---------------|
| 198.51.100.77 | 120 | 2 | deploy, sysupdate | 03/11/2026 02:24:51 |

**Sentinel: summarise the failures, then `join` to the successes**

```kql
let Failures = SshAuth
    | where SshResult == "Failed"
    | summarize Failures = count(), LastFail = max(TimeGenerated) by SrcIP
    | where Failures >= 10;
let Successes = SshAuth
    | where SshResult == "Accepted"
    | project SuccessTime = TimeGenerated, SrcIP, User, Computer;
Failures
| join kind=inner Successes on SrcIP
| where SuccessTime between (LastFail - 1h .. LastFail + 2h)
| project SrcIP, Failures, LastFail, SuccessTime, User, Computer
```

| SrcIP | Failures | LastFail | SuccessTime | User |
|-------|---------:|----------|-------------|------|
| 198.51.100.77 | 120 | 02:24:26 | 02:24:51 | deploy |
| 198.51.100.77 | 120 | 02:24:26 | 04:02:13 | sysupdate |

(`let` names a sub-query so you can reuse it. Chapter 11 covers joins in depth.)

**Elastic: EQL sequences.** This is what EQL was built for. Open **Security → Timelines → Correlation** tab, or Dev Tools:

```eql
GET novatech-linux/_eql/search
{
  "query": """
    sequence by source.ip with maxspan=30m
      [ authentication where event.outcome == "failure" ] with runs=10
      [ authentication where event.outcome == "success" ]
  """
}
```

* `sequence by source.ip`: the events must share the same `source.ip`.
* `with maxspan=30m`: the whole sequence must fit in 30 minutes.
* `with runs=10`: the failure step must happen 10 times in a row.
* `authentication where ...`: the event category (`event.category`) plus a condition.

Result: one sequence for **198.51.100.77** (10 failures then `Accepted password for deploy` at 02:24:51). Turning this into an **EQL detection rule** is Chapter 13.

---

## 10.7 Process chains: Word → PowerShell → network

**EQL (Elastic)**: three steps on one host within 1 minute:

```eql
sequence by host.name with maxspan=1m
  [ process where process.name == "WINWORD.EXE" ]
  [ process where process.name == "powershell.exe" and process.parent.name == "WINWORD.EXE" ]
  [ network where process.name == "powershell.exe" ]
```

**KQL**: join step by step with time conditions:

```kql
let Word = Sysmon_CL | where EventID == 1 and Image endswith @"\WINWORD.EXE"
    | project Computer, WordTime = TimeGenerated;
let PS = Sysmon_CL | where EventID == 1 and Image endswith @"\powershell.exe" and ParentImage endswith @"\WINWORD.EXE"
    | project Computer, PSTime = TimeGenerated, CommandLine;
let Net = Sysmon_CL | where EventID == 3 and Image endswith @"\powershell.exe"
    | project Computer, NetTime = TimeGenerated, DestinationIp, DestinationPort;
Word
| join kind=inner PS on Computer
| where PSTime between (WordTime .. WordTime + 1m)
| join kind=inner Net on Computer
| where NetTime between (PSTime .. PSTime + 1m)
| project Computer, WordTime, PSTime, NetTime, DestinationIp, DestinationPort, CommandLine
```

**SPL**: label each step, then `transaction` (or `streamstats`):

```spl
index=windows sourcetype=novatech:sysmon (EventID=1 OR EventID=3)
| eval step = case(EventID=1 AND like(Image, "%\\WINWORD.EXE"), "1_word",
                   EventID=1 AND like(Image, "%\\powershell.exe") AND like(ParentImage, "%\\WINWORD.EXE"), "2_ps",
                   EventID=3 AND like(Image, "%\\powershell.exe"), "3_net")
| where isnotnull(step)
| transaction host maxspan=1m startswith=eval(step=="1_word") endswith=eval(step=="3_net")
| table _time host duration eventcount step DestinationIp DestinationPort
```

**Result (all three):** WS-ANITA. Word at 09:12:31 → PowerShell (`-enc`) at 09:12:44 → connection to **192.0.2.50:80** at 09:12:46. Total: 15 seconds.

---

## 10.8 Impossible travel

**Idea:** for each user's consecutive successful sign-ins, compute **distance ÷ time**. A speed faster than a plane (~900 km/h) is "impossible". The likely cause is a stolen password, session or token.

**Sentinel (KQL)**: `prev()` + `geo_distance_2points()`:

```kql
SigninLogs
| where ResultType == "0"
| extend Lat = toreal(LocationDetails.geoCoordinates.latitude),
         Lon = toreal(LocationDetails.geoCoordinates.longitude),
         City = tostring(LocationDetails.city)
| sort by UserPrincipalName asc, TimeGenerated asc
| extend PrevUser = prev(UserPrincipalName), PrevTime = prev(TimeGenerated),
         PrevLat = prev(Lat), PrevLon = prev(Lon), PrevCity = prev(City)
| where UserPrincipalName == PrevUser and City != PrevCity
| extend Km = round(geo_distance_2points(PrevLon, PrevLat, Lon, Lat) / 1000, 0),     // longitude first!
         Minutes = round((TimeGenerated - PrevTime) / 1m, 1)
| extend SpeedKmh = round(Km / (Minutes / 60.0), 0)
| where SpeedKmh > 900
| project UserPrincipalName, PrevCity, PrevTime, City, TimeGenerated, Km, Minutes, SpeedKmh, IPAddress
```

**Splunk**: `streamstats` for "previous", then the haversine formula in `eval`:

```spl
index=cloud sourcetype=novatech:signin ResultType=0
| eval lat='LocationDetails.geoCoordinates.latitude', lon='LocationDetails.geoCoordinates.longitude', city='LocationDetails.city'
| sort 0 UserPrincipalName _time
| streamstats current=f window=1 last(_time) AS prev_time last(lat) AS plat last(lon) AS plon last(city) AS pcity BY UserPrincipalName
| where isnotnull(prev_time) AND city!=pcity
| eval dlat=(lat-plat)*pi()/180, dlon=(lon-plon)*pi()/180
| eval a=pow(sin(dlat/2),2) + cos(plat*pi()/180)*cos(lat*pi()/180)*pow(sin(dlon/2),2)
| eval km=round(6371*2*atan2(sqrt(a), sqrt(1-a))), minutes=round((_time-prev_time)/60,1), kmh=round(km/(minutes/60))
| where kmh > 900
| table UserPrincipalName pcity prev_time city _time km minutes kmh
```

(Field names containing dots must be in **single quotes** inside `eval`. For data with only IPs, use `| iplocation IPAddress` to get lat/lon, city and country from Splunk's bundled GeoIP database.)

**Elastic (ES|QL)**: no previous-row function, so use "more than one country in a short window":

```esql
FROM novatech-signin
| WHERE event.outcome == "success"
| EVAL window = DATE_TRUNC(2 hours, @timestamp)
| STATS countries = COUNT_DISTINCT(source.geo.country_iso_code), cities = VALUES(source.geo.city_name) BY user.name, window
| WHERE countries > 1
```

(ES|QL also has `ST_DISTANCE()` for two points in the **same** row. Elastic's ML jobs and the Entra ID integration's prebuilt rules can also flag rare locations.)

**Result (KQL/SPL):**

| User | From | At | To | At | Km | Minutes | Speed km/h |
|------|------|----|----|----|---:|--------:|-----------:|
| anita.sharma@ | Bengaluru | 08:55:10 | **Amsterdam** | 09:48:30 | ≈7,700 | 53.3 | **≈8,660** |
| anita.sharma@ | Amsterdam | 09:52:30 | Bengaluru | 12:10:10 | ≈7,700 | 137.7 | ≈3,355 |

ES|QL result: `anita.sharma@novatech.example`, window 08:00, countries = 2, cities = [Amsterdam, Bengaluru].

Karan's Bengaluru → Mumbai hop (~845 km in 101 minutes ≈ 500 km/h) stays under the threshold. That is plausible for a flight, and the real cause here is mobile network geolocation. **VPNs and mobile carriers are the main false-positive sources** for this detection, so tune with known VPN egress IPs and a watchlist of travelling users.

---

## 10.9 Practice

1. For each workstation, show the first and last logon time per day (business-hours profile).
2. Find Windows logons (4624) between 18:00 and 03:30 UTC that are **not** by `svc_backup`.
3. Measure the time between the first discovery command (09:40:02) and the LSASS dump. *(About 25 minutes.)*
4. Write an EQL sequence: `rundll32.exe` accessing `lsass.exe` followed by file creation of `*.dmp` within 10 seconds (Sysmon 10 then 11).
5. Turn the beaconing query into "top 10 most regular pairs" without the `jitter < 0.1` filter, and explain each of the top 3.

### Remember it

```
Previous event   SPL streamstats current=f last(x) BY key   |  KQL sort + prev(x)        |  ES|QL ✗ (use ML/transforms/EQL)
Sessions         SPL transaction key maxpause=5m             |  KQL row_window_session()  |  ES|QL BUCKET windows
A then B         SPL stats + conditions / transaction        |  KQL let + join + time     |  EQL sequence by key with maxspan
Distance         SPL haversine eval / iplocation             |  KQL geo_distance_2points(lon1,lat1,lon2,lat2)
Time math        SPL _time arithmetic, relative_time, strftime  |  KQL ago(), bin(), datetime_diff()  |  ES|QL NOW(), DATE_TRUNC, DATE_DIFF
```
