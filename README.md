<p align="center">
  <a href="assets/bot.png"><img src="assets/bot.png" alt="Avatar oficial de Recuérdame Bot para Telegram" width="220"></a><br>
  <em>Avatar del bot: puedes descargarlo y usarlo en @BotFather.</em>
</p>

# 🤖 Recuérdame Bot

<p align="center">
  <strong>Tu asistente personal de recordatorios en Telegram.</strong><br>
  Fechas naturales, recurrencias, notas y alertas para tu NAS o tu vida personal, en un bot ligero con Docker.
</p>

<p align="center">
  <img alt="Versión" src="https://img.shields.io/badge/versi%C3%B3n-1.1.2-2878d0?style=for-the-badge">
  <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-3776ab?style=for-the-badge&logo=python&logoColor=white">
  <img alt="Docker Compose" src="https://img.shields.io/badge/Docker-Compose-2496ed?style=for-the-badge&logo=docker&logoColor=white">
  <a href="https://hub.docker.com/r/valkm/recuerdame_bot"><img alt="Docker Hub" src="https://img.shields.io/docker/pulls/valkm/recuerdame_bot?style=for-the-badge&logo=docker&logoColor=white"></a>
  <a href="LICENSE"><img alt="Licencia MIT" src="https://img.shields.io/badge/licencia-MIT-2ea44f?style=for-the-badge"></a>
</p>

<p align="center">
  <img src="assets/readme-demo.svg" alt="Vista ilustrativa del menú y los recordatorios de Recuérdame Bot" width="900">
</p>
La imagen es una **maqueta ilustrativa**: muestra ejemplos inventados, no datos ni capturas de conversaciones reales.

## 📱 Demostración Visual

### Menú Principal y Estado
Interfaz interactiva con botones de navegación y control de estado del bot.

<p align="center">
  <img src="assets/ejemplo_botones.png" alt="Menú Principal Recuérdame Bot" width="600"/>
</p>

### Panel de Ayuda y Comandos
Listado completo de comandos soportados para la gestión de notas, etiquetas y recurrencias.

<p align="center">
  <img src="assets/ejemplo_comandos.png" alt="Comandos de Recuérdame Bot" width="600"/>
</p>

### Creación de Recordatorios con Enlaces
El bot procesa metadatos automáticamente al compartir URLs (como libros o lanzamientos) y confirma el registro con éxito.

<p align="center">
  <img src="assets/ejemplo_link.png" alt="Creación de recordatorio con enlace" width="600"/>
</p>

## ✨ Qué puedes hacer

| 📝 Recordatorios | 🔁 Recurrencias | 🏷️ Organización |
| --- | --- | --- |
| Escribe «recuérdame comprar leche mañana a las 18:30». | Diarias, semanales o mensuales; puedes pausar o cambiar la frecuencia. | Añade etiquetas, notas y enlaces a cada tarea. |

| 🔔 Seguimiento | 🔗 Enlaces | 📊 Historial |
| --- | --- | --- |
| Repite avisos sin respuesta con límites configurables. | Comparte URL y consulta la información disponible del lanzamiento. | Revisa acciones recientes y estadísticas de actividad. |

## 🚀 Inicio rápido

```bash
git clone https://github.com/AntonioM-D/recuerdame_bot.git
cd recuerdame_bot

# Sustituye credenciales de ejemplo directamente en docker-compose.yml.
mkdir -p data
docker compose pull
docker compose up -d
```

