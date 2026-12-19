FROM python:3.14-slim

RUN apt-get update && apt-get install -y --no-install-recommends openssh-client \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY logwatch/ /app/logwatch/
# ros-ro и его askpass — из комплекта знаний, кладутся при деплое:
#   projects/mikrotik-tools/bin/{ros-ro,ros-askpass,ros-redact} -> /app/bin/
#   projects/mikrotik-tools/сеть/{known_hosts}                 -> /app/сеть/
COPY bin/ /app/bin/
COPY "сеть/" "/app/сеть/"

CMD ["python", "-m", "logwatch", "--routers", "/config/устройства.ini", "--secrets", "/run/secrets.env", "--state", "/state/state.json", "--ros-ro", "/app/bin/ros-ro"]
