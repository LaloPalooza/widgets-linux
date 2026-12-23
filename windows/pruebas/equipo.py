"""Qué ofrece la máquina Windows de pruebas: versión, pantalla y una captura del escritorio."""
import platform
import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QGuiApplication

app = QGuiApplication(sys.argv)
p = app.primaryScreen()
Path("salida").mkdir(exist_ok=True)
print(platform.platform(), "|", p.name(), p.geometry(), p.devicePixelRatio())
print("captura", p.grabWindow(0).save("salida/escritorio.png"))
QTimer.singleShot(200, app.quit)
app.exec()
