FROM python:3.14-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
        openssh-client wireguard-tools iproute2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY logwatch/ /app/logwatch/
# ros-ro и его обвязка — из проекта mikrotik-tools, кладутся при деплое:
#   bin/{ros-ro,ros-askpass,ros-redact} -> ./bin/
#   сеть/known_hosts                    -> ./сеть/
COPY bin/ /app/bin/
COPY "сеть/" "/app/сеть/"
COPY docker-entrypoint.sh /app/

ENTRYPOINT ["/app/docker-entrypoint.sh"]
