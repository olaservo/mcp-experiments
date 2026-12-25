# The one-mechanism image with one more setting in the client: search_tools can give descriptions when it lists a server's tools.
FROM house-rules:v3
ARG FAST_AGENT=203d159d63338ac676dde9390d390c82f49c8f72
COPY fast-agent.tar.gz /tmp/
RUN python -c "import sys, tarfile; sys.exit(tarfile.open('/tmp/fast-agent.tar.gz').pax_headers.get('comment') != sys.argv[1])" "$FAST_AGENT" \
 && pip install --no-cache-dir --no-deps --force-reinstall /tmp/fast-agent.tar.gz && rm /tmp/fast-agent.tar.gz
COPY server.mjs trial.py /opt/experiment/
