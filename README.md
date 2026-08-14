# MyoLink

Simulated myoelectric prosthetic hand — a digital twin closing an EMG →
intent-decoding → actuation loop under a 200 ms latency budget. See
[CLAUDE.md](./CLAUDE.md) for the full architecture, data engineering
workflow, and 10-day sprint plan.

## Quickstart (Day 1 infra)

```bash
cp .env.example .env        # local dev secrets, not committed
make up                     # Redpanda + TimescaleDB + MinIO, topics + buckets created
make topics                 # sanity check: list Kafka topics
make proto                  # sanity check: protobuf schemas compile
```

Redpanda Console: http://localhost:8090
MinIO Console: http://localhost:9001 (login: values from `.env`)

## Repository layout

See CLAUDE.md §5.4. Each `services/*` directory has its own README
describing its role and current implementation status.

## Status

Day 1 of the 10-day sprint: infra + schemas. See CLAUDE.md §6 for the
day-by-day plan and checkpoints.
