"""
CCOE — Calibrador de Deteccao Hough
Duas janelas: configuracoes (sliders) + camera (feed ao vivo).
ENTER salva no config.py, Q sai sem salvar.
"""

import cv2
import numpy as np
import re
import sys
from config import CONFIG

CONFIG_PATH = "config.py"

params = {
    "raio_min":   CONFIG["hough_raio_min"],
    "raio_max":   CONFIG["hough_raio_max"],
    "param1":     CONFIG["hough_param1"],
    "param2":     CONFIG["hough_param2"],
    "brilho_max": CONFIG["hough_brilho_max_pupila"],
    "margem":     int(CONFIG["hough_margem_centro"] * 100),
}

WIN_CAM  = "Camera"
WIN_CFG  = "Configuracoes"
CAM_W, CAM_H = 640, 480
CFG_W, CFG_H = 520, 600


def atualizar_config(p):
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        txt = f.read()
    txt = re.sub(r'"hough_raio_min"\s*:.*',        f'"hough_raio_min": {p["raio_min"]},',           txt, flags=re.MULTILINE)
    txt = re.sub(r'"hough_raio_max"\s*:.*',        f'"hough_raio_max": {p["raio_max"]},',           txt, flags=re.MULTILINE)
    txt = re.sub(r'"hough_param1"\s*:.*',          f'"hough_param1": {p["param1"]},',               txt, flags=re.MULTILINE)
    txt = re.sub(r'"hough_param2"\s*:.*',          f'"hough_param2": {p["param2"]},',               txt, flags=re.MULTILINE)
    txt = re.sub(r'"hough_brilho_max_pupila"\s*:.*',f'"hough_brilho_max_pupila": {p["brilho_max"]},',txt, flags=re.MULTILINE)
    txt = re.sub(r'"hough_margem_centro"\s*:.*',   f'"hough_margem_centro": {p["margem"]/100:.2f},', txt, flags=re.MULTILINE)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        f.write(txt)
    print(f"[Deteccao] Salvo: {p}")


