#!/usr/bin/env bash
# Despliega el backend de HojaViva en Cloud Run. Pensado para correr en Cloud Shell,
# desde la raíz del repositorio:  bash scripts/deploy.sh
#
# Los secretos se guardan en Secret Manager y Cloud Run los lee por nombre.
# Nunca se escriben en archivos del repositorio.
set -euo pipefail

PROYECTO="${PROYECTO:-apphojaviva}"
REGION="${REGION:-us-central1}"
SERVICIO="${SERVICIO:-hojaviva-api}"

echo "==> Proyecto: $PROYECTO | Región: $REGION | Servicio: $SERVICIO"
gcloud config set project "$PROYECTO" >/dev/null

echo "==> Activando APIs (solo la primera vez tarda)"
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com

crear_secreto () {
  local nombre="$1" descripcion="$2" opcional="${3:-no}"
  if gcloud secrets describe "$nombre" >/dev/null 2>&1; then
    echo "    El secreto '$nombre' ya existe (para cambiarlo: gcloud secrets versions add $nombre --data-file=-)"
    return 0
  fi
  local pista=""; [[ "$opcional" == "si" ]] && pista=" (Enter vacío para omitir)"
  read -r -s -p "    Pega $descripcion y presiona Enter${pista}: " valor; echo
  if [[ -z "$valor" ]]; then
    [[ "$opcional" == "si" ]] && { echo "    Omitido."; return 1; }
    echo "    Este secreto es obligatorio."; exit 1
  fi
  printf '%s' "$valor" | gcloud secrets create "$nombre" --replication-policy=automatic --data-file=- >/dev/null
  echo "    Secreto '$nombre' creado."
}

echo "==> Secretos en Secret Manager"
crear_secreto anthropic-api-key "tu clave de la API de Anthropic"
SECRETOS="ANTHROPIC_API_KEY=anthropic-api-key:latest"
if crear_secreto redis-url "la URL de Redis (rediss://... de Upstash)" si || gcloud secrets describe redis-url >/dev/null 2>&1; then
  SECRETOS="$SECRETOS,REDIS_URL=redis-url:latest"
else
  echo "    Sin REDIS_URL: la app usará memoria local (se pierde al reiniciar)."
fi

echo "==> Permiso de lectura de secretos para la cuenta de servicio de Cloud Run"
NUMERO=$(gcloud projects describe "$PROYECTO" --format='value(projectNumber)')
CUENTA="${NUMERO}-compute@developer.gserviceaccount.com"
for s in anthropic-api-key redis-url; do
  gcloud secrets describe "$s" >/dev/null 2>&1 && gcloud secrets add-iam-policy-binding "$s" \
    --member="serviceAccount:$CUENTA" --role="roles/secretmanager.secretAccessor" >/dev/null
done

echo "==> Construyendo y desplegando (Cloud Build + Cloud Run, 5 a 10 minutos)"
gcloud run deploy "$SERVICIO" \
  --source . \
  --region "$REGION" \
  --allow-unauthenticated \
  --min-instances 0 \
  --max-instances 3 \
  --memory 1Gi \
  --cpu 1 \
  --timeout 120 \
  --set-secrets "$SECRETOS" \
  --set-env-vars "MODELO_PRINCIPAL=${MODELO_PRINCIPAL:-claude-opus-5-5},MODELO_EVALUADOR=${MODELO_EVALUADOR:-claude-haiku-5-5}"

URL=$(gcloud run services describe "$SERVICIO" --region "$REGION" --format='value(status.url)')
echo "==> Probando $URL/api/health"
curl -sf "$URL/api/health" && echo && echo "Listo. Guarda esta URL para el README: $URL"
