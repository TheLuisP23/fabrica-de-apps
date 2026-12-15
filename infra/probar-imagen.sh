#!/bin/bash
# Construye la imagen y la arranca con las mismas restricciones que en producción (gestionar.sh).
# Uso: probar-imagen.sh <carpeta de la app> <imagen> <versión>
set -euo pipefail
carpeta=$1 imagen=$2 version=$3
docker build -q --build-arg "APP_VERSION=$version" -t "$imagen" "$carpeta"
id=$(docker run -d -P --memory 256m --pids-limit 128 --cap-drop ALL --security-opt no-new-privileges \
  --read-only --tmpfs /tmp "$imagen")
trap 'docker stop "$id" >/dev/null; docker container rm -v "$id" >/dev/null' EXIT
url="http://127.0.0.1:$(docker port "$id" 8000/tcp | head -1 | sed 's/.*://')"
for _ in $(seq 30); do curl -fsS "$url/health" >/dev/null 2>&1 && break; sleep 1; done
salud=$(curl -fsS "$url/health") || { docker logs "$id"; exit 1; }
echo "$salud" | grep -q "\"version\":\"$version\"" || { echo "Versión inesperada: $salud"; exit 1; }
curl -fsS "$url/" | grep -qi '<!doctype html' || { echo "La portada no es HTML"; exit 1; }
echo "Imagen $imagen correcta: $salud"
