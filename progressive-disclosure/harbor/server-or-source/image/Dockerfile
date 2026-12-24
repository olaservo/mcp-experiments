# On top of the Written in Blood image: fast-agent, Blood's release and its packages. Here the compiler and the packages'
# source belong to `keeper`, and an agent reaches them only through the `blood` command in client.py.
FROM written-in-blood:local
USER root
RUN useradd --home-dir /opt/keeper/home keeper && mkdir -p /opt/keeper/home/.cache /opt/keeper/work \
 && mv /opt/blood /opt/keeper/blood && mv /home/agent/.cache/blood /opt/keeper/home/.cache/blood \
 && rm -rf /src /opt/experiment /home/agent/.cache && mkdir -p /opt/experiment/given
COPY service.py starter.c /opt/keeper/
RUN clang -O2 -o /usr/local/bin/blood-service /opt/keeper/starter.c && rm /opt/keeper/starter.c \
 && chown -R keeper:keeper /opt/keeper && chmod 700 /opt/keeper \
 && chown keeper:keeper /usr/local/bin/blood-service && chmod 6755 /usr/local/bin/blood-service
COPY client.py /usr/local/bin/blood
COPY --chown=agent server.mjs trial.py /opt/experiment/
# What the versions are given. trial.py deletes what its version does not get before the model starts.
COPY --chown=agent manuals.json groups.json /opt/experiment/given/
COPY --chown=agent docs /opt/experiment/given/docs
COPY --chown=agent blood.git /opt/experiment/given/blood.git
RUN chmod 755 /usr/local/bin/blood && chown agent /opt/experiment /opt/experiment/given
ENV PATH=/usr/local/bin:/usr/local/sbin:/usr/sbin:/usr/bin:/sbin:/bin
WORKDIR /work