def detectar_duplo(gray, gray_blur, dw, dh, p):
    circ1 = cv2.HoughCircles(
        gray_blur, cv2.HOUGH_GRADIENT, dp=1,
        minDist=dw // 2,
        param1=p["param1"], param2=p["param2"],
        minRadius=p["raio_min"], maxRadius=p["raio_max"]
    )
    if circ1 is None:
        return None, None

    globo = tuple(np.round(circ1[0, 0]).astype("int"))
    cx_g, cy_g, r_g = globo
    r_min_p = max(2, r_g // 4)
    r_max_p = max(r_min_p + 2, r_g // 2)

    circ2 = cv2.HoughCircles(
        gray_blur, cv2.HOUGH_GRADIENT, dp=1,
        minDist=dw // 2,
        param1=p["param1"], param2=max(5, p["param2"] - 5),
        minRadius=r_min_p, maxRadius=r_max_p
    )
    pupila = None
    if circ2 is not None:
        for c2 in np.round(circ2[0]).astype("int"):
            dist = np.hypot(c2[0] - cx_g, c2[1] - cy_g)
            if dist < r_g:
                msk = np.zeros(gray.shape, dtype=np.uint8)
                cv2.circle(msk, (c2[0], c2[1]), c2[2], 255, -1)
                if cv2.mean(gray, mask=msk)[0] < p["brilho_max"]:
                    pupila = tuple(c2)
                    break
    return globo, pupila


def desenhar_painel_cfg(p, status, globo, pupila):
    """Renderiza o painel de configuracoes com sliders e descricoes."""
    img = np.zeros((CFG_H, CFG_W, 3), dtype=np.uint8)
    img[:] = (30, 30, 30)

    # Titulo
    cv2.putText(img, "CALIBRADOR DE DETECCAO", (16, 28),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
    cv2.line(img, (16, 36), (CFG_W - 16, 36), (60, 60, 60), 1)

    # Status da deteccao
    if pupila is not None:
        st_txt = "OK  iris + pupila detectadas"
        st_cor = (0, 220, 80)
    elif globo is not None:
        st_txt = "iris ok  pupila nao encontrada"
        st_cor = (0, 160, 255)
    else:
        st_txt = "nenhuma deteccao"
        st_cor = (60, 60, 220)
    cv2.putText(img, st_txt, (16, 58), cv2.FONT_HERSHEY_SIMPLEX, 0.52, st_cor, 1)

    # Sliders definidos como (label, descricao, chave, valor, maximo)
    sliders = [
        ("Tamanho minimo da iris",   "Aumente se capturar coisas pequenas demais",  "raio_min",   p["raio_min"],   80),
        ("Tamanho maximo da iris",   "Diminua se capturar o rosto inteiro",          "raio_max",   p["raio_max"],  150),
        ("Sensibilidade de borda",   "Diminua para imagens borradas ou com pouca luz","param1",    p["param1"],    100),
        ("Confianca minima",         "Diminua ate detectar  |  Aumente p/ menos erros","param2",  p["param2"],     50),
        ("Escuridao maxima da pupila","Aumente para iris claras ou coloridas",       "brilho_max", p["brilho_max"],255),
        ("Margem de busca %",        "Restringe busca ao centro da imagem",          "margem",     p["margem"],     90),
    ]

    y = 82
    row_h = 76

    for label, descricao, chave, valor, maximo in sliders:
        # Label
        cv2.putText(img, label, (16, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (210, 210, 210), 1)
        # Descricao
        cv2.putText(img, descricao, (16, y + 14),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.35, (120, 120, 120), 1)
        # Barra do slider
        bar_x, bar_y = 16, y + 26
        bar_w = CFG_W - 32
        bar_h = 10
        cv2.rectangle(img, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h), (55, 55, 55), -1)
        fill = int(bar_w * valor / maximo) if maximo > 0 else 0
        cv2.rectangle(img, (bar_x, bar_y), (bar_x + fill, bar_y + bar_h), (0, 180, 80), -1)
        # Valor
        cv2.putText(img, str(valor), (bar_x + fill + 4, bar_y + 9),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38, (200, 200, 200), 1)
        y += row_h

    # Instrucoes
    cv2.line(img, (16, CFG_H - 36), (CFG_W - 16, CFG_H - 36), (60, 60, 60), 1)
    cv2.putText(img, "Use os trackbars acima  |  ENTER: salvar  Q: sair",
                (16, CFG_H - 14),
                cv2.FONT_HERSHEY_SIMPLEX, 0.38, (140, 140, 140), 1)

    return img


def main():
    cap = cv2.VideoCapture(CONFIG["camera_index"])
    if not cap.isOpened():
        print(f"ERRO: Camera {CONFIG['camera_index']} nao encontrada.")
        sys.exit(1)

    # Janela camera
    cv2.namedWindow(WIN_CAM, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WIN_CAM, CAM_W, CAM_H)
    cv2.moveWindow(WIN_CAM, 40, 40)

    # Janela configuracoes com trackbars
    cv2.namedWindow(WIN_CFG, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WIN_CFG, CFG_W, CFG_H)
    cv2.moveWindow(WIN_CFG, CAM_W + 60, 40)

    cv2.createTrackbar("Iris min",    WIN_CFG, params["raio_min"],   80,  lambda v: params.update({"raio_min": max(1, v)}))
    cv2.createTrackbar("Iris max",    WIN_CFG, params["raio_max"],  150,  lambda v: params.update({"raio_max": max(2, v)}))
    cv2.createTrackbar("Borda",       WIN_CFG, params["param1"],    100,  lambda v: params.update({"param1": max(1, v)}))
    cv2.createTrackbar("Confianca",   WIN_CFG, params["param2"],     50,  lambda v: params.update({"param2": max(1, v)}))
    cv2.createTrackbar("Pupila",      WIN_CFG, params["brilho_max"],255,  lambda v: params.update({"brilho_max": v}))
    cv2.createTrackbar("Margem",      WIN_CFG, params["margem"],     90,  lambda v: params.update({"margem": v}))

    dw, dh = CONFIG["resolucao_deteccao"]

    globo_atual = None
    pupila_atual = None

    print("[Calibrador] Ajuste os sliders. ENTER para salvar, Q para sair.")

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        # Aplica ROI
        h_f, w_f = frame.shape[:2]
        x1 = int(CONFIG["roi_x1"] * w_f)
        y1 = int(CONFIG["roi_y1"] * h_f)
        x2 = int(CONFIG["roi_x2"] * w_f)
        y2 = int(CONFIG["roi_y2"] * h_f)
        roi = frame[y1:y2, x1:x2]

        pequeno = cv2.resize(roi, (dw, dh))
        gray    = cv2.cvtColor(pequeno, cv2.COLOR_BGR2GRAY)
        gray_blur = cv2.GaussianBlur(gray, (9, 9), 2)

        globo_atual, pupila_atual = detectar_duplo(gray, gray_blur, dw, dh, params)

        # Desenha na camera
        cam_display = cv2.resize(frame, (CAM_W, CAM_H))
        scale_x_roi = (x2 - x1) / dw * (CAM_W / w_f)
        scale_y_roi = (y2 - y1) / dh * (CAM_H / h_f)
        off_x = int(x1 * CAM_W / w_f)
        off_y = int(y1 * CAM_H / h_f)

        # ROI em vermelho escuro
        cv2.rectangle(cam_display,
                      (off_x, off_y),
                      (int(x2 * CAM_W / w_f), int(y2 * CAM_H / h_f)),
                      (60, 60, 180), 1)

        if globo_atual is not None:
            cx = int(globo_atual[0] * scale_x_roi) + off_x
            cy = int(globo_atual[1] * scale_y_roi) + off_y
            r  = int(globo_atual[2] * max(scale_x_roi, scale_y_roi))
            cv2.circle(cam_display, (cx, cy), r, (255, 140, 0), 2)

        if pupila_atual is not None:
            cx = int(pupila_atual[0] * scale_x_roi) + off_x
            cy = int(pupila_atual[1] * scale_y_roi) + off_y
            r  = int(pupila_atual[2] * max(scale_x_roi, scale_y_roi))
            cv2.circle(cam_display, (cx, cy), r, (0, 255, 80), 2)
            cv2.circle(cam_display, (cx, cy), 3, (0, 255, 80), -1)

        cv2.imshow(WIN_CAM, cam_display)

        # Painel de configuracoes
        painel = desenhar_painel_cfg(params, None, globo_atual, pupila_atual)
        cv2.imshow(WIN_CFG, painel)

        tecla = cv2.waitKey(30) & 0xFF
        if tecla == 13:
            atualizar_config(params)
            ok = painel.copy()
            cv2.putText(ok, "SALVO!", (CFG_W//2 - 55, CFG_H//2),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 220, 80), 2)
            cv2.imshow(WIN_CFG, ok)
            cv2.waitKey(1500)
            break
        elif tecla in (ord('q'), 27):
            print("[Calibrador] Saindo sem salvar.")
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()