La imagen `valkm/recuerdame_bot` está publicada en [Docker Hub](https://hub.docker.com/r/valkm/recuerdame_bot) para `linux/amd64` y `ARM64`

### Ejemplo Compose usando directamente Docker Hub

Si quieres crear tu propio `docker-compose.yml` sin clonar el repositorio, puedes partir de este ejemplo. Sustituye los valores de ejemplo por los tuyos antes de arrancar: 
**Importante** <ins>recuerdame</ins>, en el compose, **va sin tilde**, para evitar que dé errores el contenedor. 

```yaml
services:
  mibot:
    image: valkm/recuerdame_bot:latest
    container_name: recuerdame_bot
    restart: unless-stopped
    init: true
    environment:
      BOT_TOKEN: "PEGA_AQUI_EL_TOKEN_DE_BOTFATHER"
      ALLOWED_USER_IDS: "123456789"
      ALERT_API_TOKEN: "CAMBIA_ESTO_POR_UN_SECRETO_LARGO_Y_ALEATORIO"
      TZ: Europe/Madrid
    volumes:
      - ./data:/app/data
    ports:
      - "8787:8080"
    healthcheck:
      test:
        - CMD
        - python
        - -c
        - "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=10)"
      interval: 1m
      timeout: 15s
      retries: 3
      start_period: 60s
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    networks:
      - mibot-net
    logging:
      driver: json-file
      options:
        max-size: "10m"
        max-file: "3"

networks:
  mibot-net:

```

El puerto **8787** queda accesible desde la red local del NAS. La API requiere `ALERT_API_TOKEN`; no configures un reenvío de este puerto desde Internet. Desde esa carpeta, arranca el bot con:

```bash
mkdir -p data
docker compose pull
docker compose up -d
```

Para fijar una versión, cambia `latest` por la etiqueta deseada, por ejemplo `valkm/recuerdame_bot:1.1.1`.

Abre el bot en Telegram y envía `/menu`. La guía de instalación completa y la configuración de Synology están más abajo.

**Versión documentada:** v1.1.2 · Consulta el [historial de cambios](CHANGELOG.md).

## Funciones

- Crear recordatorios escribiendo en lenguaje natural (Recuérdame comprar leche.... o con `/recordar`.
- Repeticiones diarias, semanales y mensuales, con opciones para pausar, reactivar y cambiar la frecuencia.
- Botones para completar, posponer, editar o cancelar un recordatorio; las repeticiones de avisos sin respuesta se pueden configurar.
- Edición de recordatorios desde el propio aviso (**✏️ Editar**) o con `/editar ID`: cambia descripción, fecha y hora conservando identificador, etiquetas, nota y periodicidad.
- Posibilidad de cancelar varios eventos de una vez, con el comando `/cancelar` seguido de la ID, Ej, `/cancelar` 21,22,23
- Notas, etiquetas y enlaces asociados a recordatorios.
- Detección de información de lanzamientos al enviar algunas URL compatibles. La fecha extraída depende del contenido y los metadatos públicos de cada sitio; conviene confirmarla antes de crear el recordatorio.
- Menú interactivo en Telegram mediante `/menu` y menú de comandos nativo.
- Historial y resumen de actividad.
- API HTTP local para enviar alertas desde scripts y otros contenedores.
- Aviso a los usuarios autorizados cuando el bot arranca, con versión y hora.
- Estado del BOT
- Interpretación ampliada de fechas explícitas en español, incluidos días de la semana, y validación de fechas y horas indicadas.
- Comando `/donate` para apoyar voluntariamente el proyecto; no desbloquea funciones adicionales.

## 📦 Requisitos

- Docker Engine y Docker Compose.
- Un bot de Telegram creado mediante [@BotFather](https://t.me/BotFather).
- El ID numérico de cada usuario autorizado.

## 🤖 Para crear nuestro bot en Telegram
- Abre Telegram.
- Busca [@BotFather](https://t.me/BotFather).
- Ejecuta /newbot.
- Ponle un nombre, por ejemplo MiBot Personal.
- Elige un nombre de usuario terminado en bot.
- Guarda el token que te proporcione.
- Obtén tu identificador numérico de usuario.

<p align="center">
  <img src="assets/bot_father.jpg" alt="Menú Principal Recuérdame Bot" width="600"/>
</p>

Busca [@userinfobot](https://t.me/userinfobot) en Telegram y ejecuta `/start` para consultar tu ID numérico.

## 🐳 Instalación con Docker Compose (IMPORTANTE LEER!, para el tema de permisos)

1. Copia o clona este repositorio en una carpeta del servidor. En Synology, por ejemplo, `/volume1/docker/recuerdame-bot`.
2. Edita `docker-compose.yml` y cambia `BOT_TOKEN`, `ALLOWED_USER_IDS` y `ALERT_API_TOKEN` por tus valores.

3. Crea la carpeta persistente `/data` y prepara los permisos. Antes de arrancar el contenedor, crea el directorio de datos para la SQlite:
   
   ```bash
   mkdir -p data
   ```

   La aplicación se ejecuta dentro del contenedor con un usuario sin privilegios `(UID/GID 10001:10001)`.
   Para que SQLite pueda crear y modificar la base de datos, el directorio persistente debe pertenecer a ese usuario.
   **En Synology y otros sistemas Linux, ejecuta**:

   ```bash
   sudo chown -R 10001:10001 data
   sudo chmod 755 data
   ```
   A continuación, descarga la imagen y arranca el servicio:

   ```bash
   docker compose pull
   docker compose up -d
   ```
   **Importante**: si SQLite muestra el error unable to open database file, comprueba los permisos del directorio `/data` y verifica que el usuario 10001  tiene permisos de escritura.

5. Cuando el contenedor haya arrancado, revisa el estado y los registros:

   ```bash
   docker compose ps
   docker compose logs --tail=50
   ```
   El contenedor debe aparecer como healthy y los registros deben mostrar que el bot ha iniciado el polling correctamente.

6. Abre el bot en Telegram y envía `/start` o `/menu`.

El bot usa long polling: no requiere dominio, certificado HTTPS ni puertos entrantes en el router. La API de alertas queda accesible en la red local mediante el puerto `8787` del NAS.

## ⚙️ Configuración

| Variable | Obligatoria | Valor inicial | Descripción |
| --- | --- | --- | --- |
| `BOT_TOKEN` | Sí | — | Token del bot emitido por BotFather. |
| `ALLOWED_USER_IDS` | Sí | — | ID o lista de ID de Telegram separados por comas. Solo estos usuarios pueden usar el bot y recibir alertas. |
| `ALERT_API_TOKEN` | Sí | — | Secreto de acceso a la API de alertas. Usa una cadena larga y aleatoria. |
| `TIMEZONE` | No | `Europe/Madrid` | Zona horaria para fechas y horas de recordatorios. |
| `TZ` | No | `Europe/Madrid` | Zona horaria del contenedor. |
| `API_HOST` | No | `0.0.0.0` | Interfaz donde escucha la API dentro del contenedor. |
| `API_PORT` | No | `8080` | Puerto interno de la API. |
| `DB_PATH` | No | `/app/data/mibot.db` | Ruta de SQLite dentro del contenedor. |
| `REMINDER_REPEAT_MINUTES` | No | `30` | Minutos entre avisos persistentes (admite de 5 a 1440). |
| `REMINDER_MAX_RETRIES` | No | `3` | Número máximo de reintentos (admite de 0 a 10; `0` los desactiva). |
| `LOG_LEVEL` | No | `INFO` | Nivel de registro, por ejemplo `INFO` o `DEBUG`. |

Para más de un usuario, escribe los ID separados por comas, por ejemplo `111111111,222222222`. No uses nombres de usuario como sustituto de los ID.

Para generar `ALERT_API_TOKEN` puedes generarlo con el comando:
```bash
openssl rand -hex 32
```

## ⌨️ Comandos de Telegram

Los comandos del menú nativo y de `/help` siguen este orden:

| Nº | Comando | Uso |
| ---: | --- | --- |
| 1 | `/menu` | Abrir el menú interactivo. |
| 2 | `/recordar` | Crear un recordatorio. También puedes enviar directamente el texto sin comando. |
| 3 | `/editar ID` | Editar un recordatorio: descripción, fecha y hora. Conserva ID, etiquetas, nota y periodicidad. |
| 4 | `/cancelar ID[, ID, ...]` | Cancelar uno o varios recordatorios, o detener recurrencias, conservando el historial. |
| 5 | `/hoy` | Ver los recordatorios de hoy. |
| 6 | `/semana` | Ver los próximos siete días. |
| 7 | `/proximos` | Mostrar los próximos recordatorios ordenados por fecha. |
| 8 | `/lista [#etiqueta]` | Mostrar recordatorios activos; opcionalmente filtrar por etiqueta. |
| 9 | `/etiqueta ID #Libros #Casa` | Asignar o quitar etiquetas. |
| 10 | `/nota ID texto` | Añadir o cambiar una nota. Usa `/nota ID borrar` para quitarla. |
| 11 | `/frecuencia ID diaria\|semanal\|mensual` | Cambiar la periodicidad de una recurrencia. |
| 12 | `/pausar ID` | Pausar una recurrencia. |
| 13 | `/reactivar ID` | Reactivar una recurrencia pausada. |
| 14 | `/historial [límite]` | Consultar acciones recientes (límite de 1 a 20; por defecto 15). |
| 15 | `/estadisticas [días]` | Resumen de actividad (de 1 a 365 días; por defecto 30). |
| 16 | `/salir` | Salir de una acción guiada en curso. |
| 17 | `/help` | Ver ayuda y ejemplos. |
| 18 | `/estado` | Consultar el estado del bot y la configuración de avisos persistentes. |
| 19 | `/donate` | Información para apoyar voluntariamente el proyecto; no desbloquea funciones adicionales. |

`/start` también abre el menú interactivo como alias de inicio.

Ejemplos:

```text
Recuérdame comprar leche mañana a las 18:30
/recordar renovar certificado dentro de 20 días
/recordar revisar copias cada semana #NAS nota: comprobar el último backup
/editar 12
/cancelar 22, 21, 20
/proximos
/lista #NAS
/nota 12 descargar en epub
/etiqueta 12 #Libros
/etiqueta 12 borrar
```

### ✏️ Editar un recordatorio

Pulsa **✏️ Editar** en el aviso del recordatorio o escribe `/editar ID`. Se abre un panel donde elegir:

1. **📝 Cambiar descripción**
2. **🗓 Cambiar fecha**
3. **🕐 Cambiar hora**
4. **🗒 Cambiar nota** (escribe `borrar` para quitarla)
5. **🏷 Cambiar etiquetas** (por ejemplo `#casa #compras`, o `borrar` para quitarlas)
6. **↩ Volver sin guardar**

Los cambios se acumulan en un borrador y no se aplican hasta pulsar **💾 Guardar cambios**. Se conservan siempre el identificador y la periodicidad. Si el recordatorio ya se había avisado, al cambiar la fecha vuelve a quedar pendiente y se reinicia el ciclo de reintentos.

Si no indicas una hora, el bot usa las **09:00** en la zona horaria configurada.

## 🔌 API local de alertas

Desde el propio servidor, define en la terminal el mismo `ALERT_API_TOKEN` que configuraste en `docker-compose.yml` y envía un aviso con:

```bash
# Define ALERT_API_TOKEN con el mismo valor del Compose antes de usar curl.
curl -X POST "http://127.0.0.1:8787/notify" \
  -H "Authorization: Bearer $ALERT_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"NAS","message":"El backup ha terminado","severity":"info"}'
```

La API admite `info`, `warning` y `critical`; el título y el mensaje son obligatorios. El endpoint `/health` sirve para comprobar que la API está activa:

```bash
curl "http://127.0.0.1:8787/health"
```

El puerto `8787` queda publicado en las interfaces de red del NAS. Para que otro contenedor acceda a la API, ambos servicios deben compartir una red Docker y ese contenedor debe usar `http://mibot:8080/notify` junto con el token. No configures un reenvío desde Internet.

## 💾 Datos, copias y actualización

La base SQLite vive en `data/` y persiste al recrear el contenedor. Se crea por primera vez al crear el contenedor. Haz una copia antes de actualizar o migrar el NAS. Para una copia SQLite consistente mientras el bot está en uso, puedes usar la API de backup integrada de Python dentro del contenedor:

```bash
stamp=$(date +%Y%m%d-%H%M%S)
docker compose exec -T -e BACKUP="/app/data/mibot-backup-$stamp.sqlite3" mibot \
  python -c 'import os, sqlite3; src=sqlite3.connect("/app/data/mibot.db"); dst=sqlite3.connect(os.environ["BACKUP"]); src.backup(dst); dst.close(); src.close(); print("Copia creada:", os.environ["BACKUP"])'
```

Para actualizar a la imagen publicada más reciente, sin borrar `data/`:

```bash
docker compose pull
docker compose up -d
```

Si prefieres construir desde el código fuente, usa el archivo adicional:

```bash
docker compose -f docker-compose.yml -f docker-compose.source.yml up -d --build
```

## 🔐 Seguridad

- **Protege tus credenciales:** no publiques tokens, ID privados ni el `docker-compose.yml` después de reemplazar los valores de ejemplo por credenciales reales. `.gitignore` excluye la base de datos y sus copias.
- **API de alertas:** requiere `ALERT_API_TOKEN` y se publica en la red local del NAS. No configures un reenvío del puerto desde Internet.
- **Acceso limitado:** el bot solo acepta mensajes de los ID incluidos en `ALLOWED_USER_IDS`.
- **Docker aislado:** el contenedor no monta el socket de Docker ni puede administrar otros contenedores.
- **Una instancia por token:** ejecuta un solo proceso de polling para cada bot de Telegram.

## 📄 Licencia

Este proyecto se distribuye bajo la licencia [MIT](LICENSE), que permite usarlo, modificarlo y redistribuirlo conservando el aviso de copyright y la licencia.

📘 **Manual detallado:** [descargar la guía de comandos en PDF](docs/manual-comandos.pdf).
