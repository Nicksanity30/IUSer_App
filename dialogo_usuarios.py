"""
Ventanas de usuarios y estudio:
- DialogoPerfil: datos del abogado, membrete y mensaje de bienvenida.
- DialogoElegirUsuario: quién usa esta PC (al iniciar, o desde Configuración).
- DialogoEstudio: datos del estudio, sus integrantes y la carpeta compartida en la red.
"""
import os
import shutil

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit, QComboBox,
                             QCheckBox, QPushButton, QListWidget, QListWidgetItem, QMessageBox, QFileDialog,
                             QTabWidget, QWidget, QPlainTextEdit)
from PyQt6.QtCore import Qt

import estilos
import rutas
import usuarios


def _botonera(dialogo, texto, accion, extra=None):
    fila = QHBoxLayout()
    if extra:
        for w in extra:
            fila.addWidget(w)
    fila.addStretch()
    cancelar = QPushButton("Cancelar")
    cancelar.clicked.connect(dialogo.reject)
    aceptar = QPushButton(texto)
    estilos.variante(aceptar, "primario")
    aceptar.setDefault(True)
    aceptar.clicked.connect(accion)
    fila.addWidget(cancelar)
    fila.addWidget(aceptar)
    return fila


# ==========================================
# PERFIL DEL ABOGADO
# ==========================================
class DialogoPerfil(QDialog):
    def __init__(self, id_usuario=None, parent=None, primer_uso=False):
        super().__init__(parent)
        self.id_usuario = id_usuario
        self.setWindowTitle("Bienvenido a IUSer" if primer_uso else ("Mi perfil" if id_usuario else "Nuevo integrante"))
        self.resize(520, 520)
        lay = QVBoxLayout(self)

        if primer_uso:
            t = QLabel("Bienvenido a IUSer")
            estilos.rol(t, "display")
            lay.addWidget(t)
            a = QLabel("Cargá tus datos: se usan en el membrete de los escritos y en las plantillas. "
                       "Podés cambiarlos cuando quieras desde Configuración.")
            a.setWordWrap(True)
            estilos.rol(a, "subtitulo")
            lay.addWidget(a)

        form = QFormLayout()
        self.campos = {}
        for clave, etiqueta, ayuda, ejemplo in [
            ("nombre", "Nombre y apellido:", "Como querés que figure en los escritos", "Dr. Nicolás Pérez"),
            ("matricula", "Matrícula:", "Tomo/folio o número de matrícula", "T° 1 F° 123 CAPN"),
            ("domicilio", "Domicilio procesal:", "Domicilio constituido habitual", "San Martín 100, Neuquén"),
            ("domicilio_electronico", "Domicilio electrónico:", "Casilla para notificaciones electrónicas", "20123456789"),
            ("telefono", "Teléfono:", "", "299 4123456"),
            ("email", "Email:", "", "estudio@ejemplo.com"),
        ]:
            w = QLineEdit()
            w.setPlaceholderText(ejemplo)
            if ayuda:
                w.setToolTip(ayuda)
            self.campos[clave] = w
            form.addRow(etiqueta, w)
        lay.addLayout(form)

        lbl = QLabel("MENSAJE DE BIENVENIDA")
        estilos.rol(lbl, "seccion")
        lay.addWidget(lbl)
        self.mensaje = QLineEdit()
        self.mensaje.setPlaceholderText("Ej.: ¡Buen día, Nico! Hoy se gana.   (vacío = saludo automático)")
        self.mensaje.setToolTip("Lo que ves al abrir IUSer, arriba de la pantalla de inicio. "
                                "Podés usar {nombre} para tu nombre.")
        lay.addWidget(self.mensaje)

        lbl = QLabel("MEMBRETE")
        estilos.rol(lbl, "seccion")
        lay.addWidget(lbl)
        self.chk_membrete = QCheckBox("Incluir membrete al exportar escritos a PDF")
        self.chk_membrete.setChecked(True)
        fila = QHBoxLayout()
        fila.addWidget(QLabel("Posición:"))
        self.cmb_posicion = QComboBox()
        self.cmb_posicion.addItems(["Izquierda", "Centro", "Derecha"])
        self.cmb_posicion.setCurrentText("Derecha")
        fila.addWidget(self.cmb_posicion)
        fila.addStretch()
        lay.addWidget(self.chk_membrete)
        lay.addLayout(fila)
        lay.addStretch()
        lay.addLayout(_botonera(self, "Empezar" if primer_uso else "Guardar", self.guardar))

        if id_usuario:
            u = usuarios.obtener(id_usuario) or {}
            for k, w in self.campos.items():
                w.setText(str(u.get(k) or ""))
            self.mensaje.setText(u.get("mensaje_bienvenida") or "")
            self.chk_membrete.setChecked(bool(u.get("usar_membrete", 1)))
            self.cmb_posicion.setCurrentText(u.get("posicion") or "Derecha")
        self.campos["nombre"].setFocus()

    def guardar(self):
        datos = {k: w.text().strip() for k, w in self.campos.items()}
        if not datos["nombre"]:
            QMessageBox.warning(self, "Falta el nombre", "Escribí tu nombre: se usa en los escritos y en el saludo.")
            return
        datos.update(mensaje_bienvenida=self.mensaje.text().strip(), usar_membrete=1 if self.chk_membrete.isChecked() else 0,
                     posicion=self.cmb_posicion.currentText(), activo=1)
        self.id_usuario = usuarios.guardar(datos, self.id_usuario)
        self.accept()


