# CCOE — Contra a Cegueira da Ordem Estabelecida
**Grupo Realidades — USP** | Versão 2.4.3f 05/2026

---

## O projeto

Instalação artística interativa. Uma câmera escondida dentro de uma caixa captura o olho do visitante que se aproxima para espiá-la. Quando um olho é detectado, o sistema aciona um trecho do filme *Um Cão Andaluz* (Buñuel, 1929) — a cena do corte do olho — com o próprio olho do visitante sobreposto ao da mulher na tela, por composição de máscara alpha em tempo real.

O sistema roda em Python com OpenCV e foi portado de uma versão original em Processing/Java (v1 2018) para funcionar no Raspberry Pi.


---

## Como funciona

Duas threads paralelas se comunicam por um estado compartilhado:

- **Detecção** — lê a câmera a cada ~500ms e aplica a Transformada de Hough em duas passagens (globo/íris + confirmação da pupila). Compara dois olhos candidatos pela nitidez antes de confirmar.
- **Renderização** — exibe 24fps na janela de projeção. Em loop na Cena 1 (navalha) enquanto aguarda. Ao detectar um olho, congela a imagem e reproduz a Cena 2 com a composição.

```
CENA 1 (loop) ──> olho detectado ──> CENA 2 (única reprodução) ──> volta para CENA 1
```

A composição usa um vídeo de máscara: onde a máscara é preta, o vídeo abre um "buraco" revelando o olho do visitante por baixo.



---

## Processo de calibração

Três calibradores interativos cobrem as variáveis que mudam com o ambiente físico:

### Calibrar Região de Busca (ROI)

**`calibrar_roi.py`** — define a zona do frame onde o detector vai buscar o olho (o buraquinho da caixa). Arraste um retângulo, salve com ENTER.

![alt text](image/calibrar_roi2.png)

---

### Calibrar Detecção do Olho 

**`calibrar_deteccao.py`** — ajusta os parâmetros da Transformada de Hough com sliders ao vivo. O objetivo é ver o círculo azul no globo e o verde na pupila, sem falsos positivos.

![alt text](image/calibrar_detec2.png)
![alt text](image/calibrar_detec3.png)

---

### Calibrar Posicionamento no Vídeo

**`calibrar_posicao.py`** — posiciona e dimensiona o recorte do olho capturado sobre o olho da mulher no vídeo. Navega frame a frame, ajusta com o mouse, salva com ENTER.

![alt text](image/calibrar_posicao.png)

---

Todos os calibradores escrevem direto no `config.py` — não é preciso editar código.


## Resultados até agora
![alt text](image/res3.png)
![alt text](image/res2.png)
![alt text](image/res1.png)




## Próximos passos

- [ ] Projetar e construir a caixa física (camera mais longe do olho?)
- [ ] Testar desempenho no Raspberry Pi
- [ ] Calibração final na caixa da instalação
- [ ] editar vídeo Cena 2 (melhorar a dinamica de velocidade)

---

> Para instruções de instalação, execução e calibração passo a passo, veja **[instrucoes.md](instrucoes.md)**.

*Grupo Realidades — Laboratório de Intermídia, ECA/USP*