# The experiment's client, servers and database: fast-agent's Groups fork, Postgres 18 with the seeded shop database, and
# MCP Toolbox for Databases. requirements.txt is fast-agent's own lock file at the same commit, exported by uv.
# Only the node binary is taken from the Node image, so the container has no npm or npx to fetch a server with.
FROM node:24.23.0-slim AS node
FROM python:3.14-slim
ARG FAST_AGENT=a85045e46f71393dfeddf4fdd0016eabbf1b8a62
ARG TOOLBOX=1.18.0
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl \
 && install -d /usr/share/postgresql-common/pgdg \
 && curl -fsSL -o /usr/share/postgresql-common/pgdg/apt.postgresql.org.asc https://www.postgresql.org/media/keys/ACCC4CF8.asc \
 && . /etc/os-release \
 && echo "deb [signed-by=/usr/share/postgresql-common/pgdg/apt.postgresql.org.asc] https://apt.postgresql.org/pub/repos/apt $VERSION_CODENAME-pgdg main" > /etc/apt/sources.list.d/pgdg.list \
 && apt-get update && apt-get install -y --no-install-recommends postgresql-18 util-linux && rm -rf /var/lib/apt/lists/* \
 && curl -fsSL -o /usr/local/bin/toolbox https://storage.googleapis.com/mcp-toolbox-for-databases/v$TOOLBOX/linux/amd64/toolbox && chmod 755 /usr/local/bin/toolbox
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY requirements.txt fast-agent.tar.gz /tmp/
# fast-agent.tar.gz is `git archive` of the fork, which records the commit it was made from.
RUN python -c "import sys, tarfile; sys.exit(tarfile.open('/tmp/fast-agent.tar.gz').pax_headers.get('comment') != sys.argv[1])" "$FAST_AGENT" \
 && pip install --no-cache-dir --no-deps -r /tmp/requirements.txt \
 && pip install --no-cache-dir --no-deps /tmp/fast-agent.tar.gz \
 && rm /tmp/fast-agent.tar.gz \
 && node --version
ENV PATH=/usr/lib/postgresql/18/bin:$PATH
COPY seed.sql start-db.sh server.mjs trial.py /opt/experiment/
COPY others /opt/experiment/others
RUN useradd --create-home agent && mkdir -p /work && chown agent /work && chmod 755 /opt/experiment/start-db.sh
WORKDIR /work
