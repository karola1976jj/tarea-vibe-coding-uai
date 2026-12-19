# Despliegue · GitHub, Docker y Cloud Run

## Qué hay en el repositorio

| Pieza | Archivo | Qué hace |
|---|---|---|
| CI | `.github/workflows/ci.yml` | En cada PR: ruff (lint y formato), pytest, evaluación de recuperación RAG, gitleaks (secretos) y build de Docker con prueba de `/api/health` |
| Imagen | `Dockerfile` | Python 3.12 slim, usuario sin privilegios, modelo de embeddings descargado en el build |
| Despliegue | `scripts/deploy.sh` | Activa APIs, crea secretos en Secret Manager, da permisos y despliega en Cloud Run |

## Pasos para desplegar (una vez)

1. **Clave de Anthropic.** Entra a la consola de Anthropic, crea una API key y define un tope de gasto mensual (Settings → Limits).
2. **Redis (recomendado).** Crea una base gratuita en Upstash (upstash.com → Redis → Create database) y copia la URL que empieza con `rediss://`. Sin Redis la app funciona, pero la memoria se pierde cuando Cloud Run apaga la instancia.
3. **Cloud Shell.** Abre https://shell.cloud.google.com con tu cuenta, y ejecuta:

   ```bash
   git clone https://github.com/karola1976jj/tarea-vibe-coding-uai.git
   cd tarea-vibe-coding-uai
   bash scripts/deploy.sh
   ```

   El script te pedirá pegar la clave y la URL de Redis (no se muestran en pantalla) y las guarda en Secret Manager como `anthropic-api-key` y `redis-url`. Al final imprime la URL pública y el resultado de `/api/health`.

4. Anota la URL en el README.

Para cambiar de modelo sin tocar código: `MODELO_PRINCIPAL=claude-sonnet-5-5 bash scripts/deploy.sh`.

## Proteger `main` (en GitHub)

Settings → Branches → Add branch ruleset (o Branch protection rule) para `main`:

- Require a pull request before merging.
- Require status checks to pass: `lint-y-tests` y `docker`.
- Block force pushes.

> Nota: en cuentas personales gratuitas, GitHub solo aplica estas reglas en repositorios públicos o con GitHub Pro. Si tu repositorio es privado y la regla no se activa, la alternativa es GitHub Pro gratis con el GitHub Student Developer Pack, o declararlo en el informe y mantener la disciplina de un PR por cambio.

## Costos

- Cloud Run con `min-instances 0`: sin tráfico no cobra; el uso del curso cabe en la capa gratuita.
- Secret Manager: los primeros 6 secretos activos son gratuitos.
- Cloud Build: 120 minutos de build gratis al día.
