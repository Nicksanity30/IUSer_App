# Cambios — versión 0.6 beta (28/12/2026)

## 1 y 2. Listados de expedientes y "estados" mejorados
- **Filtros** (Expedientes → Filtros...): localidad, fuero, juzgado u organismo, estado procesal, etiquetas,
  responsable, a quién representamos, sin movimientos hace más de N días, con vencimientos en los próximos N días,
  fecha de inicio y texto libre (busca también en todas las partes y sus letrados). Muestra cuántos cumplen mientras se arma.
- **Listados guardados**: cualquier combinación se guarda con un nombre. Aparecen en el combo del listado y en el
  menú lateral (sección LISTADOS) con la cantidad de expedientes, y se actualizan solos.
  De fábrica: Activos, Con vencimientos esta semana, Sin movimientos hace más de 60 días (control de caducidad),
  En prueba, Con sentencia, Archivados.
- **Etiquetas** libres y con color, varias por expediente (Cobrar honorarios, Esperando pericia...).
  Se eligen en la ficha (pestaña Situación) o desde la carpeta.
- Así funcionan juntos: estado procesal (uno) + etiquetas (varias) + listados (combinaciones guardadas).
- Columnas nuevas en el listado: Etiquetas y Último movimiento (en ámbar si pasaron más de 60 días).
- **Exportar** el listado que se ve a PDF (horizontal, para imprimir) o Excel (CSV).

## 3. Historial de consultas
- Cada expediente que se abre queda anotado con fecha, hora y usuario. No aparece en el día a día:
  se consulta con el botón Historial, Ctrl+H o desde Configuración. Doble clic vuelve a abrir el expediente.

## 4. Escritos en PDF
- Botón **Exportar PDF** (Ctrl+P) en la carpeta: los escritos Word se convierten con Microsoft Word
  (o LibreOffice si no hay Word); los del editor interno salen con membrete. El PDF queda en la carpeta del expediente.

## 5. Liquidaciones tipo planilla
- Pestaña **Liquidaciones** en la carpeta y botón Liquidación (Ctrl+L).
- Filas de tipo Monto, Interés (simple, tasa anual por días), Porcentaje, Pago a cuenta, Fórmula y Subtotal.
- Fórmulas como Excel en español: `=F1+F2`, `=SUMA(F1:F3)`, `=F4*21%`, `=REDONDEAR(F5*0,21;2)`, `=MAX(F1;F2)`.
- Total en vivo, errores marcados en rojo con explicación, modelos rápidos (capital + intereses, honorarios + IVA).
- Copiar como tabla para pegar en Word, exportar a Word o PDF, guardar en el expediente y duplicar para actualizar.

## 6. Instalador
- GitHub arma el instalador solo (.github/workflows/instalador.yml): prueba el programa en Windows, saca capturas
  de las pantallas, arma el .exe (PyInstaller), lo vuelve a probar y arma el instalador (Inno Setup).
- Descarga: pestaña **Actions** del repositorio → la última ejecución → "IUSer-instalador".
  Al crear una etiqueta `v0.6`, se publica en **Releases**.
- El instalador no pide permisos de administrador y no borra los datos al desinstalar.
- `python main.py --captura carpeta` hace la misma prueba a mano. `demo.py` carga datos de ejemplo.

## 7. Usuarios y estudio
- Cada abogado tiene su perfil (nombre, matrícula, domicilios, membrete) y su **mensaje de bienvenida**
  (`{nombre}` se reemplaza por su nombre).
- **Estudio**: nombre, domicilio, CUIT; integrantes (agregar, editar, dar de baja). El nombre aparece en el menú y el membrete.
- **Carpeta compartida en la red**: la base, los escritos y las plantillas pueden vivir en una carpeta del estudio
  (Configuración → Estudio → Carpeta compartida). Al activarla puede copiar ahí la base actual.
  Si la carpeta no responde al abrir IUSer, avisa y deja reintentar o trabajar en la PC.
- Cada PC recuerda qué usuario la usa; Configuración → Cambiar de usuario.
- Variables nuevas: `estudio_nombre`, `estudio_domicilio`, `estudio_telefono`, `estudio_email`, `estudio_cuit`,
  `abogado_domicilio_electronico`.

## 8. Partes, representantes y carga inicial
- **Ficha nueva**: a quién representamos, actor y demandado con CUIT/DNI validado (dígito verificador),
  objeto con sugerencias, **carátula que se arma sola** (ACTOR C/ DEMANDADO S/ OBJETO), fecha con calendario,
  responsable, aviso si el N° de expediente ya existe, domicilios real/constituido/electrónico y
  **letrado de la contraparte** con autocompletado.
- **Pestaña Partes** en la carpeta: todas las partes (terceros, citados en garantía...) con sus letrados.
  Al escribir un nombre que ya apareció en otra causa (aseguradora, banco, estudio contrario) se completan solos
  sus datos y sus letrados. Botón para copiar los datos de una parte.
- Variables nuevas: `cliente`, `contraparte`, `contraparte_documento`, `contraparte_domicilio_constituido`,
  `contraparte_domicilio_electronico`, `contraparte_letrado`, `contraparte_letrado_matricula`,
  `contraparte_letrado_domicilio_constituido`, `contraparte_letrado_domicilio_electronico`, `objeto`
  (y lo mismo con `actor_` y `demandado_`).

## 9. Separador de etapas
- Botón **Etapa** (Ctrl+E): un movimiento sin contenido que se ve como una franja a lo ancho
  ("ETAPA PROBATORIA · desde 12/03/2026"). Puede actualizar el estado del expediente automáticamente.

