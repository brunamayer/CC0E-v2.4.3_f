# Instruções de uso — CCOE
**Como instalar, rodar e calibrar o sistema do zero**

---

## O que você vai precisar

- Um computador com Windows (o sistema foi desenvolvido e testado no Windows)
- Python instalado — versão 3.10 ou mais recente
- A câmera USB conectada ao computador
- A pasta do projeto: `CC0E-v2.4.3_f`

> **Como saber se o Python está instalado?** Abra o Prompt de Comando (tecle `Win + R`, digite `cmd`, Enter) e rode:
> ```
> python --version
> ```
> Se aparecer algo como `Python 3.11.4`, está instalado. Se der erro, baixe em [python.org](https://www.python.org/downloads/) — marque a opção "Add Python to PATH" durante a instalação.

---

## Parte 1 — Preparando o ambiente (só na primeira vez)

### 1.1 Abra o terminal na pasta do projeto

Navegue até a pasta do projeto no Explorador de Arquivos. Clique na barra de endereços do Explorador, digite `cmd` e pressione Enter. Um terminal já vai abrir na pasta certa.

Ou, pelo terminal, navegue manualmente:
```
cd C:\Users\Inteli\Documents\Realidades\CCOE_v2\CC0E-v2.4.3_f
```

### 1.2 Crie o ambiente virtual

Um ambiente virtual isola as dependências do projeto sem bagunçar o restante do computador.

```
python -m venv venv
```

Isso cria a pasta `venv/` dentro do projeto. Só precisa fazer isso uma vez.

### 1.3 Ative o ambiente virtual

```
venv\Scripts\activate
```

O terminal vai mostrar `(venv)` no início da linha — isso significa que está ativo.

> Sempre que abrir o terminal para usar o projeto, você precisa ativar o ambiente virtual com esse comando antes de qualquer coisa.

### 1.4 Instale as dependências

```
pip install opencv-python numpy
```

Aguarde o download terminar. Só precisa fazer isso uma vez.

---

## Parte 2 — Rodando o sistema

Com o ambiente virtual ativo e a câmera conectada:

```
python main.py
```

Vão abrir duas janelas:
- **Projetor** — o vídeo que vai ser exibido (Cena 1 em loop, aguardando um olho)
- **Camera — Debug** — a imagem da câmera com a zona de busca e os círculos de detecção desenhados

Para encerrar, clique em qualquer uma das janelas e pressione **Q**.

> **A câmera não abriu?** Tente mudar o número em `config.py`, linha `"camera_index"`. Experimente 0, 1 ou 2. Cada número corresponde a uma câmera conectada ao computador.

---

## Parte 3 — Calibração

A calibração precisa ser refeita sempre que:
- A câmera ou a caixa forem movidas
- O ambiente de iluminação mudar muito
- O sistema não estiver detectando olhos corretamente

Faça sempre na ordem abaixo.

---

### Passo 1 — Calibrar a zona de busca (ROI)

```
python calibrar_roi.py
```

Vai abrir a imagem da câmera ao vivo. O objetivo é desenhar um retângulo sobre a área onde o olho do visitante vai aparecer (o buraquinho da caixa).

**Como usar:**
1. Clique e arraste para desenhar o retângulo
2. Se errar, pressione **R** para apagar e tentar de novo
3. Quando estiver bom, pressione **ENTER** para salvar
4. Pressione **Q** para sair sem salvar

<!-- [IMAGEM: captura de tela do calibrador_roi com retângulo sobre o buraquinho] -->

---

### Passo 2 — Calibrar a detecção

```
python calibrar_deteccao.py
```

Vão abrir duas janelas: a câmera ao vivo e um painel de sliders. O objetivo é fazer o sistema detectar o olho do visitante — sem detectar coisas erradas.

**O que procurar:**
- Círculo **azul** sobre o globo ocular (o olho inteiro)
- Círculo **verde** sobre a pupila (o ponto escuro no centro)

Se os dois círculos aparecerem somente quando um olho está na frente da câmera, a calibração está boa.

**Sliders e o que mudam:**

| Slider | O que faz | Dica |
|---|---|---|
| `raio_min` / `raio_max` | Tamanho do olho esperado na imagem | Ajuste se o olho estiver muito longe ou muito perto da câmera |
| `param1` | Sensibilidade das bordas | Valores altos = menos detecções |
| `param2` | Precisão da detecção | Valores baixos = mais detecções (incluindo falsos) |
| `brilho_max` | Quão escura deve ser a pupila | Aumente se a pupila não for detectada |
| `margem` | Quão central o olho precisa estar | Diminua se o olho ficar fora do centro |
| `Dupla verif` | 0 = só globo; 1 = globo + pupila | Use 1 para menos falsos positivos |

**Como usar:**
1. Coloque o olho na frente da câmera (ou peça para alguém)
2. Mova os sliders até ver os dois círculos
3. Tire o olho — os círculos devem sumir
4. Pressione **ENTER** para salvar ou **Q** para sair sem salvar

<!-- [IMAGEM: captura de tela com círculo azul no globo e verde na pupila] -->

---

### Passo 3 — Calibrar a posição do olho no vídeo

```
python calibrar_posicao.py
```

Vai abrir o vídeo da Cena 2 com um retângulo representando onde o olho do visitante vai aparecer. O objetivo é alinhar esse retângulo com o olho da mulher no vídeo.

**Como usar:**
1. Navegue pelos frames com **← →** (ou **A / D**) até encontrar um frame onde o olho da mulher está bem visível
2. **Clique** na imagem para mover o retângulo até o olho dela
3. Use a **roda do mouse** para ajustar o tamanho (para cima = maior, para baixo = menor)
4. Use as **teclas de seta** para ajustes finos de posição
5. Pressione **[ ]** para pular 10 frames de uma vez
6. Quando estiver alinhado, pressione **ENTER** para salvar
7. Pressione **Q** para sair sem salvar

<!-- [IMAGEM: captura de tela do calibrador com o retângulo sobre o olho da mulher] -->

---

## Referência rápida de teclas

| Programa | Tecla | Ação |
|---|---|---|
| Todos | **Q** ou **ESC** | Sair sem salvar |
| Todos | **ENTER** | Salvar e sair |
| Todos | **R** | Resetar |
| `calibrar_posicao` | **← →** / **A D** | Navegar frames |
| `calibrar_posicao` | **[ ]** | Pular 10 frames |
| `calibrar_posicao` | **Clique** | Posicionar o olho |
| `calibrar_posicao` | **Roda do mouse** | Ajustar tamanho |
| `main.py` | **Q** | Encerrar o sistema |

---

## Problemas comuns

**O sistema abre mas não detecta o olho**
Rode `calibrar_deteccao.py` e verifique se os círculos aparecem. Se não aparecerem, diminua `param2` ou ajuste `raio_min`/`raio_max`.

**A câmera não abre (erro "câmera não encontrada")**
Mude o valor de `camera_index` em `config.py`. Tente 0, depois 1, depois 2.

**O ambiente virtual não ativa (`venv\Scripts\activate` dá erro)**
Execute no PowerShell como administrador:
```
Set-ExecutionPolicy RemoteSigned
```
Depois tente ativar novamente.

**O vídeo não abre**
Verifique se os arquivos `cena1.mp4`, `cena2.mp4` e `mascara_alpha.mp4` estão dentro da pasta `cenas/`. Os nomes precisam ser exatamente esses (maiúsculas e minúsculas importam no Linux/Raspberry Pi).

**A janela do projetor aparece no monitor errado**
Ajuste `"janela_projetor_pos"` em `config.py` com as coordenadas corretas para o seu monitor secundário.

---

## Adaptações para o Raspberry Pi

Quando for testar no Raspberry Pi, ajuste estes valores em `config.py` para compensar o hardware mais limitado:

```python
"intervalo_deteccao_ms": 800,       # era 500
"resolucao_deteccao": (120, 90),    # era (160, 120)
"resolucao_captura": (320, 240),    # era (640, 480)
"fullscreen": True,                 # tela cheia
"mostrar_janela_camera": False,     # desliga o debug
```

Para instalar as dependências no Raspberry Pi (sem ambiente virtual):
```bash
pip install opencv-python numpy --break-system-packages
```