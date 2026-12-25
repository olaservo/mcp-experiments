# The trial program with the catalog and the stand-in in one file. Python is here for the kit's isolation check only.
# Only the node binary is taken from the Node image, so the container has no npm or npx.
FROM node:24.23.0-slim AS node
FROM python:3.14-slim
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY trial.mjs worlds.json /opt/experiment/
RUN useradd --create-home agent && mkdir -p /work && chown agent /work && node --version
WORKDIR /work
