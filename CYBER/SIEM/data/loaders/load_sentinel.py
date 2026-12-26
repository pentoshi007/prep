#!/usr/bin/env python3
"""
OPTIONAL: send the NovaTech tables to a real Microsoft Sentinel workspace through the
Logs Ingestion API (custom DCR-based tables, e.g. SecurityEvent_CL).

Prerequisites (Chapter 5 walks through them):
  pip install azure-identity azure-monitor-ingestion
  * a Data Collection Endpoint (DCE)
  * one DCR-based custom table per file (create it in the portal from the sample JSON)
  * an app registration with role "Monitoring Metrics Publisher" on each DCR
  * env vars: AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, DCE_ENDPOINT
  * targets.json:  {"SecurityEvent": {"dcr_id": "dcr-xxxx", "stream": "Custom-SecurityEvent_CL"}, ...}

Azure Monitor only accepts TimeGenerated values from the recent past, so the script
shifts every timestamp so the newest event lands a few minutes before "now".
The order and gaps between events (and therefore every query result) stay the same.
"""
import json, os, sys
from datetime import datetime, timedelta, timezone
from azure.identity import DefaultAzureCredential
from azure.monitor.ingestion import LogsIngestionClient

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "sentinel")
targets = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "targets.json")))

def parse(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))

rows = {t: [json.loads(l) for l in open(os.path.join(SRC, f"{t}.json"))] for t in targets}
newest = max(parse(r["TimeGenerated"]) for rs in rows.values() for r in rs)
shift = datetime.now(timezone.utc) - timedelta(minutes=5) - newest
print("shifting timestamps by", shift)

client = LogsIngestionClient(endpoint=os.environ["DCE_ENDPOINT"], credential=DefaultAzureCredential())
for table, cfg in targets.items():
    batch = []
    for r in rows[table]:
        r["TimeGenerated"] = (parse(r["TimeGenerated"]) + shift).isoformat().replace("+00:00", "Z")
        batch.append(r)
    client.upload(rule_id=cfg["dcr_id"], stream_name=cfg["stream"], logs=batch)
    print(f"{table:20s} -> {cfg['stream']}: {len(batch)} rows")
