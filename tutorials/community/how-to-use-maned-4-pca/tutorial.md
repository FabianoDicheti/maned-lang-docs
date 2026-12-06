# Tutorial: como rodar e usar o PCA Explorer

> **Situação.** `pca-explorer/` tem a configuração do Docker e monta a imagem a partir do projeto
> original em [`tutorials/PCA-tutorial`](../../PCA-tutorial), então os programas e a verificação
> são sempre os publicados. A página em pt-BR e as 11 fotos de exemplo descritas abaixo ainda não
> estão no repositório. Até lá, a página mostra os rótulos originais em inglês, as fotos desta
> página não carregam e **Carregar imagens de exemplo** fica escondido: envie suas próprias fotos.

O **PCA Explorer** é uma página web em que você envia fotos e o sistema mostra, num gráfico 3D,
quais delas se parecem. Cada foto vira **54 números** (brilho, bordas, textura…), e a
**Análise de Componentes Principais (PCA)** resume esses 54 números em **3**, que viram as
coordenadas X, Y e Z de um ponto no gráfico.

Este tutorial mostra como colocar o sistema no ar, como usar cada parte da página, como ler o
resultado e como chamar os programas direto pelo código. Todas as imagens usadas aqui são as
11 fotos de exemplo que vêm com o projeto, em `pca-explorer/web/examples/`.

| Fotos escuras (6) | | | | | |
|:---:|:---:|:---:|:---:|:---:|:---:|
| <img src="../pca-explorer/web/examples/candle-dark.jpg" width="120"> | <img src="../pca-explorer/web/examples/moon-night.jpg" width="120"> | <img src="../pca-explorer/web/examples/city-night.jpg" width="120"> | <img src="../pca-explorer/web/examples/starry-night.jpg" width="120"> | <img src="../pca-explorer/web/examples/comet-night.jpg" width="120"> | <img src="../pca-explorer/web/examples/forest-night.jpg" width="120"> |
| `candle-dark` | `moon-night` | `city-night` | `starry-night` | `comet-night` | `forest-night` |

| Fotos claras (5) | | | | |
|:---:|:---:|:---:|:---:|:---:|
| <img src="../pca-explorer/web/examples/beach-sunny.jpg" width="120"> | <img src="../pca-explorer/web/examples/white-flower.jpg" width="90"> | <img src="../pca-explorer/web/examples/clouds-sky.jpg" width="120"> | <img src="../pca-explorer/web/examples/white-dunes.jpg" width="90"> | <img src="../pca-explorer/web/examples/snow-hut.jpg" width="120"> |
| `beach-sunny` | `white-flower` | `clouds-sky` | `white-dunes` | `snow-hut` |

> Este arquivo fica na pasta `tutorial/`, ao lado da pasta `pca-explorer/`, e lê as imagens de
> `../pca-explorer/web/examples/`. Abra-o pelo VS Code (`Ctrl+Shift+V` mostra a
> pré-visualização) ou pelo GitHub para ver as imagens. Os comandos dos exemplos são rodados de
> dentro da pasta `pca-explorer/`.

---

## Sumário

