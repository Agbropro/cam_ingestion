# Understanding k6, Prometheus, and Grafana

Suppose you want to know whether the camera list stays fast when many requests arrive. **k6 sends the requests. Prometheus saves measurements from the test and the server. Grafana draws the charts.** Each is a separate program.

| Tool | What it actually does | What you see |
|---|---|---|
| **k6** | A load generator. It runs your test script, calls `GET /cameras`, and measures each response. | A terminal summary with request rate, latency, and failures. It can also send those measurements to Prometheus. |
| **Prometheus** | A metrics database. It stores numbers with timestamps. It receives k6 results and periodically reads host metrics from Node Exporter. | Stored measurements such as total requests, request duration, and CPU usage. You can query the numbers using PromQL. |
| **Grafana** | A web app for looking at data. A dashboard is a saved set of charts, and each chart asks a data source for values. Our data source is Prometheus. | Browser charts that put API performance and server activity on the same timeline. |
| **Node Exporter** | A small program that exposes measurements from the Linux host. It was already running on `vision`. | CPU and memory data that Prometheus can collect, even when no load test is running. |

## Follow one test

```mermaid
flowchart LR
    K[k6] -->|GET /cameras| A[FastAPI]
    A -->|Camera list response| K
    K -->|Push test measurements| P[(Prometheus)]
    P -->|Scrape every 5 seconds| N[Node Exporter on vision]
    N -->|Return host measurements| P
    G[Grafana] -->|Query measurements| P
    P -->|Return chart data| G
    G -->|Display dashboard| B[Your browser]
```

1. You run `bash scripts/loadtest/run-cameras.sh` on `vision`. Docker starts k6 and feeds it the [test script](../scripts/loadtest/cameras.js). The default is 10 requests per second for 60 seconds.
2. FastAPI answers each request with the camera list. k6 measures how long the response takes and whether the request succeeds. The test only reads the camera list. Video playback is a separate workload.
3. k6 **pushes** those measurements to Prometheus. At the same time, Prometheus **pulls** CPU and memory metrics from Node Exporter every five seconds. Both sets of measurements get timestamps.
4. When you open the dashboard, Grafana asks Prometheus for the measurements in your selected time range. It plots test results and host activity together. You start the test in the terminal, while the Grafana page displays the results as they arrive.

When the test ends, k6 exits and prints its summary. Prometheus keeps the measurements for up to seven days in this setup. Host metrics continue arriving, so you can reopen Grafana later and select the time when the test ran.

## Which page to open

| Address | What it is for |
|---|---|
| `http://127.0.0.1:13001` on your laptop | Grafana through your SSH tunnel. Open **Dashboards → Camera API Load Test** after importing the dashboard. |
| `http://prometheus:9090` from the Grafana container | The Prometheus data source address. `prometheus` is the service name on their shared Docker network. Enter this in Grafana's data source settings. |
| `http://127.0.0.1:9090` on `vision` | Prometheus itself. k6 sends test metrics to `/api/v1/write` at this address. You can also use the Prometheus UI on the server for queries. |
| `http://127.0.0.1:2500/cameras` on `vision` | The FastAPI endpoint the test exercises. This is the app being measured. |

Grafana's **Snapshots** page is for saved copies of dashboards. For a running test, open the **Camera API Load Test** dashboard. See the [load-test runbook](LOAD_TEST.md) for the exact setup and run commands.

## What the graphs tell you

- **API requests per second (RPS)** shows the rate k6 actually achieved. The runner's `API_RPS` setting is the target, so compare it with the measured rate.
- **API p95 request duration** shows how long it took to complete 95% of the requests in the measured group. For example, p95 of `40 ms` means 95% completed in about 40 ms or less.
- **Host CPU and memory** show activity across all processes on `vision`. If CPU rises when API latency rises, use that timing as a clue and check which process actually used the CPU.
- **Errors and dropped iterations** are in the k6 terminal summary. Errors are requests that failed. Dropped iterations are scheduled attempts k6 could not start.

If CPU and memory appear but RPS and latency are blank, check the dashboard's time range and confirm you ran the test with the repo's runner, which sends the data to Prometheus. If every panel is blank, start with **Save & test** on Grafana's Prometheus data source.

Official references: [k6 metrics](https://grafana.com/docs/k6/latest/using-k6/metrics/), [Prometheus overview](https://prometheus.io/docs/introduction/overview/), and [Grafana Prometheus data source](https://grafana.com/docs/grafana/latest/datasources/prometheus/configure/).
