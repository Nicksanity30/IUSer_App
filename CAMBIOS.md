# Cambios — revisión del 20/12/2026

## Errores corregidos
- **Borrar expedientes** (individual y en lote): apuntaba a una tabla inexistente (`actuaciones`). Ahora borra el expediente y sus movimientos; las tareas de agenda vinculadas se conservan como "tarea general" para no perder un vencimiento por error. La lógica vive en `base_datos.eliminar_expediente()`.
- **Buscador**: la consulta pegaba el texto directo en el SQL (se rompía con un apóstrofo y era vulnerable a inyección). Ahora usa parámetros y además busca por nombre de actor y demandado.
- **Insertar plantilla en un escrito**: la función estaba incompleta y buscaba una tabla `configuracion` inexistente. Ahora reemplaza las `/// variables ///` con Jinja2 y las inserta en Quill.
- **Plantillas sin nombre**: la base guardaba en `titulo` y el gestor leía `nombre`. Se unificó en `nombre` (la migración copia los datos viejos).
- **Abrir un escrito guardado**: el escape manual de comillas podía romper o cortar contenido. Ahora se pasa con `json.dumps`.

## Mejoras
- **Migraciones versionadas** (`PRAGMA user_version`) en `base_datos.py`: cada cambio de estructura es una función numerada que corre una sola vez. Para agregar columnas en el futuro: crear `_migracion_2_...` y sumarla a la lista `MIGRACIONES`. Nunca editar una migración ya publicada.
- **Backup automático** al iniciar (y antes de cada migración) en `backups/`, se guardan las últimas 15.
- **Índices** en movimientos y tareas para que la grilla siga rápida con muchos datos.
- **Plantillas**:
  - Variables disponibles: `caratula`, `nro_exp`, `juzgado`, `responsable`, `actor`, `actor_cuit`, `actor_domicilio`, `demandado`, `demandado_cuit`, `demandado_domicilio`, `monto_reclamo`, `fecha_inicio`, `fecha_hoy`, `abogado_nombre`, `abogado_matricula`, `abogado_telefono`, `abogado_email`, `abogado_domicilio`.
  - Si una variable falta o está vacía, queda visible como `/// variable ///` para completarla a mano.
  - Se puede escribir en texto plano (cada línea pasa a ser un párrafo justificado) o en HTML.
  - Los valores se escapan, así que un "&" o "<" en una carátula no rompe el escrito.
- **PDF profesional**: imprime solo la hoja (antes salía la barra de herramientas y el fondo gris), en A4, con el membrete del perfil (nombre, matrícula, domicilio, contacto) alineado según la posición elegida.
- **Importar Word con formato** usando `mammoth` (negritas, cursivas, listas, títulos). Si no está instalado, cae a texto plano.
- **Ctrl+S** guarda el escrito.
- `main.py` fija la carpeta de trabajo, así funciona aunque se lo ejecute desde otro lugar.
- `.gitignore` excluye la base y los backups; nuevo `requirements.txt`.

## Instalación de dependencias
```
pip install -r requirements.txt
```

## Pendiente (hoja de ruta)
- Pasar `ESTRUCTURA_JUDICIAL` a `juzgados.json`.
- Guardar las fechas también en formato ISO (AAAA-MM-DD) para poder ordenar y filtrar por rango (base de la calculadora de plazos).
- Calculadora de plazos con feriados y ferias judiciales en un JSON actualizable, con tests.
- Separar más la lógica de las ventanas (preparación para migrar a web).
