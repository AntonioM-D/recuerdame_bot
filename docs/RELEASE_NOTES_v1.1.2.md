## ✏️ Editar recordatorios

Esta versión añade la edición de recordatorios, sin crear uno nuevo ni perder su historial.

### Cómo se llega a la edición

- **Botón ✏️ Editar** en el aviso del recordatorio.
- **Botón ✏️ Editar** en el mensaje de confirmación al crear un recordatorio.
- **Comando** `/editar ID`.
- **Menú principal → ✏️ Editar**, que pide el número del recordatorio.

### Qué se puede cambiar

- **Descripción**
- **Fecha**
- **Hora**
- **Nota** (escribe `borrar` para quitarla)
- **Etiquetas** (`#casa #compras`, o `borrar` para quitarlas todas)

### Qué se conserva siempre

- El **identificador** del recordatorio.
- La **periodicidad**, si es recurrente. Al cambiar la fecha, la nueva pasa a ser la base del ciclo.
- Todo aquello que no hayas tocado: etiquetas, nota, enlace y descripción.

### Cómo se protegen los cambios

- Los cambios se acumulan en un **borrador**. Nada se escribe en la base de datos hasta pulsar **💾 Guardar cambios**.
- **↩ Volver sin guardar** descarta el borrador sin tocar el recordatorio.
- El panel marca en negrita y con «(sin guardar)» cada campo modificado.
- Las fechas pasadas se rechazan y **no** contaminan el borrador.
- Si editas un aviso ya enviado, vuelve a quedar pendiente y se reinicia el contador de reintentos.
- Cada edición queda registrada en el historial con la fecha anterior y la nueva.

### Fechas y horas admitidas

- `15/12/2026`, `15-12-2026`, `15/12` (pasa al año siguiente si ya pasó)
- `mañana`, `pasado mañana`, `el lunes`, `el próximo lunes`
- `16 de noviembre de 2026`
- Horas: `18:30`, `9h`, `7`, `mediodía`, `medianoche`

### Cambios técnicos

- Nueva función `Database.update_reminder()`, que conserva el resto de campos y usa un centinela para distinguir «no tocar» de «dejar vacío».
- Nuevos parsers `parse_date_value()` y `parse_time_value()`.
- **Sin cambios en el esquema de la base de datos**: compatible con instalaciones existentes.
- Primeros **tests automáticos** del proyecto (33 pruebas): capa de datos, parsers y flujo completo de los handlers.

### Actualización

```bash
docker compose pull
docker compose up -d
```

O fijando la versión:

```yaml
image: valkm/recuerdame_bot:v1.1.2
```
