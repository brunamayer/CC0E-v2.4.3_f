"""
CCOE v2.5 — Contra a Cegueira da Ordem Estabelecida
"""

CONFIG = {
    # --- Câmera ---
    "camera_index": 1,
    "resolucao_captura": (640, 480),

    # --- Detecção ---
    "intervalo_deteccao_ms": 500,
    "resolucao_deteccao": (160, 120),

    # --- Salvamento (PNG, sem compressão) ---
    "pasta_olhos": "olhos_capturados",
    "salvar_olho": True,

    # --- Janela do Projetor ---
    "fps_renderizacao": 24,
    "resolucao_saida": (1280, 720),
    "nome_janela": "Projetor",
    "fullscreen": False,
    "janela_projetor_pos": (40, 40),

    # --- Janela de Debug ---
    "mostrar_janela_camera": True,
    "nome_janela_camera": "Camera — Debug",
    "resolucao_camera_debug": (480, 360),
    "janela_camera_pos": (40, 480),

    # --- Cenas ---
    "cena1_video": "cenas/cena1.mp4",
    "cena2_video": "cenas/cena2.mp4",
    "mascara_alpha_video": "cenas/mascara_alpha.mp4",
    "cena1_cor": (210, 210, 210),
    "cena2_cor": (210, 210, 210),

    # Posição e tamanho do olho na cena 2
    "olho_posicao_x": 769,
    "olho_posicao_y": 330,
    "olho_tamanho": (200, 150),

    # --- Transicoes ---
    "transicao_frames": 10,
    "olho_fade_frames": 90,      # frames de fade out do olho no final da cena 2

    # --- ROI ---
    "roi_ativo": True,
    "roi_x1": 0.3010,
    "roi_y1": 0.4167,
    "roi_x2": 0.6469,
    "roi_y2": 0.8861,

    # --- Detecção Hough ---
    "calibracao_ativa": False,
    "hough_raio_min": 2,
    "hough_raio_max": 28,
    "hough_param1": 26,
    "hough_param2": 17,
    "hough_brilho_max_pupila": 86,
    "hough_margem_centro": 0.63,

    # Fator de recorte centrado no globo (2.5 = lado = 2.5x raio do globo)
    "olho_recorte_fator": 5.0,

    # blur 
    "mascara_blur": 31,

    #background 
    "background_cor": (210, 210, 210),   # BGR — preto por padrão
}