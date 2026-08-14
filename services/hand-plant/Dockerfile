FROM python:3.11-slim AS base

# Mirrors the repo's own directory layout under /app: hand_plant.postures
# resolves signal-twin's package by walking up from its own __file__
# (parents[3]), same trick as training/Dockerfile.
WORKDIR /app

COPY services/hand-plant/requirements.txt services/hand-plant/requirements.txt
RUN pip install --no-cache-dir -r services/hand-plant/requirements.txt

# Generate protobuf stubs at build time so the image's protobuf runtime
# and gencode versions are always matched (see scripts/gen_proto.sh).
COPY proto/ /tmp/proto/
RUN mkdir -p /app/myolink_pb && python -m grpc_tools.protoc \
    --proto_path=/tmp/proto \
    --python_out=/app/myolink_pb \
    /tmp/proto/*.proto \
    && touch /app/myolink_pb/__init__.py \
    && rm -rf /tmp/proto

COPY services/signal-twin/src/ services/signal-twin/src/
COPY services/hand-plant/src/ services/hand-plant/src/

ENV PYTHONPATH=/app/services/hand-plant/src:/app:/app/myolink_pb
ENV PYTHONUNBUFFERED=1

EXPOSE 8000
CMD ["python", "-m", "hand_plant.main"]
