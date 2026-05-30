"""
CCOE v2.6 — Estado compartilhado entre threads.
"""

import threading
import time


class EstadoCompartilhado:
    def __init__(self):
        self._lock = threading.Lock()

        self._olho_detectado = False
        self._imagem_olho = None
        self._ultimo_frame_camera = None
        self._ultimo_rect_olho = None
        self._frame_calibracao = None
        self._timestamp_deteccao = 0

        # Modo do renderer — lido pelo detector para pausar durante CENA2
        self._modo_renderer = "cena1"

        self.encerrar = False
        self.fps_deteccao = 0
        self.fps_renderizacao = 0
        self.total_olhos_salvos = 0

    @property
    def olho_detectado(self):
        with self._lock:
            return self._olho_detectado

    @property
    def imagem_olho(self):
        with self._lock:
            return self._imagem_olho

    @property
    def ultimo_frame_camera(self):
        with self._lock:
            return self._ultimo_frame_camera

    @property
    def ultimo_rect_olho(self):
        with self._lock:
            return self._ultimo_rect_olho

    @property
    def frame_calibracao(self):
        with self._lock:
            return self._frame_calibracao

    @property
    def modo_renderer(self):
        with self._lock:
            return self._modo_renderer

    @modo_renderer.setter
    def modo_renderer(self, valor):
        with self._lock:
            self._modo_renderer = valor

    def atualizar_olho(self, detectado, imagem=None, frame_camera=None,
                       rect_olho=None, frame_calibracao=None):
        with self._lock:
            self._olho_detectado = detectado
            if imagem is not None:
                self._imagem_olho = imagem.copy()
            if frame_camera is not None:
                self._ultimo_frame_camera = frame_camera.copy()
            if rect_olho is not None:
                self._ultimo_rect_olho = rect_olho
            elif not detectado:
                self._ultimo_rect_olho = None
            if frame_calibracao is not None:
                self._frame_calibracao = frame_calibracao.copy()
            if detectado:
                self._timestamp_deteccao = time.time()

    def resetar_deteccao(self):
        with self._lock:
            self._olho_detectado = False
            self._imagem_olho = None
