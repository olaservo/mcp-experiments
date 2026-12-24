# The experiment's client, servers and the Blood compiler. requirements.txt is fast-agent's own lock file at the same commit,
# exported by uv. Only the node binary is taken from the Node image, so there is no npm or npx to fetch a server with.
FROM node:24.23.0-slim AS node
FROM python:3.14-slim
ARG FAST_AGENT=a85045e46f71393dfeddf4fdd0016eabbf1b8a62
RUN apt-get update && apt-get install -y --no-install-recommends clang lld libc6-dev git ca-certificates && rm -rf /var/lib/apt/lists/*
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY requirements.txt fast-agent.tar.gz /tmp/
# fast-agent.tar.gz is `git archive` of the fork, which records the commit it was made from.
RUN python -c "import sys, tarfile; sys.exit(tarfile.open('/tmp/fast-agent.tar.gz').pax_headers.get('comment') != sys.argv[1])" "$FAST_AGENT" \
 && pip install --no-cache-dir --no-deps -r /tmp/requirements.txt \
 && pip install --no-cache-dir --no-deps /tmp/fast-agent.tar.gz \
 && rm /tmp/fast-agent.tar.gz \
 && node --version
# The release as published, and the packages of the repository at the same tag.
COPY blood /opt/blood
COPY pkg /src/pkg
ENV PATH=/opt/blood:$PATH
RUN useradd --create-home agent && mkdir -p /work && chown agent /work
# `blood pkg add` clones Blood's repository. Done once here, so that it works in a trial with --offline.
COPY whole-git /tmp/whole-git
RUN chmod 755 /tmp/whole-git && su agent -c 'cd /tmp && PATH=/opt/blood:$PATH && blood new warm --lib && cd warm && BLOOD_GIT=/tmp/whole-git blood pkg add csv && grep -q csv package.blood && rm -rf /tmp/warm'
COPY --chown=agent server.mjs manuals.json groups.json given.json runner.py program.py trial.py /opt/experiment/
COPY others /opt/experiment/others
COPY model-overlays /opt/experiment/model-overlays
RUN chown agent /opt/experiment
WORKDIR /work
