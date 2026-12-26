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