## Correcciones visuales (vistas en las capturas reales de Windows)
- Restos de texto superpuestos en "Causas recientes" del inicio.
- Flechas de los desplegables (ahora un ícono fino).
- Botones de la carpeta que se recortaban; la leyenda de colores pasó a su propia línea.
- El aviso de vencimientos del día aparece con la ventana ya abierta.

## Base de datos
- Migración 5: usuarios, estudio, etiquetas, listados, historial, partes, representantes, liquidaciones,
  objeto y rol del cliente. El perfil anterior pasa a ser el primer usuario, y el actor y demandado de cada
  expediente pasan a la tabla de partes.

# Cambios — versión 0.5 beta (28/12/2026): nuevo diseño "escritorio jurídico"

## Repositorio
- Se corrigió el nombre roto de la plantilla de secuestro (Windows había mezclado los acentos al descomprimir). Ahora se llama `Solicita secuestro embargo e inhibicion.docx`. Si en Documentos\IUSer\Plantillas Word quedó una copia con caracteres raros, se puede borrar.
- Se quitó `iuser_database.db` del repositorio (era de prueba; cada PC crea la suya en %APPDATA%\IUSer).

## Navegación
- **Menú lateral** en lugar de la barra de menús: Inicio, Expedientes, Agenda, Plantillas, Guía judicial; y reservados para lo que viene: Clientes, Plazos, Honorarios (marcados "pronto").
- **Configuración** (abajo del menú): perfil y membrete, accesos rápidos, colores del expediente, carpetas y "Acerca de".
- La Agenda y la Guía judicial ahora son páginas dentro de la ventana, no ventanas aparte.

## Pantalla de inicio (`inicio_view.py`)
- Saludo con tu nombre y la fecha, con la cantidad de vencimientos de la semana y tareas atrasadas.
- Cuatro tarjetas: expedientes activos, vencen esta semana, audiencias próximas, tareas del mes. Clic para ir a la sección.
- Causas recientes (por último movimiento cargado) con su estado y el próximo paso. Clic abre la carpeta.
- Agenda de hoy en línea de tiempo (cumplidas tachadas en verde crema) y próximos 7 días.
- Accesos rápidos a sitios y códigos.

## Estado del expediente
- Migración 4: columnas `estado` y `proximo_paso`.
- En la ficha: Estado (En trámite, En prueba, Audiencia, Para sentencia, Con sentencia, Paralizado, Archivado) y Próximo paso.
- "Vence plazo" aparece solo cuando hay una tarea pendiente vinculada en los próximos 3 días.
- Listado con columna Estado de colores y filtro por estado. Los archivados se ven en gris.

## Estética
- Fondo perla, tarjetas blancas con borde fino gris, títulos y números con serifa (Lora, incluida en `assets/fonts` con su licencia libre OFL).
- Botón principal en tinta oscura; el celeste queda como acento (menú activo, selección, vencimientos).
- Pestañas con subrayado en lugar de recuadro.
- El calendario anillado pasó a la Agenda.
- Los colores por origen de la carpeta del expediente se mantienen.
- Nuevo `widgets.py` con componentes reutilizables (calendario, tarjetas, etiquetas de estado).

# Cambios — versión 0.4 beta (21/12/2026): el expediente como legajo completo

## Carpeta del expediente
- Barra "AGREGAR" arriba de la lista:
  - **Nuevo escrito**: desde plantilla Word (antes "Nuevo escrito Word"). El campo "Nombre del movimiento" está a la vista: viene con el nombre de la plantilla, pero se puede escribir otro. Si lo cambiás y después elegís otra plantilla, no se pisa.
  - **Documento / proveído**: adjunta PDF, imágenes, Word, planillas, correos, audios. Se guarda una copia en la carpeta del expediente con la fecha adelante. También se pueden **arrastrar archivos** desde el Explorador sobre la lista.
  - **Nota**: recordatorios internos ("para el próximo escrito leer el presentado más arriba").
  - **Escrito rápido**: el editor interno.
- Cada movimiento tiene fecha, origen (Juzgado, Actor/a, Demandado/a, Otros, Interno), tipo y nombre. La lista se **ordena por fecha**: un proveído cargado hoy con fecha de marzo queda en marzo.
- **Colores por origen**, con leyenda abajo y botón "Colores" para elegir tono, negrita y cursiva de cada uno (se guarda por usuario).
- Filtro: todo, solo juzgado, solo partes, solo documentos, solo notas, solo resaltados.
- "Editar datos" cambia nombre, fecha u origen de cualquier movimiento. Debajo de la lista se ve el texto de la nota o la ruta del archivo.
- Atajos: Ctrl+N nota, Ctrl+D documento, Supr borrar, Esc cerrar la carpeta.
- Migración 3 de la base: columna `tipo` en movimientos.

## Organismos judiciales precargados
- `assets/juzgados.json`: 87 organismos (juzgados, colegios de jueces, oficinas judiciales y sus despachos, cámaras, defensorías, registros) de las 8 localidades con sede, con domicilio, teléfono y correo. Extraídos de la Guía Judicial oficial (mayo 2026).
- La ficha del expediente usa esta lista (Localidad → Fuero → Organismo). Los expedientes con un juzgado de la lista vieja lo conservan como texto.
- Al seleccionar un expediente se ven domicilio, teléfono y correo del juzgado.
- Variables nuevas para plantillas: `juzgado_domicilio`, `juzgado_telefono`, `juzgado_email`.
- Menú Herramientas → **Guía de organismos judiciales**: búsqueda, copiar datos con doble clic, escribir correo.
- "Corregir la lista..." crea una copia editable en `%APPDATA%\IUSer\juzgados.json` que tiene prioridad.

## Estética
- Delineado fino en panel lateral, tarjetas, grillas, pestañas, menú y accesos web; línea divisoria suave entre filas.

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
