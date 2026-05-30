"""
CCOE — Calibrador de Posição do Olho
Clique para posicionar o centro. Roda do mouse para ajustar o tamanho.

Controles:
  ← → / A D     navegar frame a frame
  [ ]            pular 10 frames
  Clique         posiciona o centro do retângulo
  Roda cima/baixo  aumenta/diminui o tamanho (proporção 4:3 mantida)
  ENTER          salva no config.py
  R              reset
  Q / ESC        sair sem salvar
"""

import cv2
import numpy as np
import re, sys, os

VIDEO_PATH = "cenas/cena2.mp4"
CONFIG_PATH = "config.py"
PROPORCAO_W = 4
PROPORCAO_H = 3
TAMANHO_INICIAL = 200   # largura inicial em px

centro = None           # (x, y)
tamanho_w = TAMANHO_INICIAL


def get_rect():
    if centro is None:
        return None
    w = tamanho_w
    h = int(w * PROPORCAO_H / PROPORCAO_W)
    x = centro[0] - w // 2
    y = centro[1] - h // 2
    return (x, y, w, h)


def atualizar_config(cx, cy, w, h):
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        conteudo = f.read()
    conteudo = re.sub(r'"olho_posicao_x"\s*:.*', f'"olho_posicao_x": {cx},', conteudo, flags=re.MULTILINE)
    conteudo = re.sub(r'"olho_posicao_y"\s*:.*', f'"olho_posicao_y": {cy},', conteudo, flags=re.MULTILINE)
    conteudo = re.sub(r'"olho_tamanho"\s*:.*', f'"olho_tamanho": ({w}, {h}),', conteudo, flags=re.MULTILINE)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        f.write(conteudo)
    print(f"[Calibrador] Salvo → centro ({cx}, {cy})  tamanho ({w} x {h})")


def mouse_callback(evento, x, y, flags, param):
    global centro, tamanho_w
    if evento == cv2.EVENT_LBUTTONDOWN:
        centro = (x, y)
    elif evento == cv2.EVENT_MOUSEWHEEL:
        passo = 10
        if flags > 0:
            tamanho_w = min(tamanho_w + passo, 1200)
        else:
            tamanho_w = max(tamanho_w - passo, 40)


def desenhar_overlay(frame, saida_w, saida_h):
    display = frame.copy()

    # Grade de terços
    for i in [1, 2]:
        cv2.line(display, (saida_w * i // 3, 0), (saida_w * i // 3, saida_h), (40, 40, 40), 1)
        cv2.line(display, (0, saida_h * i // 3), (saida_w, saida_h * i // 3), (40, 40, 40), 1)

    rect = get_rect()
    if rect is not None:
        x, y, w, h = rect
        cx, cy = centro

        # Retângulo
        cv2.rectangle(display, (x, y), (x + w, y + h), (0, 220, 80), 2)

        # Cruz no centro
        cv2.line(display, (cx - 15, cy), (cx + 15, cy), (0, 220, 80), 2)
        cv2.line(display, (cx, cy - 15), (cx, cy + 15), (0, 220, 80), 2)

        # Info
        cv2.putText(display, f"centro ({cx}, {cy})  |  {w} x {h}",
                    (x, max(16, y - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.52, (0, 220, 80), 1)

    # Instruções
    linhas = [
        "Clique: posiciona centro",
        "Roda mouse: tamanho",
        "← →: frame  [ ]: x10",
        "ENTER: salvar  R: reset  Q: sair",
    ]
    for i, txt in enumerate(linhas):
        cv2.putText(display, txt,
                    (10, saida_h - 12 - (len(linhas) - 1 - i) * 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, (180, 180, 180), 1)

    return display


def main():
    global centro, tamanho_w

    if not os.path.exists(VIDEO_PATH):
        print(f"ERRO: '{VIDEO_PATH}' não encontrado. Execute na pasta do projeto.")
        sys.exit(1)

    cap = cv2.VideoCapture(VIDEO_PATH)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    fh = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"[Calibrador] {fw}x{fh} | {total} frames")

    SAIDA_W, SAIDA_H = 1280, 720
    cv2.namedWindow("Calibrador", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("Calibrador", SAIDA_W, SAIDA_H)
    cv2.setMouseCallback("Calibrador", mouse_callback)

    frame_atual = 0
    frame_img = None

    def ir_para(n):
        nonlocal frame_atual, frame_img
        frame_atual = max(0, min(n, total - 1))
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_atual)
        ret, f = cap.read()
        if ret:
            frame_img = cv2.resize(f, (SAIDA_W, SAIDA_H))

    ir_para(0)

    while True:
        if frame_img is None:
            break

        display = desenhar_overlay(frame_img, SAIDA_W, SAIDA_H)
        cv2.putText(display, f"Frame {frame_atual}/{total - 1}",
                    (SAIDA_W - 200, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.52, (140, 140, 140), 1)

        cv2.imshow("Calibrador", display)
        tecla = cv2.waitKey(30) & 0xFF

        if tecla in (83, ord('d')):     ir_para(frame_atual + 1)
        elif tecla in (81, ord('a')):   ir_para(frame_atual - 1)
        elif tecla == ord(']'):         ir_para(frame_atual + 10)
        elif tecla == ord('['):         ir_para(frame_atual - 10)
        elif tecla == ord('r'):
            centro = None
            tamanho_w = TAMANHO_INICIAL
            print("[Calibrador] Reset.")
        elif tecla == 13:  # ENTER
            rect = get_rect()
            if rect is None:
                print("[Calibrador] Clique primeiro para posicionar.")
            else:
                x, y, w, h = rect
                cx, cy = centro
                atualizar_config(cx, cy, w, h)
                conf = display.copy()
                cv2.putText(conf, "SALVO!",
                            (SAIDA_W // 2 - 60, SAIDA_H // 2),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 220, 80), 3)
                cv2.imshow("Calibrador", conf)
                cv2.waitKey(1500)
                break
        elif tecla in (ord('q'), 27):
            print("[Calibrador] Saindo sem salvar.")
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
