# The experiment's client and server. requirements.txt is fast-agent's own lock file at the same commit, exported by uv.
FROM python:3.14-slim
ARG FAST_AGENT=2a483a856fe40d393e1d2580d7a45e45bf901f86
COPY requirements.txt /tmp/
RUN pip install --no-cache-dir --no-deps -r /tmp/requirements.txt \
 && pip install --no-cache-dir --no-deps "https://github.com/olaservo/fast-agent/archive/${FAST_AGENT}.tar.gz"
COPY server.py trial.py /opt/experiment/
COPY data /opt/experiment/data
RUN useradd --create-home agent && mkdir -p /work && chown agent /work
WORKDIR /work
