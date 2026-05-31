"""
CCOE v2.4.3 — Thread de Renderizacao.

Logica da mascara:
  - Mascara e um video branco com elipse preta sobre o olho da mulher
  - Branco na mascara = video da cena 2 aparece
  - Preto na mascara = buraco no video da cena 2
  - Borda suavizada = transicao gradual entre video e camada de baixo

Composicao em camadas:
  1. background
  2. olho do visitante
  3. video cena 2 com buraco suavizado pela mascara

Ordem visual para o visitante:
  video cena 2 com buraco > olho visitante > background
"""

import threading
import time
import cv2
import numpy as np
import os
from config import CONFIG


ESTADO_CENA1 = "cena1"
ESTADO_CENA2 = "cena2"

# Centro da elipse na mascara original (1280x720)
# Detectado automaticamente: elipse preta centrada em (727, 303)
MASCARA_CENTRO_X = 727
MASCARA_CENTRO_Y = 303


class ThreadRenderizacao(threading.Thread):
    def __init__(self, estado):
        super().__init__(name="ThreadRenderizacao")
        self.estado = estado

        self.w, self.h = CONFIG["resolucao_saida"]
        self._frame_intervalo = 1.0 / CONFIG["fps_renderizacao"]

        self._cap_cena1 = None
        self._cap_cena2 = None
        self._cap_mascara = None

        self._modo = ESTADO_CENA1
        self.estado.modo_renderer = ESTADO_CENA1

        self._olho_congelado = None
        self._frame_count_cena2 = 0
        self._total_frames_cena2 = 0

        self._contagem_fps = 0
        self._tempo_fps = time.time()

    def run(self):
        print("[Renderizacao] Abrindo janelas...")

        cv2.namedWindow(CONFIG["nome_janela"], cv2.WINDOW_NORMAL)
        cv2.resizeWindow(CONFIG["nome_janela"], self.w, self.h)
        cv2.moveWindow(CONFIG["nome_janela"], *CONFIG["janela_projetor_pos"])

        if CONFIG["fullscreen"]:
            cv2.setWindowProperty(
                CONFIG["nome_janela"],
                cv2.WND_PROP_FULLSCREEN,
                cv2.WINDOW_FULLSCREEN
            )

        if CONFIG["mostrar_janela_camera"]:
            dw, dh = CONFIG["resolucao_camera_debug"]
            cv2.namedWindow(CONFIG["nome_janela_camera"], cv2.WINDOW_NORMAL)
            cv2.resizeWindow(CONFIG["nome_janela_camera"], dw, dh)
            cv2.moveWindow(CONFIG["nome_janela_camera"], *CONFIG["janela_camera_pos"])

        self._cap_cena1 = self._abrir_video(CONFIG["cena1_video"])
        self._cap_cena2 = self._abrir_video(CONFIG["cena2_video"])
        self._cap_mascara = self._abrir_video(CONFIG["mascara_alpha_video"])

        print(f"[Renderizacao] Cena 1: {'OK' if self._cap_cena1 else 'fallback cor'}")
        print(f"[Renderizacao] Cena 2: {'OK' if self._cap_cena2 else 'fallback cor'}")
        print(f"[Renderizacao] Mascara: {'OK' if self._cap_mascara else 'nao encontrada'}")

        ultimo = time.time()

        while not self.estado.encerrar:
            agora = time.time()

            if agora - ultimo < self._frame_intervalo:
                time.sleep(self._frame_intervalo - (agora - ultimo))

            ultimo = time.time()

            if self._modo == ESTADO_CENA1:
                frame_final = self._tick_cena1()
            else:
                frame_final = self._tick_cena2()

            if frame_final is not None:
                frame_final = self._desenhar_hud(frame_final)
                cv2.imshow(CONFIG["nome_janela"], frame_final)

            if CONFIG["mostrar_janela_camera"]:
                fc = self.estado.ultimo_frame_camera

                if fc is not None:
                    dw, dh = CONFIG["resolucao_camera_debug"]
                    fd = cv2.resize(fc, (dw, dh))
                    self._hud_camera(fd)
                    cv2.imshow(CONFIG["nome_janela_camera"], fd)

            if CONFIG.get("calibracao_ativa", False):
                fcal = self.estado.frame_calibracao

                if fcal is not None:
                    cv2.imshow("Calibracao", fcal)

            tecla = cv2.waitKey(1) & 0xFF

            if tecla == ord("q"):
                self.estado.encerrar = True
                break

            self._contagem_fps += 1

            if time.time() - self._tempo_fps >= 2.0:
                self.estado.fps_renderizacao = (
                    self._contagem_fps / (time.time() - self._tempo_fps)
                )
                self._contagem_fps = 0
                self._tempo_fps = time.time()

        cv2.destroyAllWindows()

        for cap in [self._cap_cena1, self._cap_cena2, self._cap_mascara]:
            if cap:
                cap.release()

        print("[Renderizacao] Encerrada.")

    # ------------------------------------------------------------------ #
    #  Maquina de estados
    # ------------------------------------------------------------------ #

    def _tick_cena1(self):
        frame = self._ler_frame_video(
            self._cap_cena1,
            CONFIG["cena1_cor"],
            loop=True
        )

        img_olho = self.estado.imagem_olho

        if img_olho is not None and self.estado.olho_detectado:
            self._olho_congelado = img_olho.copy()
            self._entrar_cena2()
            print("[Renderizacao] Olho detectado -> CENA 2")

        return frame

    def _tick_cena2(self):
        if self._cap_cena2 is None or not self._cap_cena2.isOpened():
            return self._ler_frame_video(None, CONFIG["cena2_cor"], loop=False)

        ret, frame_cena2 = self._cap_cena2.read()

        if not ret:
            print("[Renderizacao] Cena 2 concluida -> CENA 1")
            self._entrar_cena1()

            return self._ler_frame_video(
                self._cap_cena1,
                CONFIG["cena1_cor"],
                loop=True
            )

        self._frame_count_cena2 += 1
        frame_cena2 = cv2.resize(frame_cena2, (self.w, self.h))

        if self._olho_congelado is not None:
            frame_cena2 = self._compor_olho(
                frame_cena2,
                self._olho_congelado
            )

        return frame_cena2

    def _entrar_cena2(self):
        self._modo = ESTADO_CENA2
        self.estado.modo_renderer = ESTADO_CENA2
        self._frame_count_cena2 = 0

        if self._cap_cena2:
            self._cap_cena2.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self._total_frames_cena2 = int(
                self._cap_cena2.get(cv2.CAP_PROP_FRAME_COUNT)
            )

        if self._cap_mascara:
            self._cap_mascara.set(cv2.CAP_PROP_POS_FRAMES, 0)

    def _entrar_cena1(self):
        self._modo = ESTADO_CENA1
        self.estado.modo_renderer = ESTADO_CENA1
        self._olho_congelado = None
        self.estado.resetar_deteccao()

    # ------------------------------------------------------------------ #
    #  Composicao com furo suavizado
    # ------------------------------------------------------------------ #

    def _compor_olho(self, frame_video2, olho_img):
        """
        Composicao correta com buraco suavizado.

        Ordem das camadas:
          1. background
          2. olho do visitante
          3. video da cena 2

        Logica:
          - o resultado começa como video da cena 2
          - a mascara preta define onde existe buraco
          - o buraco e suavizado nas bordas
          - somente dentro do buraco aparece a camada de baixo
        """

        tw, th = CONFIG["olho_tamanho"]

        # Espelha horizontalmente o olho do visitante
        olho_flip = cv2.flip(olho_img, 1)

        # Redimensiona o olho
        olho = cv2.resize(
            olho_flip,
            (tw, th),
            interpolation=cv2.INTER_CUBIC
        )

        # Posicao do olho:
        # usa calibracao se existir; senao usa centro da elipse da mascara
        cx = (
            CONFIG["olho_posicao_x"]
            if CONFIG["olho_posicao_x"] is not None
            else MASCARA_CENTRO_X
        )

        cy = (
            CONFIG["olho_posicao_y"]
            if CONFIG["olho_posicao_y"] is not None
            else MASCARA_CENTRO_Y
        )

        # Ajusta coordenadas caso a resolucao de saida nao seja 1280x720
        if self.w != 1280 or self.h != 720:
            cx = int(cx * self.w / 1280)
            cy = int(cy * self.h / 720)

        x1 = max(0, cx - tw // 2)
        y1 = max(0, cy - th // 2)
        x2 = min(self.w, x1 + tw)
        y2 = min(self.h, y1 + th)

        ow = x2 - x1
        oh = y2 - y1

        # Se nao houver mascara, nao ha buraco.
        # Nesse caso, mostra apenas o video da cena 2.
        if self._cap_mascara is None or not self._cap_mascara.isOpened():
            return frame_video2.copy()

        ret, frame_mask = self._cap_mascara.read()

        if not ret:
            return frame_video2.copy()

        # Redimensiona mascara para a resolucao de saida
        frame_mask = cv2.resize(frame_mask, (self.w, self.h))

        # Converte mascara para tons de cinza
        mask_gray = cv2.cvtColor(frame_mask, cv2.COLOR_BGR2GRAY)

        # -------------------------------------------------------------- #
        # Mascara do FURO
        # -------------------------------------------------------------- #
        # Na mascara original:
        #   preto  = furo
        #   branco = video
        #
        # Aqui:
        #   alpha_furo = 1 onde aparece background + olho
        #   alpha_furo = 0 onde aparece video da cena 2
        # -------------------------------------------------------------- #

        furo_binario = (mask_gray < 128).astype(np.float32)

        # -------------------------------------------------------------- #
        # Suavizacao da borda do furo
        # -------------------------------------------------------------- #
        # Quanto maior o valor, mais largo e suave fica o degradê.
        #
        # Sugestoes:
        #   9   = suavizacao leve
        #   15  = suave discreto
        #   21  = suave medio
        #   31  = suave mais perceptivel
        #
        # Se o olho parecer "por cima", diminua este valor.
        # -------------------------------------------------------------- #

        blur_size = CONFIG.get("mascara_blur", 15)

        if blur_size % 2 == 0:
            blur_size += 1

        alpha_furo = cv2.GaussianBlur(
            furo_binario,
            (blur_size, blur_size),
            0
        )

        alpha_furo = np.clip(alpha_furo, 0.0, 1.0)

        alpha_furo_3 = np.dstack([
            alpha_furo,
            alpha_furo,
            alpha_furo
        ])

        # -------------------------------------------------------------- #
        # Camada de baixo: background + olho
        # -------------------------------------------------------------- #

        camada_baixo = np.zeros((self.h, self.w, 3), dtype=np.float32)

        # Cor de fundo definida no config; se nao existir, usa preto.
        # Importante: OpenCV usa BGR, nao RGB.
        background_cor = CONFIG.get("background_cor", (210, 210, 210))
        camada_baixo[:] = background_cor

        # Coloca o olho somente na camada de baixo
        camada_baixo[y1:y2, x1:x2] = olho[:oh, :ow].astype(np.float32)

        # -------------------------------------------------------------- #
        # Camada principal: video da cena 2
        # -------------------------------------------------------------- #

        video_f = frame_video2.astype(np.float32)

        # -------------------------------------------------------------- #
        # Composicao final
        # -------------------------------------------------------------- #
        # Onde alpha_furo = 0:
        #   aparece video da cena 2
        #
        # Onde alpha_furo = 1:
        #   aparece camada de baixo
        #
        # Onde alpha_furo esta entre 0 e 1:
        #   borda suave do buraco
        # -------------------------------------------------------------- #

        resultado = (
            (1.0 - alpha_furo_3) * video_f
            + alpha_furo_3 * camada_baixo
        )

        return np.clip(resultado, 0, 255).astype(np.uint8)

    # ------------------------------------------------------------------ #
    #  Utilitarios
    # ------------------------------------------------------------------ #

    def _ler_frame_video(self, cap, cor_fallback, loop=False):
        frame = np.zeros((self.h, self.w, 3), dtype=np.uint8)

        if cap is not None and cap.isOpened():
            ret, f = cap.read()

            if not ret and loop:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, f = cap.read()

            if ret:
                return cv2.resize(f, (self.w, self.h))

        frame[:] = cor_fallback
        return frame

    def _abrir_video(self, caminho):
        if not caminho or not os.path.exists(caminho):
            return None

        cap = cv2.VideoCapture(caminho)

        return cap if cap.isOpened() else None

    # ------------------------------------------------------------------ #
    #  HUDs
    # ------------------------------------------------------------------ #

    def _desenhar_hud(self, frame):
        status = "CENA 2 corte" if self._modo == ESTADO_CENA2 else "CENA 1 aguardando"
        cor = (0, 220, 80) if self._modo == ESTADO_CENA2 else (80, 80, 80)

        cv2.putText(
            frame,
            status,
            (12, 28),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            cor,
            2
        )

        cv2.putText(
            frame,
            "Q sair",
            (12, self.h - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.38,
            (50, 50, 50),
            1
        )

        return frame

    def _hud_camera(self, frame):
        status = "DETECTADO" if self.estado.olho_detectado else "buscando..."
        cor = (0, 255, 100) if self.estado.olho_detectado else (100, 100, 100)

        cv2.putText(
            frame,
            status,
            (8, 22),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            cor,
            2
        )

        info = (
            f"Det {self.estado.fps_deteccao:.1f}fps  "
            f"Render {self.estado.fps_renderizacao:.1f}fps  "
            f"Salvos: {self.estado.total_olhos_salvos}"
        )

        cv2.putText(
            frame,
            info,
            (8, frame.shape[0] - 8),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.38,
            (160, 160, 160),
            1
        )