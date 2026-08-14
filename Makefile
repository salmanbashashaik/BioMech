.PHONY: up down ps logs topics buckets proto lint fmt web-install web-dev clean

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
