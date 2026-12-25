FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends clang lld libc6-dev python3 && rm -rf /var/lib/apt/lists/*
RUN useradd -u 10001 -m runner
USER 10001
