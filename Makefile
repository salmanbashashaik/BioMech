.PHONY: up down ps logs topics buckets proto lint fmt web-install web-dev clean \
        k8s-cluster k8s-build k8s-load k8s-apply k8s-deploy k8s-ps k8s-down

## Bring up Redpanda + TimescaleDB + MinIO and run the topic/bucket init jobs.
up:
	docker compose up -d --wait redpanda timescaledb minio
	docker compose up topic-init minio-init

down:
	docker compose down

ps:
	docker compose ps

logs:
	docker compose logs -f

## List Kafka topics on the local Redpanda broker.
topics:
	docker exec myolink-redpanda rpk topic list

## List MinIO buckets.
buckets:
	docker run --rm --network myolink_default --entrypoint sh minio/mc:RELEASE.2024-10-08T09-37-26Z -c "mc alias set local http://minio:9000 myolink myolink_dev_password >/dev/null && mc ls local"

## Validate all protobuf schemas compile.
proto:
	cd proto && protoc --proto_path=. --python_out=/tmp/myolink_proto_check emg.proto features.proto intent.proto hand_state.proto control.proto
	@echo "proto OK"

lint:
	ruff check services training
	ruff format --check services training

fmt:
	ruff check --fix services training
	ruff format services training

web-install:
	cd web-ui && npm install

web-dev:
	cd web-ui && npm run dev

clean:
	docker compose down -v

KEDA_VERSION := 2.20.2

## Create the local kind cluster (idempotent) and install the KEDA operator
## CRDs/RBAC that keda-scaledobjects.yaml depends on -- without this,
## `kubectl apply -k` fails with "no matches for kind ScaledObject" on a
## fresh cluster (KEDA isn't a kind/kubeadm addon, it's a separate operator).
k8s-cluster:
	kind get clusters 2>/dev/null | grep -qx myolink || kind create cluster --name myolink
	kubectl apply --server-side -f https://github.com/kedacore/keda/releases/download/v$(KEDA_VERSION)/keda-$(KEDA_VERSION)-core.yaml
	kubectl -n keda rollout status deployment/keda-operator --timeout=120s
	kubectl -n keda rollout status deployment/keda-metrics-apiserver --timeout=120s

## Build all five app images (same Dockerfiles as Compose).
k8s-build:
	docker build -f services/signal-twin/Dockerfile -t myolink/signal-twin:dev .
	docker build -f services/feature-service/Dockerfile -t myolink/feature-service:dev .
	docker build -f services/decoder-service/Dockerfile -t myolink/decoder-service:dev .
	docker build -f services/hand-plant/Dockerfile -t myolink/hand-plant:dev .
	docker build -f services/api-gateway/Dockerfile -t myolink/api-gateway:dev .
	docker build -f training/Dockerfile -t myolink/training:dev .

## Load images into the kind cluster's containerd (not a registry push).
k8s-load:
	kind load docker-image myolink/signal-twin:dev myolink/feature-service:dev \
		myolink/decoder-service:dev myolink/hand-plant:dev myolink/api-gateway:dev \
		myolink/training:dev --name myolink

## Apply the Kustomize manifests.
k8s-apply:
	cp scripts/sql/init_timescale.sql deploy/k8s/base/timescaledb-init.sql
	cp observability/prometheus/prometheus.yml deploy/k8s/base/prometheus.yml
	cp observability/grafana/provisioning/datasource.yml deploy/k8s/base/datasource.yml
	cp observability/grafana/provisioning/dashboards.yml deploy/k8s/base/dashboards.yml
	cp observability/grafana/dashboards/latency.json deploy/k8s/base/latency.json
	kubectl apply -k deploy/k8s/base

## Full bring-up: cluster + images + load + apply.
k8s-deploy: k8s-cluster k8s-build k8s-load k8s-apply
	kubectl -n myolink get pods

k8s-ps:
	kubectl -n myolink get pods,jobs

k8s-down:
	kind delete cluster --name myolink
