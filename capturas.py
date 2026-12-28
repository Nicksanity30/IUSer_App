"""
Prueba automática de IUSer con capturas de pantalla.

    python main.py --captura carpeta_destino

Abre el programa sin mostrarlo en pantalla (modo "offscreen"), con una base temporal y
datos de demostración, recorre las pantallas principales y guarda una imagen PNG de cada una.
Si algo falla, termina con código de error 1 y deja el detalle en errores.txt.
Lo usa GitHub para comprobar cada versión antes de armar el instalador.
"""
import os
import sys
import traceback


def _decir(texto):
    # En el .exe sin consola sys.stdout no existe
    try:
        if sys.stdout:
            print(texto)
    except Exception:
        pass


def ejecutar(destino):
    os.makedirs(destino, exist_ok=True)
    errores = []

    from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox
    from PyQt6.QtCore import QTimer
    import estilos
    import base_datos
    import demo
    import main_window

    app = QApplication(sys.argv)
    app.setApplicationName("IUSer")
    estilos.aplicar(app)
    main_window.MainWindow.MODO_AUTOMATICO = True

    conn = base_datos.conectar()
    try:
        conn.execute("UPDATE usuario SET nombre='Dr. Demo', matricula='1234', domicilio='San Martín 100, Neuquén'")
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()
    try:
        if hasattr(base_datos, "guardar_usuario_demo"):
            base_datos.guardar_usuario_demo()
    except Exception:
        errores.append("usuario demo:\n" + traceback.format_exc())
    demo.cargar()

    def esperar(ms=250):
        fin = QTimer()
        fin.setSingleShot(True)
        fin.start(ms)
        while fin.isActive():
            app.processEvents()

    def foto(nombre, widget):
        esperar()
        ruta = os.path.join(destino, f"{nombre}.png")
        if not widget.grab().save(ruta):
            errores.append(f"No se pudo guardar {ruta}")

    def paso(nombre, accion):
        try:
            accion()
        except Exception:
            errores.append(f"{nombre}:\n{traceback.format_exc()}")

    def capturar_dialogo(nombre, abrir):
        """Abre un diálogo modal, le saca una foto y lo cierra."""
        def tomar():
            for w in QApplication.topLevelWidgets():
                if isinstance(w, QDialog) and w.isVisible():
                    foto(nombre, w)
                    w.reject()
                    return
            errores.append(f"{nombre}: no apareció el diálogo")
        QTimer.singleShot(600, tomar)
        paso(nombre, abrir)

    ventana = main_window.MainWindow()
    ventana.resize(1366, 820)
    ventana.show()
    esperar(600)

    paso("inicio", lambda: (ventana.ir_a("inicio"), foto("01_inicio", ventana)))
    paso("expedientes", lambda: (ventana.ir_a("expedientes"), foto("02_expedientes", ventana)))
    paso("carpeta", lambda: (ventana.abrir_carpeta_por_id(1), foto("03_carpeta", ventana)))
    paso("agenda", lambda: (ventana.ir_a("agenda"), foto("04_agenda", ventana)))
    paso("guia", lambda: (ventana.ir_a("guia"), foto("05_guia_judicial", ventana)))
    capturar_dialogo("06_ficha_expediente", lambda: ventana.formulario_expediente(id_editar="1"))
    for nombre, accion in getattr(ventana, "CAPTURAS_EXTRA", []):
        paso(nombre, lambda a=accion, n=nombre: a(ventana, foto, capturar_dialogo, n))

    ventana.close()
    if errores:
        with open(os.path.join(destino, "errores.txt"), "w", encoding="utf-8") as f:
            f.write("\n\n".join(errores))
        _decir("\n\n".join(errores))
        return 1
    _decir(f"Capturas guardadas en {destino}")
    return 0
