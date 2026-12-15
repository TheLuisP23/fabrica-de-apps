# Cuerpo del documento SSM. Terraform antepone REGION, REPOSITORIO, DOMINIO y MAX_APPS.
# Los valores entre llaves dobles los sustituye SSM después de validarlos con allowedPattern.
set -euo pipefail
ACCION='{{ Accion }}'
APP='{{ App }}'
ETIQUETA='{{ Etiqueta }}'
SITIOS=/opt/fabrica/caddy/sitios

exec 9>/var/lock/fabrica.lock
flock -w 300 9

for _ in $(seq 60); do [ -f /opt/fabrica/listo ] && break; sleep 3; done
[ -f /opt/fabrica/listo ] || { echo "El servidor no terminó su preparación inicial" >&2; exit 1; }

contenedores() { docker ps -aq --filter "label=fabrica.app=$1"; }
recargar() { docker exec caddy caddy reload --config /etc/caddy/Caddyfile; }

if [ "$ACCION" = retirar ]; then
  [ -f "$SITIOS/$APP.caddy" ] || { echo "No existe la aplicación $APP" >&2; exit 1; }
  rm "${SITIOS:?}/${APP:?}.caddy"
  recargar
  contenedores "$APP" | xargs -r docker stop >/dev/null
  contenedores "$APP" | xargs -r docker container rm >/dev/null
  echo "Retirada $APP. Sus datos quedan en el volumen datos-$APP"
  exit 0
fi

ACTIVAS=$(find "$SITIOS" -name '*.caddy' ! -name "$APP.caddy" | wc -l)
if [ "$ACTIVAS" -ge "$MAX_APPS" ]; then
  echo "Ya hay $ACTIVAS aplicaciones (máximo $MAX_APPS). Retira una de estas:" >&2
  ls "$SITIOS" >&2
  exit 1
fi

aws ecr get-login-password --region "$REGION" \
  | docker login --username AWS --password-stdin "${REPOSITORIO%%/*}" >/dev/null
docker pull -q "$REPOSITORIO:$ETIQUETA"

# La versión nueva arranca junto a la anterior; el tráfico cambia solo si está sana.
NUEVO="app-$ETIQUETA-$(date +%s)"
ANTERIORES=$(contenedores "$APP")
docker run -d --name "$NUEVO" --label "fabrica.app=$APP" --network fabrica --restart unless-stopped \
  --memory 256m --pids-limit 128 --cap-drop ALL --security-opt no-new-privileges \
  --read-only --tmpfs /tmp --log-opt max-size=5m --log-opt max-file=2 \
  -v "datos-$APP:/datos" "$REPOSITORIO:$ETIQUETA" >/dev/null

SALUD=starting
for _ in $(seq 30); do
  SALUD=$(docker inspect "$NUEVO" | jq -r '.[0].State.Health.Status')
  [ "$SALUD" = healthy ] && break
  sleep 2
done
if [ "$SALUD" != healthy ]; then
  echo "La versión nueva no está sana; se conserva la anterior" >&2
  docker logs --tail 40 "$NUEVO" >&2
  docker stop "$NUEVO" >/dev/null
  docker container rm "$NUEVO" >/dev/null
  exit 1
fi

printf 'http://%s.%s {\n\tencode gzip\n\treverse_proxy %s:8000\n}\n' "$APP" "$DOMINIO" "$NUEVO" > "$SITIOS/$APP.caddy"
recargar
for c in $ANTERIORES; do
  docker stop "$c" >/dev/null
  docker container rm "$c" >/dev/null
done
docker image prune -af --filter "until=72h" >/dev/null
echo "Desplegada $APP ($ETIQUETA)"
