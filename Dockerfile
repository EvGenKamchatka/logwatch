FROM python:3.14-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
        openssh-client wireguard-tools iproute2 ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Корневые Минцифры для platform-api2.max.ru (Russian Trusted CA)
COPY certs/ /tmp/ministry-certs/
RUN cd /tmp/ministry-certs && for f in *.cer; do cp "$f" "/usr/local/share/ca-certificates/$(basename "$f" .cer).crt"; done \
    && update-ca-certificates && rm -rf /tmp/ministry-certs

WORKDIR /app
COPY logwatch/ /app/logwatch/
# ros-ro и его обвязка — из проекта mikrotik-tools, кладутся при деплое:
#   bin/{ros-ro,ros-askpass,ros-redact} -> ./bin/
#   сеть/known_hosts                    -> ./сеть/
COPY bin/ /app/bin/
COPY "сеть/" "/app/сеть/"
COPY docker-entrypoint.sh /app/

ENTRYPOINT ["/app/docker-entrypoint.sh"]
