"""Thread que roda os testes de rede sem travar a janela."""
import threading

from PyQt6.QtCore import QThread, pyqtSignal

from netprobe import run_all


class NetWorker(QThread):
    progress = pyqtSignal(str, str, object)   # chave do passo, estado, dados
    finished_report = pyqtSignal(object)

    def __init__(self, with_speed, parent=None, quick=False):
        super().__init__(parent)
        self.with_speed, self.quick = with_speed, quick
        self.cancel = threading.Event()

    def run(self):
        rep = run_all(lambda k, s, d: self.progress.emit(k, s, d), with_speed=self.with_speed, cancel=self.cancel, quick=self.quick)
        self.finished_report.emit(rep)

    def stop(self):
        self.cancel.set()
