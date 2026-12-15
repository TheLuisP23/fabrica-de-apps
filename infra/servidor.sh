#!/bin/bash
# Primer arranque del servidor: Docker y Caddy como proxy. Las apps llegan después por SSM.
set -euxo pipefail

fallocate -l 1G /swapfile
chmod 600 /swapfile
mkswap /swapfile
swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab

dnf install -y docker jq
systemctl enable --now docker

mkdir -p /opt/fabrica/caddy/sitios
cat > /opt/fabrica/caddy/Caddyfile <<'CADDY'
:80 {
	respond "Fabrica en marcha. Cada aplicacion tiene su propia direccion."
}
import /etc/caddy/sitios/*.caddy
CADDY

docker network create fabrica
docker run -d --name caddy --restart unless-stopped --network fabrica -p 80:80 \
  -v /opt/fabrica/caddy:/etc/caddy:ro caddy:2

touch /opt/fabrica/listo
