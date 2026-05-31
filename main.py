"""
CCOE v2.4.3 — Contra a Cegueira da Ordem Estabelecida
Grupo Realidades — USP
"""

import threading
import time
import cv2
from state import EstadoCompartilhado
from detector_Hough import ThreadDeteccao
from renderer import ThreadRenderizacao
from config import CONFIG


def main():
    print("=== CCOE v2.4 — Contra a Cegueira da Ordem Estabelecida ===")
    print(f"Câmera: {CONFIG['camera_index']}")
    print(f"Detecção: a cada {CONFIG['intervalo_deteccao_ms']}ms")
    print(f"Calibração: {'ATIVA' if CONFIG.get('calibracao_ativa') else 'desligada'}")
    print("Pressione Q para sair\n")

    estado = EstadoCompartilhado()

    thread_deteccao = ThreadDeteccao(estado)
    thread_deteccao.daemon = True
    thread_deteccao.start()

    thread_renderizacao = ThreadRenderizacao(estado)
    thread_renderizacao.daemon = True
    thread_renderizacao.start()

    try:
        while True:
            time.sleep(0.5)
            if not thread_deteccao.is_alive():
                print("ERRO: Thread de detecção encerrou.")
                break
            if not thread_renderizacao.is_alive():
                print("ERRO: Thread de renderização encerrou.")
                break
            if estado.encerrar:
                break
    except KeyboardInterrupt:
        print("\nEncerrando...")
    finally:
        estado.encerrar = True
        time.sleep(0.5)
        cv2.destroyAllWindows()
        print("Encerrado.")


if __name__ == "__main__":
    main()
