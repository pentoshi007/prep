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
