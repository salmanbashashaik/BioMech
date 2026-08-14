FROM python:3.11-slim AS base

WORKDIR /app

COPY services/decoder-service/requirements.txt .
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

COPY services/decoder-service/src/ /app/src/

# /control/retrain reuses training/'s dataset generation + LDA fit
# in-process (CLAUDE.md sec 4.4, Day 9), which itself reuses signal-twin's
# EMG model and feature-service's windowing/Hudgins pipeline as libraries
# -- vendor all three source trees so the exact same code that runs live
# is what generates and trains on retrain, with no separate copy to drift.
COPY training/src/ /app/training_src/
COPY services/signal-twin/src/ /app/signal_twin_src/
COPY services/feature-service/src/ /app/feature_service_src/

ENV PYTHONPATH=/app/src:/app:/app/myolink_pb:/app/training_src:/app/signal_twin_src:/app/feature_service_src
ENV PYTHONUNBUFFERED=1

EXPOSE 8000 8001
CMD ["python", "-m", "decoder_service.main"]
