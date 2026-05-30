"""
CCOE — Calibrador de ROI da Camera
Define a zona de busca onde o detector Hough vai procurar o olho.
O recorte final da imagem e feito dinamicamente centrado no globo detectado.

Controles:
  Clique e arraste   desenha o retangulo livremente
  ENTER              salva no config.py
  R                  reset
  Q / ESC            sair sem salvar
"""

import cv2
import numpy as np
import re
import sys
from config import CONFIG

CONFIG_PATH = "config.py"

# Estado do mouse
desenhando = False
ponto_inicio = None
ponto_fim = None


def atualizar_config(x1f, y1f, x2f, y2f):
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        conteudo = f.read()
    conteudo = re.sub(r'"roi_x1"\s*:.*', f'"roi_x1": {x1f:.4f},', conteudo, flags=re.MULTILINE)
    conteudo = re.sub(r'"roi_y1"\s*:.*', f'"roi_y1": {y1f:.4f},', conteudo, flags=re.MULTILINE)
    conteudo = re.sub(r'"roi_x2"\s*:.*', f'"roi_x2": {x2f:.4f},', conteudo, flags=re.MULTILINE)
    conteudo = re.sub(r'"roi_y2"\s*:.*', f'"roi_y2": {y2f:.4f},', conteudo, flags=re.MULTILINE)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        f.write(conteudo)
    print(f"[ROI] Salvo -> x1={x1f:.3f} y1={y1f:.3f} x2={x2f:.3f} y2={y2f:.3f}")


def mouse_callback(evento, x, y, flags, param):
    global desenhando, ponto_inicio, ponto_fim
    if evento == cv2.EVENT_LBUTTONDOWN:
        desenhando = True
        ponto_inicio = (x, y)
        ponto_fim = (x, y)
    elif evento == cv2.EVENT_MOUSEMOVE and desenhando:
        ponto_fim = (x, y)
    elif evento == cv2.EVENT_LBUTTONUP:
        desenhando = False
        ponto_fim = (x, y)


def get_rect_normalizado():
    """Retorna (x1,y1,x2,y2) sempre com x1<x2 e y1<y2."""
    if ponto_inicio is None or ponto_fim is None:
        return None
    x1 = min(ponto_inicio[0], ponto_fim[0])
    y1 = min(ponto_inicio[1], ponto_fim[1])
    x2 = max(ponto_inicio[0], ponto_fim[0])
    y2 = max(ponto_inicio[1], ponto_fim[1])
    if x2 - x1 < 10 or y2 - y1 < 10:
        return None
    return (x1, y1, x2, y2)


def desenhar_overlay(frame, sw, sh):
    display = frame.copy()

    # ROI atual salva no config (referencia em azul)
    rx1 = int(CONFIG["roi_x1"] * sw)
    ry1 = int(CONFIG["roi_y1"] * sh)
    rx2 = int(CONFIG["roi_x2"] * sw)
    ry2 = int(CONFIG["roi_y2"] * sh)
    cv2.rectangle(display, (rx1, ry1), (rx2, ry2), (180, 80, 80), 1)
    cv2.putText(display, "zona atual", (rx1 + 4, ry1 + 14),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180, 80, 80), 1)

    rect = get_rect_normalizado()
    if rect is not None:
        x1, y1, x2, y2 = rect
        w = x2 - x1
        h = y2 - y1
        cv2.rectangle(display, (x1, y1), (x2, y2), (0, 220, 80), 2)
        cv2.putText(display, f"{w} x {h}",
                    (x1, max(14, y1 - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 220, 80), 1)
        cv2.putText(display,
                    "Esta e a zona de busca do detector.",
                    (x1, y2 + 16),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 200, 80), 1)
        cv2.putText(display,
                    "O recorte final sera centralizado no olho detectado dentro dela.",
                    (x1, y2 + 32),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 200, 80), 1)

    instrucoes = [
        "Arraste: desenha zona de busca livremente",
        "ENTER: salvar  R: reset  Q: sair",
    ]
    for i, txt in enumerate(instrucoes):
        cv2.putText(display, txt,
                    (10, sh - 10 - (len(instrucoes) - 1 - i) * 18),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, (180, 180, 180), 1)
    return display


def main():
    global ponto_inicio, ponto_fim

    cap = cv2.VideoCapture(CONFIG["camera_index"])
    if not cap.isOpened():
        print(f"ERRO: Camera {CONFIG['camera_index']} nao encontrada.")
        sys.exit(1)

    SW, SH = 960, 720
    cv2.namedWindow("Calibrador ROI", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("Calibrador ROI", SW, SH)
    cv2.setMouseCallback("Calibrador ROI", mouse_callback)

    print("[ROI] Arraste para definir a zona de busca do olho.")
    print("[ROI] Dica: cubra apenas a area do buraquinho da caixa.")

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        frame_show = cv2.resize(frame, (SW, SH))
        display = desenhar_overlay(frame_show, SW, SH)
        cv2.imshow("Calibrador ROI", display)

        tecla = cv2.waitKey(30) & 0xFF

        if tecla == ord('r'):
            ponto_inicio = None
            ponto_fim = None
            print("[ROI] Reset.")

        elif tecla == 13:  # ENTER
            rect = get_rect_normalizado()
            if rect is None:
                print("[ROI] Desenhe um retangulo primeiro.")
            else:
                x1, y1, x2, y2 = rect
                atualizar_config(x1/SW, y1/SH, x2/SW, y2/SH)
                conf = display.copy()
                cv2.putText(conf, "SALVO!", (SW//2 - 60, SH//2),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 220, 80), 3)
                cv2.imshow("Calibrador ROI", conf)
                cv2.waitKey(1500)
                break

        elif tecla in (ord('q'), 27):
            print("[ROI] Saindo sem salvar.")
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()