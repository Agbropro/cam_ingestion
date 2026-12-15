# Camera API load test

Start with [Understanding k6, Prometheus, and Grafana](MONITORING.md) if you want to see how the tools fit together.

k6 sends requests to FastAPI. Prometheus accepts k6 results and scrapes CPU and memory metrics from the existing Node Exporter on `vision`. Grafana reads Prometheus and displays the test results alongside the host metrics.

## Start monitoring on vision

```bash
docker compose -f compose.monitoring.yaml up -d
docker network connect cam-ingestion-monitoring_default cam-grafana
```

Skip the network command if `cam-grafana` is already connected. Prometheus is published only on `127.0.0.1:9090` and keeps metrics in a Docker volume for up to seven days.

## Connect the Grafana UI once

1. Open Grafana at `http://127.0.0.1:13001` through the existing SSH tunnel.
2. Go to **Connections → Data sources**. Add **Prometheus**, set its URL to `http://prometheus:9090`, then click **Save & test**. Grafana uses the Docker service name to reach Prometheus.
3. Go to **Dashboards → New → Import**. Upload [camera-api-dashboard.json](../monitoring/camera-api-dashboard.json) or paste its contents, then select the Prometheus data source.

The dashboard shows actual API request rate, API p95 request duration, and CPU and memory for the whole host. Choose **Last 15 minutes** when watching a new run.

## Run the baseline

From the project root on `vision`, with FastAPI running:

```bash
bash scripts/loadtest/run-cameras.sh
```

This schedules 10 requests per second to `GET /cameras` for 60 seconds and sends the measurements to Prometheus. It leaves streaming and admin settings alone. To run a higher rate after reviewing the baseline, use `API_RPS=50 bash scripts/loadtest/run-cameras.sh`. Set `API_BASE_URL` if FastAPI uses a different host or port.

The runner pins k6 2.4.0 because its Prometheus remote write output is deprecated. Review the output configuration before upgrading k6.
