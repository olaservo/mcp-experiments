# The experiment's client and servers. requirements.txt is fast-agent's own lock file at the same commit, exported by uv.
# Only the node binary is taken from the Node image, so the container has no npm or npx to fetch a server with.
FROM node:24.23.0-slim AS node
FROM python:3.14-slim
ARG FAST_AGENT=a85045e46f71393dfeddf4fdd0016eabbf1b8a62
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY requirements.txt fast-agent.tar.gz /tmp/
# fast-agent.tar.gz is `git archive` of the fork, which records the commit it was made from.
RUN python -c "import sys, tarfile; sys.exit(tarfile.open('/tmp/fast-agent.tar.gz').pax_headers.get('comment') != sys.argv[1])" "$FAST_AGENT" \
 && pip install --no-cache-dir --no-deps -r /tmp/requirements.txt \
 && pip install --no-cache-dir --no-deps /tmp/fast-agent.tar.gz \
 && rm /tmp/fast-agent.tar.gz \
 && node --version
COPY server.mjs trial.py /opt/experiment/
COPY others /opt/experiment/others
RUN useradd --create-home agent && mkdir -p /work && chown agent /work
WORKDIR /work
