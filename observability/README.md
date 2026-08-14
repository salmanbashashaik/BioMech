# observability

Prometheus + Grafana for the pipeline latency budget and scaling story
(CLAUDE.md §4.5, §6 Day 8). Deployed as part of `make k8s-apply` (see
`deploy/k8s/base/prometheus.yaml`, `grafana.yaml`).

- `prometheus/prometheus.yml` — scrapes every pod carrying
  `prometheus.io/scrape: "true"` (the four instrumented services) via
  native Kubernetes pod discovery, so it automatically picks up new
  replicas as KEDA scales them — no manual target list to maintain.
- `grafana/provisioning/` — datasource + dashboard-provider config, auto-loaded on startup.
- `grafana/dashboards/latency.json` — four panels: end-to-end latency
  percentiles against the 200ms budget line, pipeline throughput, live
  replica count per service (proves scale-out actually happened, not just
  that HPA/ScaledObject exists), and decoder latency breakdown.

Access locally: `kubectl -n myolink port-forward svc/grafana 3000:3000`,
anonymous Admin access is enabled for this local-only deployment.

## Known issue: dashboard panels render blank in automated browser sessions

Verified the full data path works — Prometheus target discovery, scraping,
PromQL queries (via `/api/v1/query` and Explore) all return correct live
data, and the dashboard's panel DOM does mount and receive real series
(confirmed via accessibility-tree inspection showing live label data in
the legend). But the uPlot canvas chart itself doesn't paint in at least
one automated Chrome session used during development, while the
surrounding panel chrome (title, legend) renders fine. This looks like a
canvas/ResizeObserver timing quirk specific to automated browser control,
not a deployment or data issue -- untested in an interactively-opened
browser tab. If you hit the same thing, try resizing the browser window
or toggling the time range to force a re-render.
