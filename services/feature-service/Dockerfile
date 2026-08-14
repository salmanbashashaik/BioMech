FROM python:3.11-slim AS base

WORKDIR /app

COPY services/feature-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Generate protobuf stubs at build time so the image's protobuf runtime
# and gencode versions are always matched (see scripts/gen_proto.sh).
COPY proto/ /tmp/proto/
RUN mkdir -p /app/myolink_pb && python -m grpc_tools.protoc \
    --proto_path=/tmp/proto \
    --python_out=/app/myolink_pb \
    /tmp/proto/*.proto \
    && touch /app/myolink_pb/__init__.py \
    && rm -rf /tmp/proto

COPY services/feature-service/src/ /app/src/

ENV PYTHONPATH=/app/src:/app:/app/myolink_pb
ENV PYTHONUNBUFFERED=1

EXPOSE 8000
CMD ["python", "-m", "feature_service.main"]
