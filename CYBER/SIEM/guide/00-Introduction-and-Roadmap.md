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
