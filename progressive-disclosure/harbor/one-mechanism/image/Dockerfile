# The house-rules image with another client: our Groups fork of fast-agent with Skills revision 2 merged in
# (chughtapan/fast-agent#4 at 87292e0), and the working group's Python prototype that it depends on.
FROM house-rules:matched
ARG FAST_AGENT=11a1ebb4061dbcf66d78a4b279df7d36615d94bc
ARG SKILLS_V2=5b235ea8a2b659dbed58623c0ad90d8060e442f9
COPY fast-agent.tar.gz mcp-skills-v2.tar.gz /tmp/
# Both are `git archive`. fast-agent's records its commit. The prototype's is of its sdk/python folder and records none.
RUN python -c "import sys, tarfile; sys.exit(tarfile.open('/tmp/fast-agent.tar.gz').pax_headers.get('comment') != sys.argv[1])" "$FAST_AGENT" \
 && pip install --no-cache-dir --no-deps --force-reinstall /tmp/fast-agent.tar.gz /tmp/mcp-skills-v2.tar.gz \
 && rm /tmp/fast-agent.tar.gz /tmp/mcp-skills-v2.tar.gz
COPY seed.sql start-db.sh server.mjs trial.py /opt/experiment/
RUN chmod 755 /opt/experiment/start-db.sh
