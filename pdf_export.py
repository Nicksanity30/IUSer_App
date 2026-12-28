"""
Exportación a PDF.

- html_a_pdf: convierte HTML (escritos del editor interno, liquidaciones, listados) a PDF A4
  usando el motor de Chromium que ya trae IUSer (QtWebEngine). Es asíncrono: avisa al terminar.
- docx_a_pdf: convierte un escrito Word a PDF. Usa Microsoft Word si está instalado; si no,
  LibreOffice. El PDF queda al lado del .docx, con el mismo nombre.
"""
import os
import shutil
import subprocess
import sys
import tempfile

_paginas_vivas = []  # mantiene vivas las páginas mientras imprimen


def documento_html(cuerpo, titulo="", membrete_html=""):
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>{titulo}</title>
<style>
 body {{ font-family: Arial, sans-serif; font-size: 11pt; color: #000; margin: 0; }}
 h1 {{ font-size: 14pt; margin: 0 0 8px 0; }}
 table {{ border-collapse: collapse; width: 100%; }}
 td, th {{ border: 1px solid #999; padding: 4px 6px; vertical-align: top; }}
 th {{ background: #E8E8E4; text-align: left; }}
 .pie {{ color: #666; font-size: 8pt; margin-top: 10px; }}
</style></head><body>{membrete_html}{cuerpo}</body></html>"""


def html_a_pdf(html_completo, ruta_pdf, al_terminar=None, horizontal=False):
    """al_terminar(ok: bool, ruta: str). Necesita una QApplication andando."""
    from PyQt6.QtWebEngineCore import QWebEnginePage
    from PyQt6.QtCore import QUrl, QMarginsF
    from PyQt6.QtGui import QPageLayout, QPageSize

    pagina = QWebEnginePage()
    _paginas_vivas.append(pagina)
    ruta_tmp = os.path.join(tempfile.gettempdir(), f"iuser_pdf_{os.getpid()}_{id(pagina)}.html")
    with open(ruta_tmp, "w", encoding="utf-8") as f:
        f.write(html_completo)

    def limpiar():
        try:
            os.remove(ruta_tmp)
        except OSError:
            pass
        if pagina in _paginas_vivas:
            _paginas_vivas.remove(pagina)

    def al_cargar(ok):
        if not ok:
            limpiar()
            if al_terminar:
                al_terminar(False, ruta_pdf)
            return
        orientacion = QPageLayout.Orientation.Landscape if horizontal else QPageLayout.Orientation.Portrait
        diseno = QPageLayout(QPageSize(QPageSize.PageSizeId.A4), orientacion,
                             QMarginsF(25.0, 15.0, 20.0, 20.0), QPageLayout.Unit.Millimeter)
        pagina.printToPdf(ruta_pdf, diseno)

    def al_imprimir(ruta, ok):
        limpiar()
        if al_terminar:
            al_terminar(ok, ruta)

    pagina.loadFinished.connect(al_cargar)
    pagina.pdfPrintingFinished.connect(al_imprimir)
    pagina.setUrl(QUrl.fromLocalFile(ruta_tmp))


def _buscar_libreoffice():
    candidatos = [shutil.which("soffice"), shutil.which("libreoffice")]
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        if base:
            candidatos.append(os.path.join(base, "LibreOffice", "program", "soffice.exe"))
    return next((c for c in candidatos if c and os.path.exists(c)), None)


def docx_a_pdf(ruta_docx, ruta_pdf=None):
    """Devuelve (ok, ruta_pdf o mensaje de error)."""
    ruta_docx = os.path.abspath(ruta_docx)
    ruta_pdf = os.path.abspath(ruta_pdf or os.path.splitext(ruta_docx)[0] + ".pdf")
    if not os.path.exists(ruta_docx):
        return False, f"No se encuentra el archivo:\n{ruta_docx}"

    # 1) Microsoft Word (lo que tienen casi todos los estudios)
    if sys.platform == "win32":
        try:
            import win32com.client  # pywin32
            import pythoncom
            pythoncom.CoInitialize()
            word = win32com.client.DispatchEx("Word.Application")
            word.Visible = False
            word.DisplayAlerts = 0
            try:
                doc = word.Documents.Open(ruta_docx, ReadOnly=True, AddToRecentFiles=False)
                doc.ExportAsFixedFormat(ruta_pdf, 17)  # 17 = wdExportFormatPDF
                doc.Close(False)
            finally:
                word.Quit()
            if os.path.exists(ruta_pdf):
                return True, ruta_pdf
        except Exception:
            pass  # sin Word o sin pywin32: probamos LibreOffice

    # 2) LibreOffice
    soffice = _buscar_libreoffice()
    if soffice:
        carpeta_tmp = tempfile.mkdtemp(prefix="iuser_lo_")
        try:
            flags = 0x08000000 if sys.platform == "win32" else 0  # sin ventana de consola
            subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", carpeta_tmp, ruta_docx],
                           check=True, timeout=120, capture_output=True, creationflags=flags)
            generado = os.path.join(carpeta_tmp, os.path.splitext(os.path.basename(ruta_docx))[0] + ".pdf")
            if os.path.exists(generado):
                shutil.move(generado, ruta_pdf)
                return True, ruta_pdf
        except (subprocess.SubprocessError, OSError):
            pass
        finally:
            shutil.rmtree(carpeta_tmp, ignore_errors=True)

    return False, ("No se pudo convertir a PDF. Hace falta Microsoft Word o LibreOffice (gratuito) instalado.\n"
                   "Mientras tanto, podés abrir el escrito en Word y usar Archivo → Guardar como → PDF.")
