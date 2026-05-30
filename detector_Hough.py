"""
CCOE v2.6 — Thread de Detecção via Hough Duplo.

Mudanças v2.6:
- Dupla detecção: globo/íris (1ª passagem) + pupila (2ª passagem)
- Buffer de 2 capturas por espiada — escolhe a mais nítida pelo laplaciano
- Pausa automática durante CENA2 (sem desperdício de CPU)
- Salva apenas 1 imagem por ciclo (na transição False→True)
- Mostra dois círculos no debug
"""

import threading
import time
import cv2
import os
import numpy as np
from datetime import datetime
from config import CONFIG

# Import do estado do renderer para checar o modo
ESTADO_CENA2 = "cena2"


def nitidez(img):
    """Laplaciano como métrica de nitidez — quanto maior, mais nítida."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img
    return cv2.Laplacian(gray, cv2.CV_64F).var()


class ThreadDeteccao(threading.Thread):
    def __init__(self, estado):
        super().__init__(name="ThreadDeteccao")
        self.estado = estado
        self.cap = None

        if CONFIG["salvar_olho"]:
            os.makedirs(CONFIG["pasta_olhos"], exist_ok=True)

        self._ultimo_ciclo = 0
        self._contagem_fps = 0
        self._tempo_fps = time.time()

        # Janela de busca
        self._candidato_1 = None     # primeira deteccao (nitidez, imagem)
        self._frame_busca = 0        # frames restantes na janela (0 = inativo)
        self._frames_janela = 3      # quantos frames adicionais buscar
        self._salvo_neste_ciclo = False

    def run(self):
        print("[Detecção] Iniciando câmera...")
        self.cap = cv2.VideoCapture(CONFIG["camera_index"])

        if not self.cap.isOpened():
            print(f"[Detecção] ERRO: Câmera {CONFIG['camera_index']} não encontrada.")
            self.estado.encerrar = True
            return

        w, h = CONFIG["resolucao_captura"]
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
        print(f"[Detecção] Câmera aberta. {w}x{h}")

        intervalo = CONFIG["intervalo_deteccao_ms"] / 1000.0

        while not self.estado.encerrar:
            # Pausa durante CENA2
            if hasattr(self.estado, '_modo_renderer') and \
               self.estado._modo_renderer == ESTADO_CENA2:
                time.sleep(0.1)
                continue

            agora = time.time()
            espera = intervalo - (agora - self._ultimo_ciclo)
            if espera > 0:
                time.sleep(espera)
            self._ultimo_ciclo = time.time()
            self._processar_frame()

            self._contagem_fps += 1
            if time.time() - self._tempo_fps >= 2.0:
                self.estado.fps_deteccao = self._contagem_fps / (time.time() - self._tempo_fps)
                self._contagem_fps = 0
                self._tempo_fps = time.time()

        if self.cap:
            self.cap.release()
        print("[Detecção] Encerrada.")

    def _processar_frame(self):
        ret, frame = self.cap.read()
        if not ret or frame is None:
            self.estado.atualizar_olho(False)
            return

        h_frame, w_frame = frame.shape[:2]

        # ROI limpa para captura / frame_debug para exibição
        if CONFIG.get("roi_ativo", False):
            x1 = int(CONFIG["roi_x1"] * w_frame)
            y1 = int(CONFIG["roi_y1"] * h_frame)
            x2 = int(CONFIG["roi_x2"] * w_frame)
            y2 = int(CONFIG["roi_y2"] * h_frame)
            roi_limpa = frame[y1:y2, x1:x2].copy()
            frame_debug = frame.copy()
            cv2.rectangle(frame_debug, (x1, y1), (x2, y2), (0, 0, 180), 1)
            roi_offset = (x1, y1)
        else:
            roi_limpa = frame.copy()
            frame_debug = frame.copy()
            roi_offset = (0, 0)

        h_roi, w_roi = roi_limpa.shape[:2]
        dw, dh = CONFIG["resolucao_deteccao"]
        pequeno = cv2.resize(roi_limpa, (dw, dh))
        gray = cv2.cvtColor(pequeno, cv2.COLOR_BGR2GRAY)
        gray_blur = cv2.GaussianBlur(gray, (9, 9), 2)

        globo, pupila = self._detectar_duplo(gray, gray_blur, dw, dh)

        scale_x = w_roi / dw
        scale_y = h_roi / dh

        # Desenha os dois circulos no debug
        if globo is not None:
            cx_g = int(globo[0] * scale_x) + roi_offset[0]
            cy_g = int(globo[1] * scale_y) + roi_offset[1]
            r_g  = int(globo[2] * max(scale_x, scale_y))
            cv2.circle(frame_debug, (cx_g, cy_g), r_g, (255, 140, 0), 2)

        if pupila is not None:
            cx_p = int(pupila[0] * scale_x) + roi_offset[0]
            cy_p = int(pupila[1] * scale_y) + roi_offset[1]
            r_p  = int(pupila[2] * max(scale_x, scale_y))
            cv2.circle(frame_debug, (cx_p, cy_p), r_p, (0, 255, 80), 2)
            cv2.circle(frame_debug, (cx_p, cy_p), 3, (0, 255, 80), -1)

        # deteccao_dupla = True  → exige globo + pupila (mais preciso)
        # deteccao_dupla = False → basta o globo (mais sensivel)
        if CONFIG.get("deteccao_dupla", True):
            olho_confirmado = pupila is not None
        else:
            olho_confirmado = globo is not None

        if olho_confirmado:
            imagem_recortada = self._recortar_no_globo(roi_limpa, globo, dw, dh)
            n = nitidez(imagem_recortada)

            if self._candidato_1 is None:
                # Primeira deteccao — inicia janela de busca
                self._candidato_1 = (n, imagem_recortada)
                self._frame_busca = self._frames_janela
                self._salvo_neste_ciclo = False
                print("[Deteccao] Candidato 1 encontrado, iniciando janela de busca")
                self.estado.atualizar_olho(False, frame_camera=frame_debug)

            elif self._frame_busca > 0:
                # Candidato 2 encontrado dentro da janela — compara nitidez
                if n > self._candidato_1[0]:
                    melhor = (n, imagem_recortada)
                    print(f"[Deteccao] Candidato 2 mais nitido ({n:.1f} > {self._candidato_1[0]:.1f})")
                else:
                    melhor = self._candidato_1
                    print(f"[Deteccao] Candidato 1 mais nitido ({self._candidato_1[0]:.1f} >= {n:.1f})")

                if CONFIG["salvar_olho"] and not self._salvo_neste_ciclo:
                    self._salvar_olho(melhor[1])
                    self._salvo_neste_ciclo = True

                self._candidato_1 = None
                self._frame_busca = 0
                self.estado.atualizar_olho(True, imagem=melhor[1],
                                           frame_camera=frame_debug)

        else:
            if self._frame_busca > 0:
                # Sem deteccao neste frame — decrementa janela
                self._frame_busca -= 1
                if self._frame_busca == 0:
                    # Janela esgotada sem candidato 2 — descarta
                    print("[Deteccao] Janela encerrada sem segundo candidato — descartando")
                    self._candidato_1 = None
                    self._salvo_neste_ciclo = False
            self.estado.atualizar_olho(False, frame_camera=frame_debug)

    def _recortar_no_globo(self, roi_limpa, globo, dw, dh):
        """
        Recorta um quadrado centralizado no globo ocular detectado.
        Tamanho do recorte = 2.5x o raio do globo (inclui sobrancelha e canto do olho).
        Se o recorte sair da imagem, centraliza o que for possivel.
        """
        h_roi, w_roi = roi_limpa.shape[:2]
        scale_x = w_roi / dw
        scale_y = h_roi / dh

        # Centro e raio do globo em coordenadas da ROI original
        cx = int(globo[0] * scale_x)
        cy = int(globo[1] * scale_y)
        r  = int(globo[2] * max(scale_x, scale_y))

        # Tamanho do recorte: 2.5x o raio → lado do quadrado
        lado = int(r * CONFIG.get("olho_recorte_fator", 2.5))
        lado = max(lado, 40)  # minimo razoavel

        x1 = max(0, cx - lado // 2)
        y1 = max(0, cy - lado // 2)
        x2 = min(w_roi, x1 + lado)
        y2 = min(h_roi, y1 + lado)

        recorte = roi_limpa[y1:y2, x1:x2]

        # Garante quadrado mesmo nas bordas (pad com preto)
        h_r, w_r = recorte.shape[:2]
        if h_r != lado or w_r != lado:
            padded = np.zeros((lado, lado, 3), dtype=np.uint8)
            padded[:h_r, :w_r] = recorte
            recorte = padded

        return recorte

    def _detectar_duplo(self, gray, gray_blur, dw, dh):
        """
        1ª passagem: raio grande → globo/íris
        2ª passagem: raio menor dentro do globo → pupila escura
        """
        # 1ª passagem
        circ1 = cv2.HoughCircles(
            gray_blur, cv2.HOUGH_GRADIENT, dp=1,
            minDist=dw // 2,
            param1=CONFIG["hough_param1"],
            param2=CONFIG["hough_param2"],
            minRadius=CONFIG["hough_raio_min"],
            maxRadius=CONFIG["hough_raio_max"]
        )

        if circ1 is None:
            return None, None

        # Escolhe o círculo mais central
        cx_img, cy_img = dw // 2, dh // 2
        margem = CONFIG["hough_margem_centro"]
        zona_w = int(dw * (1.0 - margem))
        zona_h = int(dh * (1.0 - margem))

        globo = None
        for c in np.round(circ1[0]).astype("int"):
            if abs(c[0] - cx_img) <= zona_w // 2 and \
               abs(c[1] - cy_img) <= zona_h // 2:
                globo = tuple(c)
                break

        if globo is None:
            return None, None

        cx_g, cy_g, r_g = globo
        r_min_p = max(2, r_g // 4)
        r_max_p = max(r_min_p + 2, r_g // 2)

        # 2ª passagem — pupila
        circ2 = cv2.HoughCircles(
            gray_blur, cv2.HOUGH_GRADIENT, dp=1,
            minDist=dw // 2,
            param1=CONFIG["hough_param1"],
            param2=max(5, CONFIG["hough_param2"] - 5),
            minRadius=r_min_p,
            maxRadius=r_max_p
        )

        pupila = None
        if circ2 is not None:
            for c2 in np.round(circ2[0]).astype("int"):
                dist = np.sqrt((c2[0] - cx_g)**2 + (c2[1] - cy_g)**2)
                if dist < r_g:
                    mascara = np.zeros(gray.shape, dtype=np.uint8)
                    cv2.circle(mascara, (c2[0], c2[1]), c2[2], 255, -1)
                    brilho = cv2.mean(gray, mask=mascara)[0]
                    if brilho < CONFIG["hough_brilho_max_pupila"]:
                        pupila = tuple(c2)
                        break

        return globo, pupila

    def _salvar_olho(self, imagem):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        nome = os.path.join(CONFIG["pasta_olhos"], f"olho_{ts}.png")
        cv2.imwrite(nome, imagem)
        self.estado.total_olhos_salvos += 1
        print(f"[Deteccao] Salvo: {nome}")