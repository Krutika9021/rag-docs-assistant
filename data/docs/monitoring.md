# Monitoring with Prometheus and Grafana

Prometheus is a monitoring system that scrapes metrics from HTTP endpoints, usually `/metrics`, at a fixed interval and stores them as time series. Each metric has a name and labels, for example `http_requests_total{method="GET"}`. Prometheus uses a pull model, so it collects data from your services instead of waiting for them to push.

PromQL is the query language. `rate(http_requests_total[5m])` gives the per-second request rate over five minutes. Alertmanager receives alerts from Prometheus rules and routes them to email, Slack, or PagerDuty, and it groups and silences duplicate alerts.

Grafana connects to Prometheus as a data source and draws dashboards from PromQL queries. A good dashboard for a service shows the four golden signals: latency, traffic, errors, and saturation.

The three pillars of observability are metrics, logs, and traces. Metrics show that something is wrong, logs explain what happened, and traces show where time was spent across services.
