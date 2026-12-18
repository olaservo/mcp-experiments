# One image for the packaging pilot: Postgres 18, MCP Toolbox for Databases, the seeded shop database's SQL,
# and skilljack-mcp with the two skills. A Hugging Face sandbox does not run an image's start command and runs as
# a user with no passwd entry, so nothing starts here. /opt/pilot/start-db.sh starts Postgres on first use.
FROM node:24-bookworm-slim AS node

FROM python:3.12-bookworm
ARG TOOLBOX_VERSION=1.18.0
ARG SKILLJACK_VERSION=0.16.0

RUN install -d /usr/share/postgresql-common/pgdg \
 && curl -fsSL -o /usr/share/postgresql-common/pgdg/apt.postgresql.org.asc https://www.postgresql.org/media/keys/ACCC4CF8.asc \
 && echo "deb [signed-by=/usr/share/postgresql-common/pgdg/apt.postgresql.org.asc] https://apt.postgresql.org/pub/repos/apt bookworm-pgdg main" > /etc/apt/sources.list.d/pgdg.list \
 && apt-get update \
 && apt-get install -y --no-install-recommends postgresql-18 libnss-wrapper util-linux \
 && rm -rf /var/lib/apt/lists/*

COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && npm install -g @skilljack/mcp@${SKILLJACK_VERSION} \
 && npm cache clean --force

RUN curl -fsSL -o /usr/local/bin/toolbox https://storage.googleapis.com/mcp-toolbox-for-databases/v${TOOLBOX_VERSION}/linux/amd64/toolbox \
 && chmod 755 /usr/local/bin/toolbox

COPY seed.sql start-db.sh toolbox-stdio.sh skills-stdio.sh /opt/pilot/
COPY skills /opt/pilot/skills
RUN chmod 755 /opt/pilot/*.sh && mkdir -p /app && chmod 1777 /app

ENV PATH=/usr/lib/postgresql/18/bin:$PATH
WORKDIR /app