# ==========================================
# ELEGIR USUARIO DE ESTA PC
# ==========================================
class DialogoElegirUsuario(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("¿Quién usa esta computadora?")
        self.resize(420, 380)
        lay = QVBoxLayout(self)
        t = QLabel("¿Quién usa esta computadora?")
        estilos.rol(t, "titulo")
        lay.addWidget(t)
        nombre_estudio = usuarios.estudio().get("nombre")
        if nombre_estudio:
            s = QLabel(nombre_estudio)
            estilos.rol(s, "subtitulo")
            lay.addWidget(s)
        self.lista = QListWidget()
        self.lista.setToolTip("Doble clic o Enter para entrar")
        actual = usuarios.id_actual()
        for u in usuarios.listar():
            item = QListWidgetItem(u["nombre"] + (f"   ·   Mat. {u['matricula']}" if u.get("matricula") else ""))
            item.setData(Qt.ItemDataRole.UserRole, u["id"])
            self.lista.addItem(item)
            if u["id"] == actual:
                self.lista.setCurrentItem(item)
        if self.lista.currentRow() < 0 and self.lista.count():
            self.lista.setCurrentRow(0)
        self.lista.itemDoubleClicked.connect(lambda _: self.elegir())
        lay.addWidget(self.lista)
        nuevo = QPushButton("Soy nuevo/a: crear mi perfil")
        nuevo.clicked.connect(self.nuevo)
        lay.addLayout(_botonera(self, "Entrar", self.elegir, [nuevo]))

    def elegir(self):
        item = self.lista.currentItem()
        if not item:
            return
        usuarios.elegir(item.data(Qt.ItemDataRole.UserRole))
        self.accept()

    def nuevo(self):
        dlg = DialogoPerfil(parent=self, primer_uso=True)
        if dlg.exec() and dlg.id_usuario:
            usuarios.elegir(dlg.id_usuario)
            self.accept()


def asegurar_usuario(parent=None):
    """Al iniciar: si no hay usuario para esta PC, lo pide. Devuelve False si el usuario canceló."""
    if not usuarios.necesita_eleccion():
        return True
    if not usuarios.listar():
        dlg = DialogoPerfil(parent=parent, primer_uso=True)
        if dlg.exec() and dlg.id_usuario:
            usuarios.elegir(dlg.id_usuario)
            return True
        return False
    return bool(DialogoElegirUsuario(parent).exec())


# ==========================================
# ESTUDIO, INTEGRANTES Y CARPETA COMPARTIDA
# ==========================================
class DialogoEstudio(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Estudio")
        self.resize(640, 560)
        lay = QVBoxLayout(self)
        pestanas = QTabWidget()
        lay.addWidget(pestanas)

        # --- Datos del estudio ---
        p1 = QWidget()
        f = QFormLayout(p1)
        est = usuarios.estudio()
        self.campos = {}
        for clave, etiqueta, ejemplo in [("nombre", "Nombre del estudio:", "Estudio Jurídico Schroh & Asoc."),
                                         ("domicilio", "Domicilio:", "Av. Argentina 100, Neuquén"),
                                         ("telefono", "Teléfono:", ""), ("email", "Email:", ""),
                                         ("cuit", "CUIT:", ""), ("sitio", "Sitio web:", "")]:
            w = QLineEdit(est.get(clave) or "")
            w.setPlaceholderText(ejemplo)
            self.campos[clave] = w
            f.addRow(etiqueta, w)
        nota = QLabel("El nombre del estudio aparece en el menú, en el membrete y en las plantillas (/// estudio_nombre ///).")
        nota.setWordWrap(True)
        estilos.rol(nota, "ayuda")
        f.addRow(nota)
        pestanas.addTab(p1, "Datos")

        # --- Integrantes ---
        p2 = QWidget()
        l2 = QVBoxLayout(p2)
        self.lista = QListWidget()
        self.lista.itemDoubleClicked.connect(lambda _: self.editar())
        l2.addWidget(self.lista)
        fila = QHBoxLayout()
        for texto, accion, ayuda in [("Agregar integrante", self.agregar, "Sumar un abogado al estudio"),
                                     ("Editar", self.editar, "Cambiar los datos del integrante elegido"),
                                     ("Dar de baja", self.baja, "Deja de aparecer al elegir usuario; sus datos y su historial se conservan")]:
            b = QPushButton(texto)
            b.setToolTip(ayuda)
            b.clicked.connect(accion)
            fila.addWidget(b)
        fila.addStretch()
        l2.addLayout(fila)
        pestanas.addTab(p2, "Integrantes")
        self.cargar_integrantes()

        # --- Base compartida ---
        p3 = QWidget()
        l3 = QVBoxLayout(p3)
        explicacion = QLabel(
            "Para que todos los abogados del estudio trabajen sobre los mismos expedientes, la base de datos, "
            "los escritos y las plantillas pueden vivir en una carpeta compartida de la red del estudio "
            "(por ejemplo \\\\SERVIDOR\\IUSer o una unidad de red como Z:\\IUSer).\n\n"
            "Recomendaciones: que la carpeta esté en una PC o servidor que quede siempre encendido, que todos "
            "tengan permiso de lectura y escritura, y no usar carpetas sincronizadas tipo Dropbox o OneDrive "
            "(pueden dañar la base si dos personas guardan a la vez).")
        explicacion.setWordWrap(True)
        estilos.rol(explicacion, "subtitulo")
        l3.addWidget(explicacion)
        self.lbl_modo = QLabel()
        self.lbl_modo.setWordWrap(True)
        l3.addWidget(self.lbl_modo)
        fila = QHBoxLayout()
        self.ent_carpeta = QLineEdit(rutas.CARPETA_COMPARTIDA)
        self.ent_carpeta.setPlaceholderText("Vacío = trabajar solo en esta computadora")
        b = QPushButton("Elegir carpeta...")
        b.clicked.connect(self.elegir_carpeta)
        fila.addWidget(self.ent_carpeta, 1)
        fila.addWidget(b)
        l3.addLayout(fila)
        self.chk_copiar = QCheckBox("Si la carpeta está vacía, copiar ahí mis expedientes, escritos y plantillas actuales")
        self.chk_copiar.setChecked(True)
        l3.addWidget(self.chk_copiar)
        l3.addStretch()
        pestanas.addTab(p3, "Carpeta compartida")
        self._pintar_modo()

        lay.addLayout(_botonera(self, "Guardar", self.guardar))

    def _pintar_modo(self):
        if rutas.USANDO_COMPARTIDA:
            texto = f"Ahora: usando la carpeta del estudio <b>{rutas.CARPETA_COMPARTIDA}</b>"
        elif rutas.COMPARTIDA_NO_DISPONIBLE:
            texto = f"Ahora: la carpeta <b>{rutas.CARPETA_COMPARTIDA}</b> no está disponible; trabajando en esta PC."
        else:
            texto = "Ahora: trabajando solo en esta computadora."
        self.lbl_modo.setText(texto)

    def cargar_integrantes(self):
        self.lista.clear()
        for u in usuarios.listar(solo_activos=False):
            item = QListWidgetItem(u["nombre"] + ("" if u.get("activo", 1) else "   (de baja)")
                                   + (f"   ·   Mat. {u['matricula']}" if u.get("matricula") else ""))
            item.setData(Qt.ItemDataRole.UserRole, u["id"])
            self.lista.addItem(item)

    def agregar(self):
        if DialogoPerfil(parent=self).exec():
            self.cargar_integrantes()

    def editar(self):
        item = self.lista.currentItem()
        if item and DialogoPerfil(item.data(Qt.ItemDataRole.UserRole), self).exec():
            self.cargar_integrantes()

    def baja(self):
        item = self.lista.currentItem()
        if not item:
            return
        id_u = item.data(Qt.ItemDataRole.UserRole)
        u = usuarios.obtener(id_u)
        nuevo = 0 if u.get("activo", 1) else 1
        usuarios.guardar({"activo": nuevo}, id_u)
        self.cargar_integrantes()

    def elegir_carpeta(self):
        carpeta = QFileDialog.getExistingDirectory(self, "Carpeta compartida del estudio", self.ent_carpeta.text())
        if carpeta:
            self.ent_carpeta.setText(os.path.normpath(carpeta))

    def guardar(self):
        usuarios.guardar_estudio({k: w.text().strip() for k, w in self.campos.items()})
        nueva = self.ent_carpeta.text().strip()
        if os.path.normcase(os.path.normpath(nueva or ".")) != os.path.normcase(os.path.normpath(rutas.CARPETA_COMPARTIDA or ".")):
            if nueva and not os.path.isdir(nueva):
                QMessageBox.warning(self, "Carpeta no encontrada", f"No se puede acceder a:\n{nueva}")
                return
            if nueva and self.chk_copiar.isChecked():
                self._copiar_a(nueva)
            rutas.guardar_config(carpeta_compartida=nueva)
            QMessageBox.information(self, "Reiniciar IUSer",
                                    "La carpeta de trabajo cambió. Cerrá IUSer y volvé a abrirlo para usar la nueva ubicación.")
        self.accept()

    def _copiar_a(self, destino):
        """Si la carpeta compartida no tiene base, se copia la actual (y escritos y plantillas)."""
        if os.path.exists(os.path.join(destino, "iuser_database.db")):
            return
        import base_datos
        import sqlite3
        origen = sqlite3.connect(rutas.RUTA_DB)
        copia = sqlite3.connect(os.path.join(destino, "iuser_database.db"))
        with copia:
            origen.backup(copia)
        copia.close(); origen.close()
        for sub, origen_dir in (("Expedientes", rutas.CARPETA_EXPEDIENTES), ("Plantillas Word", rutas.CARPETA_PLANTILLAS_WORD)):
            dest = os.path.join(destino, sub)
            if os.path.isdir(origen_dir) and not os.path.exists(dest):
                shutil.copytree(origen_dir, dest)
        # Las rutas de los archivos adjuntos se actualizan para que apunten a la carpeta compartida
        conn = sqlite3.connect(os.path.join(destino, "iuser_database.db"))
        try:
            viejo = os.path.normpath(rutas.CARPETA_EXPEDIENTES)
            nuevo = os.path.normpath(os.path.join(destino, "Expedientes"))
            for id_mov, archivo in conn.execute("SELECT id, archivo FROM movimientos WHERE archivo IS NOT NULL").fetchall():
                if archivo and os.path.normpath(archivo).startswith(viejo):
                    conn.execute("UPDATE movimientos SET archivo=? WHERE id=?",
                                 (nuevo + os.path.normpath(archivo)[len(viejo):], id_mov))
            conn.commit()
        finally:
            conn.close()
