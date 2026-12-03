#!/usr/bin/env bash
# Load the NovaTech dataset into Elasticsearch.
# Usage:  ES_URL=http://localhost:9200 ES_USER=elastic ES_PASS=<password> ./load_elastic.sh
# (with start-local: source elastic-start-local/.env ; ES_PASS=$ES_LOCAL_PASSWORD ./load_elastic.sh)
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
ES_URL="${ES_URL:-http://localhost:9200}"
AUTH="${ES_USER:-elastic}:${ES_PASS:?set ES_PASS}"
J='Content-Type: application/json'

echo "1) index template (mappings: ip, keyword, wildcard, geo_point ...)"
curl -s -u "$AUTH" -X PUT "$ES_URL/_index_template/novatech" -H "$J" -d @"$HERE/elastic/index_template.json"; echo

echo "2) lookup-mode indices for ES|QL LOOKUP JOIN (needs 8.18+/9.x)"
for idx in novatech-threatintel novatech-assets; do
  curl -s -u "$AUTH" -X PUT "$ES_URL/$idx" -H "$J" -d '{"settings":{"index.mode":"lookup"}}'; echo
done

echo "3) bulk load events + lookups"
for f in novatech_bulk.ndjson lookups_bulk.ndjson; do
  curl -s -u "$AUTH" -X POST "$ES_URL/_bulk?refresh=true" -H 'Content-Type: application/x-ndjson' \
       --data-binary @"$HERE/elastic/$f" | python3 -c 'import sys,json; r=json.load(sys.stdin); print("errors:",r["errors"],"items:",len(r["items"]))'
done

echo "4) document counts"
curl -s -u "$AUTH" "$ES_URL/_cat/indices/novatech-*?v&h=index,docs.count&s=index"