1. [Como o sistema é montado](#1-como-o-sistema-é-montado)
2. [Pré-requisitos](#2-pré-requisitos)
3. [Como rodar](#3-como-rodar)
4. [Usando a página, passo a passo](#4-usando-a-página-passo-a-passo)
5. [Como ler o resultado](#5-como-ler-o-resultado)
6. [Por dentro: o código](#6-por-dentro-o-código)
7. [Usando os programas sem a página](#7-usando-os-programas-sem-a-página)
8. [Personalizando](#8-personalizando)
9. [Conferindo se os cálculos estão certos](#9-conferindo-se-os-cálculos-estão-certos)
10. [Problemas comuns](#10-problemas-comuns)
11. [Créditos das imagens](#11-créditos-das-imagens)

---

## 1. Como o sistema é montado

O sistema tem três partes: a página no navegador e dois programas escritos em **Maned**
(arquivos `.mnd`), cada um rodando no seu próprio servidor `maned-serve`.

```
 ┌──────────────────────────┐   POST {"gray": 128×128}   ┌───────────────────────────┐
 │        Navegador         │ ─────────────────────────▶ │  features.mnd  · :8090    │
 │  web/index.html          │ ◀───────────────────────── │  1 foto → 54 números      │
 │  · reduz a foto p/128×128│      {"row": [54 números]} │  (também serve a página)  │
 │  · converte para cinza   │                            └───────────────────────────┘
 │  · guarda no IndexedDB   │   POST {"x": n × 54}       ┌───────────────────────────┐
 │  · desenha o gráfico 3D  │ ─────────────────────────▶ │  pca.mnd       · :8091    │
 │                          │ ◀───────────────────────── │  n×54 → 3 números por foto│
 └──────────────────────────┘  scores, loadings, ...     └───────────────────────────┘
```

| Arquivo | O que faz |
|---|---|
| `web/index.html` | A página (HTML e JavaScript puros): envio de fotos, conversão para cinza, gráfico 3D (Plotly) e tabelas |
| `web/examples/` | As 11 fotos de exemplo e os créditos (`credits.json`). É essa pasta que faz o botão **Carregar imagens de exemplo** aparecer |
| `features.mnd` | Recebe uma foto 128×128 em cinza e devolve as 54 características |
| `pca.mnd` | Recebe as características de todas as fotos e devolve o PCA com 3 componentes |
| `serve.sh` | Sobe os dois servidores: `features.mnd` na porta **8090** e `pca.mnd` na **8091** |
| `Dockerfile` / `docker-compose.yml` | Empacotam tudo numa imagem Docker, para não precisar instalar o Maned |
| `check/` | Testes que comparam os resultados com o numpy |

Nenhum dado fica no servidor. As fotos, os rótulos e os 54 números de cada foto ficam
guardados no **IndexedDB do seu navegador**.

---

## 2. Pré-requisitos

| Jeito de rodar | Você precisa de |
|---|---|
| **Com Docker** (recomendado; funciona em Windows, Linux e macOS) | Docker Desktop, ou Docker Engine com Compose v2, em execução |
| **Sem Docker** (só Linux e macOS) | Maned **0.4.3 ou mais novo** (`maned-run` e `maned-serve` no PATH) |

Nos dois casos:

- as portas **8090** e **8091** precisam estar livres;
- o navegador precisa de **internet**, porque a página carrega o Bootstrap e o Plotly de um CDN.

---

## 3. Como rodar

### 3.1 Com Docker (recomendado)

Abra um terminal na pasta do projeto e suba o contêiner. Na primeira vez, o Docker baixa o
Debian e instala o Maned 0.4.3; isso leva alguns minutos.

**Windows (PowerShell):**

```powershell
cd pca-explorer
docker compose up -d --build
```

**Linux / macOS:**

```sh
cd pca-explorer
docker compose up -d --build
```

Confira se os dois servidores responderam. As duas linhas devem mostrar `200`:

```powershell
# Windows (PowerShell): use curl.exe, não o apelido "curl"
curl.exe -s -o NUL -w "%{http_code}`n" http://localhost:8090/health
curl.exe -s -o NUL -w "%{http_code}`n" http://localhost:8091/health
```

```sh
# Linux / macOS
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8090/health
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8091/health
```

Agora abra **<http://localhost:8090>** no navegador.

> **Importante:** use exatamente `localhost`, e não `127.0.0.1`. O servidor do PCA só aceita
> pedidos vindos de `http://localhost:8090` (regra de CORS). Com outro endereço, a página abre,
> mas o gráfico não aparece.

Comandos úteis do dia a dia:

```sh
docker compose ps                 # ver se o contêiner está de pé ("healthy")
docker compose logs -f            # acompanhar os logs dos dois servidores
docker compose down               # parar e remover o contêiner
```

A pasta `web/` é montada dentro do contêiner (veja `volumes` no `docker-compose.yml`). Por isso,
editar a página ou trocar fotos em `web/examples/` **não exige rebuild**: basta recarregar o
navegador.

### 3.2 Sem Docker (Linux ou macOS)

Instale o Maned. O instalador oficial coloca `maned-run`, `maned-serve` e `maned-lint` em
`~/.local/bin` e não usa `sudo`:

```sh
curl -fsSL https://fabianodicheti.github.io/maned/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"   # coloque esta linha no fim do ~/.bashrc
maned-run --version                    # precisa ser 0.4.3 ou mais novo
```

Depois suba os dois servidores com o script do projeto:

```sh
sh ../../PCA-tutorial/serve.sh   # a partir desta pasta; deixa o terminal ocupado, Ctrl+C para os dois servidores
```

E abra **<http://localhost:8090>**.

O `serve.sh` é curto. Estas são as duas linhas que importam:

```sh
"$MANED_SERVE" features.mnd --port 8090 --host 0.0.0.0 --workers 8 --static web &
"$MANED_SERVE" pca.mnd      --port 8091 --host 0.0.0.0 --workers 8 --cors "${CORS_ORIGIN:-http://localhost:8090}" &
```

| Opção | Para que serve |
|---|---|
| `--static web` | Faz o servidor da porta 8090 entregar também a página (`web/index.html`) e as fotos de exemplo |
| `--cors ...` | Libera a página (porta 8090) a chamar o servidor do PCA (porta 8091) |
| `--workers 8` | O navegador mantém conexões abertas, e cada uma ocupa um *worker* |
| `--host 0.0.0.0` | Necessário no Docker; sem ele o servidor só escuta dentro do contêiner |

Se o `maned-serve` não estiver no PATH, indique onde ele está:
`MANED_SERVE=/caminho/para/maned-serve sh serve.sh`.

### 3.3 Abrindo no VS Code

O projeto traz o arquivo `trabalho-ia.code-workspace`. Abra-o pelo VS Code
(**Arquivo → Abrir Workspace a partir do Arquivo**) e rode os comandos acima no terminal
integrado (`` Ctrl+` ``). Não existe extensão de destaque de sintaxe para `.mnd`; os arquivos
abrem como texto comum.

---

## 4. Usando a página, passo a passo

A página tem cinco áreas: **Envio de Imagem**, **Imagens processadas**, **Processamento**,
**Visualização 3D** e **Componentes Principais (PCA)**.

### 4.1 Carregar as fotos de exemplo

O jeito mais rápido de ver o sistema funcionando é clicar em **Carregar imagens de exemplo**.
A página busca as 11 fotos de `web/examples/`, processa uma por uma e, no fim, calcula o PCA.

<img src="../pca-explorer/web/examples/candle-dark.jpg" width="160"> <img src="../pca-explorer/web/examples/snow-hut.jpg" width="160">

*Os dois extremos do conjunto: `candle-dark.jpg` (brilho médio 9,4) e `snow-hut.jpg` (brilho
médio 159,8).*

> O botão só aparece se a pasta `web/examples/` existir. Na cópia publicada do tutorial
> original ela não vem; neste projeto, vem.

### 4.2 Enviar suas próprias fotos

1. Em **Envio de Imagem**, clique em **Selecione uma imagem (PNG, JPG)** e escolha um arquivo.
2. Clique em **Enviar**.

Assim que a foto chega, o navegador faz duas coisas antes de mandá-la ao servidor:

- **reduz para 128×128 pixels**, ignorando a proporção. Fotos que não são quadradas ficam
  "espremidas". Por exemplo, `white-flower.jpg` (960×1280, em pé) e `starry-night.jpg`
  (960×360, deitada) viram o mesmo quadrado de 128×128;
- **converte para tons de cinza**: cada pixel vira um número de 0 (preto) a 255 (branco).

<img src="../pca-explorer/web/examples/white-flower.jpg" width="120"> <img src="../pca-explorer/web/examples/starry-night.jpg" width="260">

*`white-flower.jpg` (em pé) e `starry-night.jpg` (deitada): as duas chegam ao
`features.mnd` como 128×128.*

> São necessárias **pelo menos 3 fotos** para o gráfico e o cartão de componentes aparecerem,
> porque o PCA calcula 3 componentes. Até lá, a página mostra
> "Adicione pelo menos 3 imagens para ver os componentes".

### 4.3 O painel de processamento

Clique numa miniatura em **Imagens processadas** para abrir o painel **Processamento**. Ele
mostra:

| Elemento | O que faz |
|---|---|
| **Rótulo adicional** + **Salvar rótulo** | Dá um nome à foto (por exemplo, "noite" ou "praia"). O rótulo pode aparecer nos pontos do gráfico |
| **Extrair características** | Recalcula os 54 números. Fica ativo só se a extração falhou na hora do envio |
| **Excluir imagem** | Apaga a foto do navegador e recalcula o PCA sem ela |
| Aba **Características** | Mostra a **Imagem processada** (a versão 128×128 em cinza), o **Vetor da imagem** (os primeiros pixels) e o **Vetor de características** (as 54 medidas) |

As 54 medidas aparecem nesta ordem:

| Posição | Nomes na página | O que mede |
|---|---|---|
| 0 a 31 | `hist_00` … `hist_31` | Histograma de brilho em 32 faixas: quão clara ou escura é a foto |
| 32 e 33 | `gradient_mean`, `gradient_std` | Bordas (filtro de Sobel): quantidade de contornos e textura |
| 34 a 41 | `block1_mean` … `block4_std` | A foto dividida em 4 faixas horizontais: onde está a luz, de cima a baixo |
| 42 a 51 | `singular_1` … `singular_10` | Valores singulares: quão "simples" é a estrutura da foto |
| 52 e 53 | `freq_low`, `freq_high` | Frequência (FFT): foto suave ou cheia de detalhes finos |

### 4.4 O gráfico 3D

Em **Visualização 3D dos Vetores das Imagens**, cada foto é um ponto. Os eixos são as três
componentes principais, e o título de cada eixo traz quanto da variação ele explica, por exemplo
`PC1 (85.7%)`.

- **Arraste** para girar, use a **roda do mouse** para dar zoom e **passe o mouse** sobre um
  ponto para ver o nome da foto.
- Em **Mostrar nos pontos**, escolha o que aparece ao lado de cada ponto: **Arquivo** (nome do
  arquivo), **Rótulo** (o rótulo que você salvou) ou **Ambos**.

### 4.5 O cartão "Componentes Principais (PCA)"

Logo abaixo do gráfico ficam os números do PCA, em três tabelas:

| Tabela | O que mostra |
|---|---|
| **Variância explicada** | Quanto da diferença total entre as fotos cada componente guarda, e o acumulado |
| **Coordenadas das imagens** | Os 3 números (PC1, PC2, PC3) de cada foto: são as coordenadas do gráfico |
| **Maiores pesos (loadings)** | As medidas que mais pesam em cada componente. **Todos os 54 pesos** abre a lista completa |

### 4.6 Onde os dados ficam

Tudo fica no **IndexedDB** do navegador, num banco chamado `pca-images`. Por isso:

- as fotos continuam lá quando você recarrega a página;
- outro navegador, ou outra pessoa, não vê as suas fotos;
- para começar do zero, use **Excluir imagem** em cada foto, ou apague os dados do site no
  navegador (no Chrome: `F12` → **Application** → **Storage** → **Clear site data**).

---

## 5. Como ler o resultado

Com as 11 fotos de exemplo, o resultado obtido foi este:

| Componente | Variância explicada | Acumulada |
|---|---:|---:|
| **PC1** | **85,71 %** | 85,71 % |
| PC2 | 7,28 % | 92,98 % |
| PC3 | 3,30 % | 96,28 % |

Ou seja, **3 números por foto guardam 96,3% da diferença** que os 54 números originais
mostravam.

> Os números podem variar um pouco no seu computador. O redimensionamento feito pelo navegador
> muda levemente de um navegador para outro, e isso muda os pixels de entrada. Com as fotos do
> tutorial original, por exemplo, a PC1 dava 91,4%.

### 5.1 PC1: o brilho separa os dois grupos

| Foto | Grupo | PC1 | PC2 | PC3 |
|---|---|---:|---:|---:|
| <img src="../pca-explorer/web/examples/candle-dark.jpg" width="70"> `candle-dark` | escura | **−137,093** | −6,464 | −2,819 |
| <img src="../pca-explorer/web/examples/moon-night.jpg" width="70"> `moon-night` | escura | **−104,608** | −2,023 | −6,049 |
| <img src="../pca-explorer/web/examples/city-night.jpg" width="70"> `city-night` | escura | **−96,965** | −11,025 | 15,754 |
| <img src="../pca-explorer/web/examples/starry-night.jpg" width="70"> `starry-night` | escura | **−71,798** | 4,982 | −3,616 |
| <img src="../pca-explorer/web/examples/forest-night.jpg" width="70"> `forest-night` | escura | **−64,497** | −44,343 | 5,280 |
| <img src="../pca-explorer/web/examples/comet-night.jpg" width="70"> `comet-night` | escura | **−51,469** | 33,323 | −11,180 |
| <img src="../pca-explorer/web/examples/beach-sunny.jpg" width="70"> `beach-sunny` | clara | **+53,559** | 5,119 | 29,041 |
| <img src="../pca-explorer/web/examples/white-flower.jpg" width="50"> `white-flower` | clara | **+74,975** | 64,502 | 15,170 |
| <img src="../pca-explorer/web/examples/clouds-sky.jpg" width="70"> `clouds-sky` | clara | **+80,127** | 10,726 | −51,412 |
| <img src="../pca-explorer/web/examples/white-dunes.jpg" width="50"> `white-dunes` | clara | **+153,531** | −7,140 | 16,310 |
| <img src="../pca-explorer/web/examples/snow-hut.jpg" width="70"> `snow-hut` | clara | **+164,237** | −47,659 | −6,476 |

**Todas as fotos escuras têm PC1 negativo, e todas as claras têm PC1 positivo.** O PCA não
recebeu nenhum rótulo dizendo o que é "escuro" ou "claro": ele sozinho encontrou que o brilho é
o que mais diferencia essas fotos.

### 5.2 PC2 e PC3: bordas e posição da luz

Os **loadings** (pesos) contam o que cada componente mede:

| Componente | Medidas que mais pesam | Leitura |
|---|---|---|
| **PC1** | `block1_mean` a `block4_mean`, todos ≈ 0,5 | **Brilho geral** da foto |
| **PC2** | `gradient_mean` (0,588), `gradient_std` (0,433) | **Bordas e textura** |
| **PC3** | `block4_mean` (+0,648) contra `block3_mean` (−0,507) | **Onde está a luz**: mais clara embaixo ou em cima |

Dois exemplos para ver isso nas fotos:

<img src="../pca-explorer/web/examples/white-flower.jpg" width="110"> <img src="../pca-explorer/web/examples/forest-night.jpg" width="160">

*Na PC2, `white-flower` (+64,5, muitas bordas nas gotas e pétalas) e `forest-night` (−44,3)
ficam em lados opostos.*

<img src="../pca-explorer/web/examples/clouds-sky.jpg" width="160">

*Na PC3, `clouds-sky` (−51,4) se afasta de todas as outras: a luz dela está distribuída de um
jeito diferente na vertical.*

### 5.3 Por que o histograma quase não pesa

O PCA deste projeto **só centraliza** os dados (subtrai a média de cada medida), sem
padronizar. Assim, medidas com números grandes dominam. As faixas de brilho vão até 255,
enquanto o histograma e os valores singulares ficam entre 0 e 1. Por isso a PC1 virou
"brilho" e o histograma quase não aparece nos loadings. A seção [8.1](#81-dar-o-mesmo-peso-a-todas-as-medidas-standardize)
mostra como mudar isso.

---

## 6. Por dentro: o código

### 6.1 Navegador: foto → matriz 128×128 em cinza

O Maned não tem uma função para redimensionar imagens, então isso é feito num `canvas` do
navegador, em `web/index.html`:

```javascript
// Reduz para 128×128 (ignora a proporção) e converte para cinza com os pesos do OpenCV
async function imageToGray(blob) {
    const bitmap = await createImageBitmap(blob);
    const canvas = document.createElement('canvas');
    canvas.width = IMAGE_SIZE;   // 128
    canvas.height = IMAGE_SIZE;  // 128
    const context = canvas.getContext('2d', { willReadFrequently: true });
    context.fillStyle = 'black';                  // pixels transparentes viram preto
    context.fillRect(0, 0, IMAGE_SIZE, IMAGE_SIZE);
    context.imageSmoothingQuality = 'high';
    context.drawImage(bitmap, 0, 0, IMAGE_SIZE, IMAGE_SIZE);

    const pixels = context.getImageData(0, 0, IMAGE_SIZE, IMAGE_SIZE);
    const gray = [];
    for (let y = 0; y < IMAGE_SIZE; y++) {
        const row = [];
        for (let x = 0; x < IMAGE_SIZE; x++) {
            const i = (y * IMAGE_SIZE + x) * 4;   // RGBA
            row.push(Math.round(0.299 * pixels.data[i] + 0.587 * pixels.data[i + 1] + 0.114 * pixels.data[i + 2]));
        }
        gray.push(row);
    }
    return { gray, processedUrl: canvas.toDataURL('image/png') };  // (trecho simplificado)
}
```

A fórmula `0,299·R + 0,587·G + 0,114·B` é a luminância (padrão ITU-R BT.601). O verde pesa mais
porque o olho humano é mais sensível a ele.

### 6.2 `features.mnd`: 128×128 → 54 números

O cabeçalho do programa resume o que ele devolve:

```
# The browser sends a [128,128] grayscale image; this answers a [1,54] row, in
# this order, every value multiplied by 1000:
#
#     0..31   intensity histogram, 32 bins, as a share of the pixels
#     32..33  Sobel gradient magnitude: mean, standard deviation
#     34..41  four horizontal blocks: mean, standard deviation of each
#     42..51  top 10 singular values / the sum of all singular values
#     52..53  20 ln|DFT|: mean of the low bins, mean of the high bins

in::gray = csv();                           # [128,128], valores 0..255
...
out::row = csv("row.csv");
```

Todo o cálculo é feito **só com números inteiros** (int32). Por isso os valores voltam
**multiplicados por 1000**: `9.375` chega como `9375`. A página divide por 1000 antes de mandar
para o PCA.

### 6.3 `pca.mnd`: n × 54 → PCA com 3 componentes

O programa do PCA é praticamente uma linha só, com a função pronta `calc::ml::pca`:

```
mnd::quantres=3;          # 3 casas decimais

in::x = csv();            # [n,54]: uma linha por foto

calc::ml::pca fit(x) {
    components: 3
} return model, scores, loadings, variance, explained, total;

out::scores    = csv("scores.csv");     # [n,3]  coordenadas de cada foto
out::loadings  = csv("loadings.csv");   # [54,3] peso de cada medida em cada componente
out::variance  = csv("variance.csv");   # [3,1]  variância de cada componente
out::explained = csv("explained.csv");  # [3,1]  % da variância total
out::total     = csv("total.csv");      # [1]    variância total dos dados
```

Ele segue a mesma receita do `PCA` do scikit-learn: centraliza os dados, calcula a covariância,
encontra os autovetores e ajusta o sinal para que o maior peso de cada componente seja positivo.

### 6.4 Como a página chama os dois servidores

```javascript
const FEATURES_URL = '/run.json';                                   // mesma porta da página (8090)
const PCA_PORT = location.port ? String(Number(location.port) + 1) : '8091';  // sempre "porta + 1"
const PCA_URL = `${location.protocol}//${location.hostname}:${PCA_PORT}/run.json`;

// 1) uma foto → 54 números
const outputs = await postJson(FEATURES_URL, { gray });
record.vector = outputs.row[0];

// 2) todas as fotos → PCA (a partir da 3ª)
const pca = await postJson(PCA_URL, { x: records.map(r => r.vector.map(v => v / 1000)) });
// pca.scores, pca.loadings, pca.variance, pca.explained, pca.total
```

---

## 7. Usando os programas sem a página

Cada `maned-serve` é uma pequena API HTTP. Além de `/run.json`, ele responde em `/health`,
`/run`, `/frame` e `/frame.csv`. Com o sistema no ar, dá para usar os programas de qualquer
linguagem.

### 7.1 Gerar o JSON de uma foto (Python)

O script abaixo faz o mesmo que o navegador: reduz para 128×128 e converte para cinza. Ele
precisa do Pillow (`pip install pillow`).

```python
# imagem_para_json.py: converte uma foto no JSON que o features.mnd espera
# Uso: python imagem_para_json.py web/examples/candle-dark.jpg > gray.json
import json, sys
from PIL import Image

img = Image.open(sys.argv[1]).convert("RGB").resize((128, 128), Image.LANCZOS)
gray = [[round(0.299 * r + 0.587 * g + 0.114 * b)
         for (r, g, b) in (img.getpixel((x, y)) for x in range(128))]
        for y in range(128)]
print(json.dumps({"gray": gray}))
```

Testado com as fotos de exemplo, o brilho médio da matriz gerada bate com o do trabalho:
**9,4** para `candle-dark.jpg` e **159,8** para `snow-hut.jpg`.

### 7.2 Pedir as 54 características

```powershell
# Windows (PowerShell)
python imagem_para_json.py web/examples/candle-dark.jpg > gray.json
Invoke-RestMethod -Method Post -Uri http://localhost:8090/run.json `
                  -ContentType "application/json" -InFile gray.json
```

```sh
# Linux / macOS
python3 imagem_para_json.py web/examples/candle-dark.jpg > gray.json
curl -s -X POST http://localhost:8090/run.json \
     -H "Content-Type: application/json" -d @gray.json
```

A resposta é um JSON com a chave `row`: uma lista com **uma linha de 54 inteiros**, na ordem da
tabela da seção 4.3 e com cada valor multiplicado por 1000:

```text
{ "row": [[ hist_00, hist_01, ..., hist_31, gradient_mean, gradient_std,
            block1_mean, ..., block4_std, singular_1, ..., singular_10,
            freq_low, freq_high ]] }
```

Por exemplo, um `hist_00` de `500` quer dizer que 0,500 (metade) dos pixels caiu na faixa mais
escura do histograma.

### 7.3 Rodar o fluxo completo pelo código (Python)

Este script envia as 11 fotos de exemplo, junta as 54 medidas de cada uma e pede o PCA, como a
página faz. Usa só a biblioteca padrão e o Pillow.

```python
# pca_exemplos.py: roda o PCA Explorer inteiro pelo código
# Uso (com o sistema no ar): python pca_exemplos.py
import json, glob, os, urllib.request
from PIL import Image

def post(url, payload):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)

def gray_128(path):
    img = Image.open(path).convert("RGB").resize((128, 128), Image.LANCZOS)
    return [[round(0.299 * r + 0.587 * g + 0.114 * b)
             for (r, g, b) in (img.getpixel((x, y)) for x in range(128))]
            for y in range(128)]

files = sorted(glob.glob("web/examples/*.jpg"))
rows = []
for f in files:
    row = post("http://localhost:8090/run.json", {"gray": gray_128(f)})["row"][0]
    rows.append([v / 1000 for v in row])          # desfaz o ×1000, como a página

pca = post("http://localhost:8091/run.json", {"x": rows})

print("Variância explicada:", [round(e[0], 2) for e in pca["explained"]])
for f, (pc1, pc2, pc3) in zip(files, pca["scores"]):
    print(f"{os.path.basename(f):18} PC1={pc1:9.3f}  PC2={pc2:8.3f}  PC3={pc3:8.3f}")
```

O script imprime a variância explicada das 3 componentes e, para cada foto, os seus três
números (PC1, PC2 e PC3). Os valores ficam próximos dos da tabela da seção 5, com pequenas
diferenças, porque o Pillow redimensiona as fotos de um jeito um pouco diferente do navegador.
O padrão continua o mesmo: as fotos escuras ficam com PC1 negativo e as claras, com PC1
positivo.

> Chamar a porta 8091 de um script não esbarra no CORS: essa regra vale só para páginas abertas
> no navegador.

---

## 8. Personalizando

### 8.1 Dar o mesmo peso a todas as medidas (`standardize`)

Para o histograma e os valores singulares passarem a contar tanto quanto o brilho, peça ao PCA
para **padronizar** as medidas (dividir cada uma pelo seu desvio-padrão). Em `pca.mnd`:

```
calc::ml::pca fit(x) {
    components: 3,
    standardize: true
} return model, scores, loadings, variance, explained, total;
```

No Docker, o `pca.mnd` é copiado para dentro da imagem, então é preciso reconstruir:
`docker compose up -d --build`. Sem Docker, basta parar (`Ctrl+C`) e rodar `sh serve.sh` de novo.
A PC1 deixa de ser "só brilho", e os loadings ficam mais distribuídos.

### 8.2 Trocar as fotos de exemplo

1. Coloque os arquivos em `web/examples/`.
2. Atualize a lista `EXAMPLES` em `web/index.html`:

```javascript
const EXAMPLES = ['candle-dark.jpg', 'moon-night.jpg', 'city-night.jpg', 'starry-night.jpg',
                  'comet-night.jpg', 'forest-night.jpg',
                  'beach-sunny.jpg', 'white-flower.jpg', 'clouds-sky.jpg', 'white-dunes.jpg', 'snow-hut.jpg'];
```

3. Recarregue a página. Como `web/` é montada no contêiner, não precisa reconstruir.

### 8.3 Trocar as portas

A página sempre procura o PCA na **porta da página + 1**. Se 8090 e 8091 estiverem ocupadas,
use duas portas **seguidas** e ajuste o `CORS_ORIGIN` no `docker-compose.yml`:

```yaml
    ports:
      - "18090:8090"
      - "18091:8091"
    environment:
      CORS_ORIGIN: "http://localhost:18090"
```

Depois abra <http://localhost:18090>.

---

## 9. Conferindo se os cálculos estão certos

O projeto traz um teste que roda os dois programas sobre as 11 fotos guardadas em
`check/expected.dqt` e compara tudo com as respostas do **numpy** e do **scikit-learn**:

```sh
# Com Docker
docker compose run --rm --entrypoint sh pca-explorer check/check.sh

# Sem Docker
sh check/check.sh
```

Saída esperada (o mais importante é a última linha):

```
ok    features match numpy
ok    fft2d keeps each image's energy
...
ok    PCA matches numpy, and obeys what any PCA must
RESULT: all checks passed
```

Ele confere três coisas: as 54 características batem com o numpy; a FFT preserva a energia
de cada foto; e o PCA obedece às regras que todo PCA precisa obedecer (componentes
perpendiculares entre si, percentuais que não passam de 100%).

---

## 10. Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| A página abre, mas o gráfico não aparece | Endereço diferente de `localhost` (CORS) | Abra exatamente <http://localhost:8090> |
| `Could not reach ... Is serve.sh running?` | Os servidores não estão no ar | `docker compose ps` ou rode `sh serve.sh` de novo |
| Gráfico vazio com "Adicione pelo menos 3 imagens" | Menos de 3 fotos | Envie mais fotos ou clique em **Carregar imagens de exemplo** |
| O botão **Carregar imagens de exemplo** não aparece | Pasta `web/examples/` ausente | Confira se as 11 fotos estão lá |
| `Erro ao carregar as imagens de exemplo` | Nome de arquivo diferente da lista `EXAMPLES` | Compare os nomes em `web/examples/` com `web/index.html` |
| A porta 8090 ou 8091 já está em uso | Outro programa usando a porta | Veja a seção [8.3](#83-trocar-as-portas) |
| O build falha ao instalar o Maned | Sem internet, ou versão inexistente | Confira a conexão e o `ARG MANED_VERSION` no `Dockerfile` |
| A página fica sem estilo e sem gráfico | O navegador está sem internet (CDN) | Conecte o navegador à internet |
| `maned-run: command not found` (sem Docker) | `~/.local/bin` fora do PATH | `export PATH="$HOME/.local/bin:$PATH"` |

---

## 11. Créditos das imagens

As 11 fotos de `web/examples/` vêm do **Wikimedia Commons**. Os créditos completos e os links
estão em `web/examples/credits.json`.

| Arquivo | Autor | Licença |
|---|---|---|
| `beach-sunny.jpg` | Derek Bennett | CC BY-SA 2.0 |
| `clouds-sky.jpg` | ADARSHluck | CC BY-SA 4.0 |
| `snow-hut.jpg` | Michal Klajban | CC BY-SA 4.0 |
| `white-dunes.jpg` | EgorovaSvetlana | CC BY-SA 4.0 |
| `white-flower.jpg` | Ser Amantio di Nicolao | CC BY-SA 4.0 |
| `candle-dark.jpg` | Islander61 | CC BY-SA 4.0 |
| `city-night.jpg` | David Kernan | CC BY 4.0 |
| `comet-night.jpg` | W.carter | CC BY-SA 4.0 |
| `forest-night.jpg` | Lauren Coleman | CC0 |
| `moon-night.jpg` | George E. Koronaios | CC BY-SA 4.0 |
| `starry-night.jpg` | ESO/B. Tafreshi (twanight.org) | CC BY 4.0 |
