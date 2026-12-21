# Cambios — versión 0.3 beta (21/12/2026): nueva estética

- Nuevo `estilos.py`: paleta C (celeste y gris perla) y una hoja de estilos global para todo el programa. Las ventanas ya no tienen colores escritos a mano: marcan el rol del control (`estilos.variante(boton, "primario")`, `estilos.rol(label, "titulo")`, `setObjectName("tarjeta")`).
- Base "Fusion" de Qt: el mismo aspecto moderno en Windows 10 y 11.
- Botones planos con esquinas redondeadas y hover. Una sola acción principal (azul) por pantalla; el resto queda en celeste o blanco. Rojo suave solo para borrar.
- Panel lateral celeste, calendario en tarjeta blanca con anillado en la paleta, notas del día en tono arena tipo post-it.
- Grillas con filas alternadas suaves, encabezados grises livianos, selección celeste, columna de carátula que se estira con la ventana.
- Pestañas tipo fichero con borde superior azul en la activa.
- Textos de botones en minúscula y sin emojis decorativos.
- Agenda: cumplidas en verde muy clarito tono crema; días con tareas en arena.
- Se quitaron las sombras grandes de la grilla y del post-it (además hacían lenta la ventana).
- El editor de escritos usa los mismos tonos.

# Cambios — versión 0.2 beta (20/12/2026, segunda tanda)

## Datos fuera de la carpeta del programa (necesario para instalarlo)
- Nuevo `rutas.py` centraliza todas las ubicaciones:
  - `%APPDATA%\IUSer\` → base de datos, `backups\` y `logs\` (internos).
  - `Documentos\IUSer\Expedientes\` → una carpeta por expediente con sus escritos Word.
  - `Documentos\IUSer\Plantillas Word\` → modelos editables desde Word.
- Si encuentra la base vieja al lado del código, la **copia** a la ubicación nueva la primera vez (la original queda como respaldo).
- Para pruebas se pueden cambiar con las variables de entorno `IUSER_DATOS` e `IUSER_DOCUMENTOS`.

## Registro de errores
- `main.py` guarda todo en `%APPDATA%\IUSer\logs\iuser.log` y muestra los errores en una ventana con el detalle (en un .exe no hay consola).
- Ya no espera un Enter para cerrarse.

## Escritos en Word
- Botón **📝 NUEVO ESCRITO WORD** en la carpeta del expediente:
  - Elegís la plantilla y se muestra qué variables usa y cuáles no tienen dato cargado.
  - Genera el `.docx` en la carpeta del expediente, lo registra como movimiento y lo abre en Word/LibreOffice.
- Enter genera y Esc cancela; todos los controles tienen descripción al pasar el mouse.
- Doble clic en un movimiento 📝 abre el Word; borrar el movimiento no borra el archivo.
- Botón **📂 CARPETA** abre la carpeta del expediente en el Explorador.
- Menú *Herramientas* → abrir carpetas de Plantillas Word, Expedientes y Copias de seguridad.
- `generador_docx.py` reemplaza `/// variables ///` respetando el formato (negrita, fuente), aunque Word haya partido la variable en pedazos. También funciona en tablas, encabezados y pies de página.
- Nuevas variables: `juzgado_nombre` y `juzgado_localidad`, que separan "NEUQUÉN | FUERO | JUZGADO".
- Dos plantillas de fábrica armadas con tus modelos. En "Solicita secuestro" se corrigió "capitalde" y la numeración repetida (II, II, III → II, III, IV).
- Migración 2: columna `archivo` en movimientos.
- El PDF del editor interno usa la carpeta temporal (la del programa es de solo lectura instalado).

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
