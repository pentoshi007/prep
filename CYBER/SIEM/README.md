# SIEM for SOC Analysts: Splunk, Elastic and Microsoft Sentinel

A complete, hands-on guide for **SOC Analyst (L1/L2) interviews**. It teaches Splunk (SPL), Elastic (Kibana KQL, Lucene, EQL, ES|QL) and Microsoft Sentinel (Kusto KQL) **side by side**. Every chapter explains one idea and then shows it in all three SIEMs on **the same fabricated company dataset**, with real results.

* **Read it as one file:** [`SIEM-SOC-Analyst-Guide.pdf`](SIEM-SOC-Analyst-Guide.pdf) or [`SIEM-SOC-Analyst-Guide.md`](SIEM-SOC-Analyst-Guide.md)
* **Or chapter by chapter:** [`guide/`](guide/)

## Chapters

| # | Chapter | What you get |
|---|---------|--------------|
| 0 | [Introduction and roadmap](guide/00-Introduction-and-Roadmap.md) | How to use the guide, a 3-week plan, the attack story |
| 1 | [SOC and SIEM fundamentals](guide/01-SOC-and-SIEM-Fundamentals.md) | SOC tiers, SIEM pipeline, correlation, MITRE ATT&CK, triage |
| 2 | [Architecture](guide/02-Architecture.md) | Components and data flow of Splunk, Elastic and Sentinel, compared |
| 3 | [Lab setup from scratch](guide/03-Lab-Setup.md) | Installing all three (Docker, Elastic start-local, free Azure Data Explorer cluster / Sentinel) |
| 4 | [The NovaTech dataset](guide/04-The-NovaTech-Dataset.md) | The company, hosts, users, log formats, field maps, the attack timeline |
| 5 | [Data onboarding](guide/05-Data-Onboarding.md) | inputs/props/transforms, ingest pipelines and mappings, DCRs and tables, loading the data |
| 6 | [Search basics](guide/06-Search-Basics.md) | Filters, booleans, wildcards, CIDR, time ranges |
| 7 | [Fields and shaping](guide/07-Fields-and-Shaping.md) | table/eval/EVAL/extend, conditionals, dedup, latest record |
| 8 | [Aggregations and statistics](guide/08-Aggregations-and-Statistics.md) | stats/STATS/summarize, top/rare, timechart, percentiles, baselines |
| 9 | [Strings, regex and parsing](guide/09-Strings-Regex-Parsing.md) | rex/GROK/DISSECT/parse, URL and base64 decoding, JSON, XML, multivalue |
| 10 | [Time and sequences](guide/10-Time-and-Sequences.md) | Time functions, first seen, beaconing, sessions, EQL sequences, impossible travel |
| 11 | [Lookups, joins and enrichment](guide/11-Lookups-Joins-Enrichment.md) | Threat-intel matching, asset/user enrichment, joins, subsearches, union |
| 12 | [Visualizations and dashboards](guide/12-Visualizations-and-Dashboards.md) | Charts, Splunk dashboards, Kibana Lens, Sentinel workbooks |
| 13 | [Detection engineering and alerting](guide/13-Detection-and-Alerting.md) | Rule anatomy, 14 detections in 3 languages, Sigma, tuning, SOAR |
| 14 | [Investigation playbooks](guide/14-Investigation-Playbooks.md) | The full NovaTech incident worked end to end, unified timeline, report |
| 15 | [Performance and administration](guide/15-Performance-and-Admin.md) | Fast queries, tstats/CIM, shards/ILM, table plans and cost, health checks |
| 16 | [Interview Q&A and cheat sheets](guide/16-Interview-QA-and-Cheatsheets.md) | 160 interview questions, Rosetta-stone syntax tables, one-page cheat sheets |

## The dataset (`data/`)

NovaTech Solutions, a fictional 9-host company in Bengaluru. Day 1 (2026-03-10) is normal activity. Day 2 (2026-03-11) contains a phishing → credential theft → domain admin → exfiltration intrusion, an SSH brute-force compromise of a Linux web server, a password spray, impossible travel, web attacks, beaconing and DNS tunnelling. All IP addresses are from documentation ranges (RFC 5737), and all names are made up.

| Path | Contents |
|------|----------|
| `data/raw/` | Original-format logs: Windows Security + Sysmon (JSON), Linux `auth.log`, nginx access log, firewall (key=value), DNS (CSV), Entra ID sign-ins (JSON) |
| `data/splunk_app/novatech_lab/` | A Splunk app: `indexes.conf`, `inputs.conf`, `props.conf`, `transforms.conf`, lookups |
| `data/elastic/` | ECS-mapped `_bulk` NDJSON, index template, lookup indices |
| `data/sentinel/` | One JSON file per table (`SecurityEvent`, `Syslog`, `CommonSecurityLog`, `SigninLogs`, ...) + `adx_create_tables.kql` |
| `data/lookups/` | `threat_intel.csv`, `assets.csv`, `users.csv` |
| `data/loaders/` | `load_elastic.sh` and `load_sentinel.py` (Logs Ingestion API) |
| `data/generate_dataset.py` | Regenerates everything (deterministic seed). `python3 data/generate_dataset.py` |

Chapter 3 shows how to load the data into each SIEM.

## Rebuilding the PDF

```bash
./build/build.sh      # needs pandoc and Node.js with Playwright (Chromium)
```

This concatenates `guide/*.md` into `SIEM-SOC-Analyst-Guide.md` and renders `SIEM-SOC-Analyst-Guide.pdf`.
