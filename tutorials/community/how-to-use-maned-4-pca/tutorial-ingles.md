# Tutorial: how to run and use the PCA Explorer

> **Status.** `pca-explorer/` holds the Docker setup and builds the image from the original
> project in [`tutorials/PCA-tutorial`](../../PCA-tutorial), so the programs and the check are
> always the published ones. The pt-BR page and the 11 example photos described below are not
> in the repository yet. Until they are, the page shows its original English labels, the photos
> on this page do not load, and **Load Example Images** stays hidden: upload your own photos instead.

The **PCA Explorer** is a web page where you upload photos and the system shows, in a 3D plot,
which of them look alike. Each photo becomes **54 numbers** (brightness, edges, texture…), and
**Principal Component Analysis (PCA)** sums those 54 numbers up in **3**, which become the X, Y
and Z coordinates of a point in the plot.

This tutorial shows how to get the system running, how to use each part of the page, how to read
the results and how to call the programs directly from code. All the images used here are the
11 example photos that ship with the project, in `pca-explorer/web/examples/`.

| Dark photos (6) | | | | | |
|:---:|:---:|:---:|:---:|:---:|:---:|
| <img src="../pca-explorer/web/examples/candle-dark.jpg" width="120"> | <img src="../pca-explorer/web/examples/moon-night.jpg" width="120"> | <img src="../pca-explorer/web/examples/city-night.jpg" width="120"> | <img src="../pca-explorer/web/examples/starry-night.jpg" width="120"> | <img src="../pca-explorer/web/examples/comet-night.jpg" width="120"> | <img src="../pca-explorer/web/examples/forest-night.jpg" width="120"> |
| `candle-dark` | `moon-night` | `city-night` | `starry-night` | `comet-night` | `forest-night` |

| Bright photos (5) | | | | |
|:---:|:---:|:---:|:---:|:---:|
| <img src="../pca-explorer/web/examples/beach-sunny.jpg" width="120"> | <img src="../pca-explorer/web/examples/white-flower.jpg" width="90"> | <img src="../pca-explorer/web/examples/clouds-sky.jpg" width="120"> | <img src="../pca-explorer/web/examples/white-dunes.jpg" width="90"> | <img src="../pca-explorer/web/examples/snow-hut.jpg" width="120"> |
| `beach-sunny` | `white-flower` | `clouds-sky` | `white-dunes` | `snow-hut` |

> This file lives in the `tutorial/` folder, next to the `pca-explorer/` folder, and reads the
> images from `../pca-explorer/web/examples/`. Open it in VS Code (`Ctrl+Shift+V` shows the
> preview) or on GitHub to see the images. The example commands are run from inside the
> `pca-explorer/` folder.

> The page itself is in Brazilian Portuguese. Whenever this tutorial names a button or a panel, it
> gives the label exactly as it appears on screen, followed by its English meaning.

---

## Contents

1. [How the system is put together](#1-how-the-system-is-put-together)
2. [Prerequisites](#2-prerequisites)
3. [How to run it](#3-how-to-run-it)
4. [Using the page, step by step](#4-using-the-page-step-by-step)
5. [How to read the results](#5-how-to-read-the-results)
6. [Under the hood: the code](#6-under-the-hood-the-code)
7. [Using the programs without the page](#7-using-the-programs-without-the-page)
8. [Customizing](#8-customizing)
9. [Checking that the calculations are right](#9-checking-that-the-calculations-are-right)
10. [Common problems](#10-common-problems)
11. [Image credits](#11-image-credits)

---

## 1. How the system is put together

The system has three parts: the page in the browser and two programs written in **Maned**
(`.mnd` files), each one running on its own `maned-serve` server.

```
 ┌──────────────────────────┐   POST {"gray": 128×128}   ┌───────────────────────────┐
 │         Browser          │ ─────────────────────────▶ │  features.mnd  · :8090    │
 │  web/index.html          │ ◀───────────────────────── │  1 photo → 54 numbers     │
 │  · shrinks it to 128×128 │      {"row": [54 numbers]} │  (also serves the page)   │
 │  · converts it to gray   │                            └───────────────────────────┘
 │  · stores it in IndexedDB│   POST {"x": n × 54}       ┌───────────────────────────┐
 │  · draws the 3D plot     │ ─────────────────────────▶ │  pca.mnd       · :8091    │
 │                          │ ◀───────────────────────── │  n×54 → 3 numbers/photo   │
 └──────────────────────────┘  scores, loadings, ...     └───────────────────────────┘
```

| File | What it does |
|---|---|
| `web/index.html` | The page (plain HTML and JavaScript): photo upload, grayscale conversion, 3D plot (Plotly) and tables |
| `web/examples/` | The 11 example photos and their credits (`credits.json`). This folder is what makes the **Carregar imagens de exemplo** ("Load example images") button appear |
| `features.mnd` | Takes one 128×128 grayscale photo and returns its 54 features |
| `pca.mnd` | Takes the features of every photo and returns a PCA with 3 components |
| `serve.sh` | Starts both servers: `features.mnd` on port **8090** and `pca.mnd` on **8091** |
| `Dockerfile` / `docker-compose.yml` | Package everything into a Docker image, so you don't need to install Maned |
| `check/` | Tests that compare the results with numpy |

No data stays on the server. The photos, the labels and the 54 numbers of each photo are kept in
your **browser's IndexedDB**.

---

## 2. Prerequisites

| How you run it | What you need |
|---|---|
| **With Docker** (recommended; works on Windows, Linux and macOS) | Docker Desktop, or Docker Engine with Compose v2, running |
| **Without Docker** (Linux and macOS only) | Maned **0.4.3 or newer** (`maned-run` and `maned-serve` on the PATH) |

In both cases:

- ports **8090** and **8091** must be free;
- the browser needs **internet access**, because the page loads Bootstrap and Plotly from a CDN.

---

## 3. How to run it

### 3.1 With Docker (recommended)

Open a terminal in the project folder and start the container. The first time, Docker downloads
Debian and installs Maned 0.4.3, which takes a few minutes.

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

Check that both servers answered. Both lines should print `200`:

```powershell
# Windows (PowerShell): use curl.exe, not the "curl" alias
curl.exe -s -o NUL -w "%{http_code}`n" http://localhost:8090/health
curl.exe -s -o NUL -w "%{http_code}`n" http://localhost:8091/health
```

```sh
# Linux / macOS
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8090/health
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8091/health
```

Now open **<http://localhost:8090>** in the browser.

> **Important:** use exactly `localhost`, not `127.0.0.1`. The PCA server only accepts requests
> coming from `http://localhost:8090` (a CORS rule). With any other address, the page opens but
> the plot does not appear.

Everyday commands:

```sh
docker compose ps                 # check that the container is up ("healthy")
docker compose logs -f            # follow the logs of both servers
docker compose down               # stop and remove the container
```

The `web/` folder is mounted inside the container (see `volumes` in `docker-compose.yml`). That
is why editing the page or swapping photos in `web/examples/` **does not need a rebuild**: just
reload the browser.

### 3.2 Without Docker (Linux or macOS)

Install Maned. The official installer puts `maned-run`, `maned-serve` and `maned-lint` in
`~/.local/bin` and does not use `sudo`:

```sh
curl -fsSL https://fabianodicheti.github.io/maned/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"   # add this line to the end of ~/.bashrc
maned-run --version                    # must be 0.4.3 or newer
```

Then start both servers with the project's script:

```sh
sh ../../PCA-tutorial/serve.sh   # from this folder; keeps the terminal busy, Ctrl+C stops both servers
```

And open **<http://localhost:8090>**.

`serve.sh` is short. These are the two lines that matter:

```sh
"$MANED_SERVE" features.mnd --port 8090 --host 0.0.0.0 --workers 8 --static web &
"$MANED_SERVE" pca.mnd      --port 8091 --host 0.0.0.0 --workers 8 --cors "${CORS_ORIGIN:-http://localhost:8090}" &
```

| Option | What it is for |
|---|---|
| `--static web` | Makes the port 8090 server also deliver the page (`web/index.html`) and the example photos |
| `--cors ...` | Allows the page (port 8090) to call the PCA server (port 8091) |
| `--workers 8` | The browser keeps connections open, and each one takes up a *worker* |
| `--host 0.0.0.0` | Needed in Docker; without it the server only listens inside the container |

If `maned-serve` is not on the PATH, say where it is:
`MANED_SERVE=/path/to/maned-serve sh serve.sh`.

### 3.3 Opening it in VS Code

The project includes the file `trabalho-ia.code-workspace`. Open it in VS Code
(**File → Open Workspace from File**) and run the commands above in the integrated terminal
(`` Ctrl+` ``). There is no syntax-highlighting extension for `.mnd`; the files open as plain
text.

---

## 4. Using the page, step by step

The page has five areas: **Envio de Imagem** ("Image upload"), **Imagens processadas**
("Processed images"), **Processamento** ("Processing"), **Visualização 3D** ("3D view") and
**Componentes Principais (PCA)** ("Principal Components").

### 4.1 Loading the example photos

The quickest way to see the system working is to click **Carregar imagens de exemplo** ("Load
example images"). The page fetches the 11 photos from `web/examples/`, processes them one by one
and, at the end, computes the PCA.

<img src="../pca-explorer/web/examples/candle-dark.jpg" width="160"> <img src="../pca-explorer/web/examples/snow-hut.jpg" width="160">

*The two extremes of the set: `candle-dark.jpg` (mean brightness 9.4) and `snow-hut.jpg` (mean
brightness 159.8).*

> The button only appears if the `web/examples/` folder exists. The published copy of the
> original tutorial does not include it; this project does.

### 4.2 Uploading your own photos

1. In **Envio de Imagem** ("Image upload"), click **Selecione uma imagem (PNG, JPG)** ("Select an
   image") and pick a file.
2. Click **Enviar** ("Send").

As soon as the photo arrives, the browser does two things before sending it to the server:

- **it shrinks it to 128×128 pixels**, ignoring the aspect ratio. Photos that are not square get
  "squeezed". For example, `white-flower.jpg` (960×1280, portrait) and `starry-night.jpg`
  (960×360, landscape) both become the same 128×128 square;
- **it converts it to grayscale**: each pixel becomes a number from 0 (black) to 255 (white).

<img src="../pca-explorer/web/examples/white-flower.jpg" width="120"> <img src="../pca-explorer/web/examples/starry-night.jpg" width="260">

*`white-flower.jpg` (portrait) and `starry-night.jpg` (landscape): both reach `features.mnd` as
128×128.*

> **At least 3 photos** are needed for the plot and the components card to appear, because the
> PCA computes 3 components. Until then, the page shows
> "Adicione pelo menos 3 imagens para ver os componentes" ("Add at least 3 images to see the
> components").

### 4.3 The processing panel

Click a thumbnail under **Imagens processadas** ("Processed images") to open the
**Processamento** ("Processing") panel. It shows:

| Element | What it does |
|---|---|
| **Rótulo adicional** ("Extra label") + **Salvar rótulo** ("Save label") | Gives the photo a name (for example, "night" or "beach"). The label can be shown on the plot points |
| **Extrair características** ("Extract features") | Recomputes the 54 numbers. It is only enabled if the extraction failed when the photo was uploaded |
| **Excluir imagem** ("Delete image") | Deletes the photo from the browser and recomputes the PCA without it |
| **Características** ("Features") tab | Shows the **Imagem processada** ("Processed image", the 128×128 grayscale version), the **Vetor da imagem** ("Image vector", the first pixels) and the **Vetor de características** ("Feature vector", the 54 measures) |

The 54 measures come in this order:

| Position | Names on the page | What it measures |
|---|---|---|
| 0 to 31 | `hist_00` … `hist_31` | Brightness histogram in 32 bins: how bright or dark the photo is |
| 32 and 33 | `gradient_mean`, `gradient_std` | Edges (Sobel filter): amount of outlines and texture |
| 34 to 41 | `block1_mean` … `block4_std` | The photo split into 4 horizontal bands: where the light is, from top to bottom |
| 42 to 51 | `singular_1` … `singular_10` | Singular values: how "simple" the structure of the photo is |
| 52 and 53 | `freq_low`, `freq_high` | Frequency (FFT): a smooth photo or one full of fine detail |

### 4.4 The 3D plot

In **Visualização 3D dos Vetores das Imagens** ("3D view of the image vectors"), each photo is a
point. The axes are the three principal components, and each axis title shows how much of the
variation it explains, for example `PC1 (85.7%)`.

- **Drag** to rotate, use the **mouse wheel** to zoom and **hover** over a point to see the
  photo's name.
- Under **Mostrar nos pontos** ("Show on the points"), choose what appears next to each point:
  **Arquivo** ("File", the file name), **Rótulo** ("Label", the label you saved) or **Ambos**
  ("Both").

### 4.5 The "Componentes Principais (PCA)" card

Right below the plot are the PCA numbers, in three tables:

| Table | What it shows |
|---|---|
| **Variância explicada** ("Explained variance") | How much of the total difference between the photos each component holds, and the running total |
| **Coordenadas das imagens** ("Image coordinates") | The 3 numbers (PC1, PC2, PC3) of each photo: these are the plot coordinates |
| **Maiores pesos (loadings)** ("Largest weights") | The measures that weigh most in each component. **Todos os 54 pesos** ("All 54 weights") opens the full list |

### 4.6 Where the data is kept

Everything is kept in the browser's **IndexedDB**, in a database called `pca-images`. So:

- the photos are still there when you reload the page;
- another browser, or another person, does not see your photos;
- to start from scratch, use **Excluir imagem** ("Delete image") on each photo, or clear the
  site data in the browser (in Chrome: `F12` → **Application** → **Storage** →
  **Clear site data**).

---

## 5. How to read the results

With the 11 example photos, this was the result:

| Component | Explained variance | Cumulative |
|---|---:|---:|
| **PC1** | **85.71%** | 85.71% |
| PC2 | 7.28% | 92.98% |
| PC3 | 3.30% | 96.28% |

In other words, **3 numbers per photo hold 96.3% of the difference** that the original 54 numbers
showed.

> The numbers may vary slightly on your computer. The resizing done by the browser changes a
> little from one browser to another, and that changes the input pixels. With the original
> tutorial's photos, for example, PC1 was 91.4%.

### 5.1 PC1: brightness splits the two groups

| Photo | Group | PC1 | PC2 | PC3 |
|---|---|---:|---:|---:|
| <img src="../pca-explorer/web/examples/candle-dark.jpg" width="70"> `candle-dark` | dark | **−137.093** | −6.464 | −2.819 |
| <img src="../pca-explorer/web/examples/moon-night.jpg" width="70"> `moon-night` | dark | **−104.608** | −2.023 | −6.049 |
| <img src="../pca-explorer/web/examples/city-night.jpg" width="70"> `city-night` | dark | **−96.965** | −11.025 | 15.754 |
| <img src="../pca-explorer/web/examples/starry-night.jpg" width="70"> `starry-night` | dark | **−71.798** | 4.982 | −3.616 |
| <img src="../pca-explorer/web/examples/forest-night.jpg" width="70"> `forest-night` | dark | **−64.497** | −44.343 | 5.280 |
| <img src="../pca-explorer/web/examples/comet-night.jpg" width="70"> `comet-night` | dark | **−51.469** | 33.323 | −11.180 |
| <img src="../pca-explorer/web/examples/beach-sunny.jpg" width="70"> `beach-sunny` | bright | **+53.559** | 5.119 | 29.041 |
| <img src="../pca-explorer/web/examples/white-flower.jpg" width="50"> `white-flower` | bright | **+74.975** | 64.502 | 15.170 |
| <img src="../pca-explorer/web/examples/clouds-sky.jpg" width="70"> `clouds-sky` | bright | **+80.127** | 10.726 | −51.412 |
| <img src="../pca-explorer/web/examples/white-dunes.jpg" width="50"> `white-dunes` | bright | **+153.531** | −7.140 | 16.310 |
| <img src="../pca-explorer/web/examples/snow-hut.jpg" width="70"> `snow-hut` | bright | **+164.237** | −47.659 | −6.476 |

**Every dark photo has a negative PC1, and every bright photo has a positive PC1.** The PCA was
given no label saying what "dark" or "bright" is: on its own, it found that brightness is what
sets these photos apart the most.

### 5.2 PC2 and PC3: edges and where the light is

The **loadings** (weights) tell what each component measures:

| Component | Measures that weigh most | Reading |
|---|---|---|
| **PC1** | `block1_mean` to `block4_mean`, all ≈ 0.5 | **Overall brightness** of the photo |
| **PC2** | `gradient_mean` (0.588), `gradient_std` (0.433) | **Edges and texture** |
| **PC3** | `block4_mean` (+0.648) against `block3_mean` (−0.507) | **Where the light is**: brighter at the bottom or at the top |

Two examples to see this in the photos:

<img src="../pca-explorer/web/examples/white-flower.jpg" width="110"> <img src="../pca-explorer/web/examples/forest-night.jpg" width="160">

*On PC2, `white-flower` (+64.5, many edges on the drops and petals) and `forest-night` (−44.3)
end up on opposite sides.*

<img src="../pca-explorer/web/examples/clouds-sky.jpg" width="160">

*On PC3, `clouds-sky` (−51.4) moves away from all the others: its light is spread differently
from top to bottom.*

### 5.3 Why the histogram barely counts

This project's PCA **only centers** the data (subtracts each measure's mean), without
standardizing it. So measures with large numbers dominate. The brightness bands go up to 255,
while the histogram and the singular values sit between 0 and 1. That is why PC1 became
"brightness" and the histogram barely shows up in the loadings. Section
[8.1](#81-giving-every-measure-the-same-weight-standardize) shows how to change that.

---

## 6. Under the hood: the code

### 6.1 Browser: photo → 128×128 grayscale matrix

Maned has no function to resize images, so this is done on a browser `canvas`, in
`web/index.html`:

```javascript
// Shrinks to 128×128 (ignoring the aspect ratio) and converts to gray with OpenCV's weights
async function imageToGray(blob) {
    const bitmap = await createImageBitmap(blob);
    const canvas = document.createElement('canvas');
    canvas.width = IMAGE_SIZE;   // 128
    canvas.height = IMAGE_SIZE;  // 128
    const context = canvas.getContext('2d', { willReadFrequently: true });
    context.fillStyle = 'black';                  // transparent pixels become black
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
    return { gray, processedUrl: canvas.toDataURL('image/png') };  // (simplified excerpt)
}
```

The formula `0.299·R + 0.587·G + 0.114·B` is luminance (the ITU-R BT.601 standard). Green
weighs more because the human eye is more sensitive to it.

### 6.2 `features.mnd`: 128×128 → 54 numbers

The program's header sums up what it returns:

```
# The browser sends a [128,128] grayscale image; this answers a [1,54] row, in
# this order, every value multiplied by 1000:
#
#     0..31   intensity histogram, 32 bins, as a share of the pixels
#     32..33  Sobel gradient magnitude: mean, standard deviation
#     34..41  four horizontal blocks: mean, standard deviation of each
#     42..51  top 10 singular values / the sum of all singular values
#     52..53  20 ln|DFT|: mean of the low bins, mean of the high bins

in::gray = csv();                           # [128,128], values 0..255
...
out::row = csv("row.csv");
```

All the computation uses **integers only** (int32). That is why the values come back
**multiplied by 1000**: `9.375` arrives as `9375`. The page divides by 1000 before sending them
to the PCA.

### 6.3 `pca.mnd`: n × 54 → PCA with 3 components

The PCA program is practically a single line, using the built-in `calc::ml::pca`:

```
mnd::quantres=3;          # 3 decimal places

in::x = csv();            # [n,54]: one row per photo

calc::ml::pca fit(x) {
    components: 3
} return model, scores, loadings, variance, explained, total;

out::scores    = csv("scores.csv");     # [n,3]  coordinates of each photo
out::loadings  = csv("loadings.csv");   # [54,3] weight of each measure in each component
out::variance  = csv("variance.csv");   # [3,1]  variance of each component
out::explained = csv("explained.csv");  # [3,1]  % of the total variance
out::total     = csv("total.csv");      # [1]    total variance of the data
```

It follows the same recipe as scikit-learn's `PCA`: it centers the data, computes the
covariance, finds the eigenvectors and adjusts the sign so that the largest weight of each
component is positive.

### 6.4 How the page calls both servers

```javascript
const FEATURES_URL = '/run.json';                                   // same port as the page (8090)
const PCA_PORT = location.port ? String(Number(location.port) + 1) : '8091';  // always "port + 1"
const PCA_URL = `${location.protocol}//${location.hostname}:${PCA_PORT}/run.json`;

// 1) one photo → 54 numbers
const outputs = await postJson(FEATURES_URL, { gray });
record.vector = outputs.row[0];

// 2) every photo → PCA (from the 3rd one on)
const pca = await postJson(PCA_URL, { x: records.map(r => r.vector.map(v => v / 1000)) });
// pca.scores, pca.loadings, pca.variance, pca.explained, pca.total
```

---

## 7. Using the programs without the page

Each `maned-serve` is a small HTTP API. Besides `/run.json`, it answers on `/health`, `/run`,
`/frame` and `/frame.csv`. With the system running, you can use the programs from any language.

### 7.1 Building a photo's JSON (Python)

The script below does the same as the browser: it shrinks the photo to 128×128 and converts it to
grayscale. It needs Pillow (`pip install pillow`).

```python
# image_to_json.py: turns a photo into the JSON that features.mnd expects
# Usage: python image_to_json.py web/examples/candle-dark.jpg > gray.json
import json, sys
from PIL import Image

img = Image.open(sys.argv[1]).convert("RGB").resize((128, 128), Image.LANCZOS)
gray = [[round(0.299 * r + 0.587 * g + 0.114 * b)
         for (r, g, b) in (img.getpixel((x, y)) for x in range(128))]
        for y in range(128)]
print(json.dumps({"gray": gray}))
```

Tested with the example photos, the mean brightness of the matrix it builds matches the project's
results: **9.4** for `candle-dark.jpg` and **159.8** for `snow-hut.jpg`.

### 7.2 Asking for the 54 features

```powershell
# Windows (PowerShell)
python image_to_json.py web/examples/candle-dark.jpg > gray.json
Invoke-RestMethod -Method Post -Uri http://localhost:8090/run.json `
                  -ContentType "application/json" -InFile gray.json
```

```sh
# Linux / macOS
python3 image_to_json.py web/examples/candle-dark.jpg > gray.json
curl -s -X POST http://localhost:8090/run.json \
     -H "Content-Type: application/json" -d @gray.json
```

The answer is a JSON object with the key `row`: a list with **one row of 54 integers**, in the
order of the table in section 4.3 and with each value multiplied by 1000:

```text
{ "row": [[ hist_00, hist_01, ..., hist_31, gradient_mean, gradient_std,
            block1_mean, ..., block4_std, singular_1, ..., singular_10,
            freq_low, freq_high ]] }
```

For example, a `hist_00` of `500` means that 0.500 (half) of the pixels fell into the darkest bin
of the histogram.

### 7.3 Running the whole flow from code (Python)

This script sends the 11 example photos, gathers the 54 measures of each one and asks for the
PCA, just as the page does. It only uses the standard library and Pillow.

```python
# pca_examples.py: runs the whole PCA Explorer from code
# Usage (with the system running): python pca_examples.py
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
    rows.append([v / 1000 for v in row])          # undo the ×1000, as the page does

pca = post("http://localhost:8091/run.json", {"x": rows})

print("Explained variance:", [round(e[0], 2) for e in pca["explained"]])
for f, (pc1, pc2, pc3) in zip(files, pca["scores"]):
    print(f"{os.path.basename(f):18} PC1={pc1:9.3f}  PC2={pc2:8.3f}  PC3={pc3:8.3f}")
```

The script prints the explained variance of the 3 components and, for each photo, its three
numbers (PC1, PC2 and PC3). The values come out close to those in the section 5 table, with small
differences, because Pillow resizes the photos a little differently from the browser. The
pattern stays the same: the dark photos get a negative PC1 and the bright ones a positive PC1.

> Calling port 8091 from a script does not run into CORS: that rule only applies to pages opened
> in the browser.

---

## 8. Customizing

### 8.1 Giving every measure the same weight (`standardize`)

To make the histogram and the singular values count as much as brightness, ask the PCA to
**standardize** the measures (divide each one by its standard deviation). In `pca.mnd`:

```
calc::ml::pca fit(x) {
    components: 3,
    standardize: true
} return model, scores, loadings, variance, explained, total;
```

With Docker, `pca.mnd` is copied into the image, so you need to rebuild:
`docker compose up -d --build`. Without Docker, just stop it (`Ctrl+C`) and run `sh serve.sh`
again. PC1 stops being "just brightness", and the loadings become more spread out.

### 8.2 Swapping the example photos

1. Put the files in `web/examples/`.
2. Update the `EXAMPLES` list in `web/index.html`:

```javascript
const EXAMPLES = ['candle-dark.jpg', 'moon-night.jpg', 'city-night.jpg', 'starry-night.jpg',
                  'comet-night.jpg', 'forest-night.jpg',
                  'beach-sunny.jpg', 'white-flower.jpg', 'clouds-sky.jpg', 'white-dunes.jpg', 'snow-hut.jpg'];
```

3. Reload the page. Since `web/` is mounted in the container, no rebuild is needed.

### 8.3 Changing the ports

The page always looks for the PCA on **the page's port + 1**. If 8090 and 8091 are taken, use two
**consecutive** ports and adjust `CORS_ORIGIN` in `docker-compose.yml`:

```yaml
    ports:
      - "18090:8090"
      - "18091:8091"
    environment:
      CORS_ORIGIN: "http://localhost:18090"
```

Then open <http://localhost:18090>.

---

## 9. Checking that the calculations are right

The project includes a test that runs both programs on the 11 photos stored in
`check/expected.dqt` and compares everything with the answers from **numpy** and
**scikit-learn**:

```sh
# With Docker
docker compose run --rm --entrypoint sh pca-explorer check/check.sh

# Without Docker
sh check/check.sh
```

Expected output (the last line is what matters most):

```
ok    features match numpy
ok    fft2d keeps each image's energy
...
ok    PCA matches numpy, and obeys what any PCA must
RESULT: all checks passed
```

It checks three things: the 54 features match numpy; the FFT keeps each photo's energy; and the
PCA obeys the rules every PCA must obey (components perpendicular to each other, percentages that
don't go past 100%).

---

## 10. Common problems

| Symptom | Likely cause | Fix |
|---|---|---|
| The page opens, but the plot does not appear | An address other than `localhost` (CORS) | Open exactly <http://localhost:8090> |
| `Could not reach ... Is serve.sh running?` | The servers are not running | `docker compose ps`, or run `sh serve.sh` again |
| Empty plot with "Adicione pelo menos 3 imagens" ("Add at least 3 images") | Fewer than 3 photos | Upload more photos or click **Carregar imagens de exemplo** ("Load example images") |
| The **Carregar imagens de exemplo** button does not appear | The `web/examples/` folder is missing | Check that the 11 photos are there |
| `Erro ao carregar as imagens de exemplo` ("Error loading the example images") | A file name differs from the `EXAMPLES` list | Compare the names in `web/examples/` with `web/index.html` |
| Port 8090 or 8091 is already in use | Another program is using the port | See section [8.3](#83-changing-the-ports) |
| The build fails while installing Maned | No internet, or a version that does not exist | Check the connection and `ARG MANED_VERSION` in the `Dockerfile` |
| The page has no styling and no plot | The browser has no internet access (CDN) | Connect the browser to the internet |
| `maned-run: command not found` (without Docker) | `~/.local/bin` is not on the PATH | `export PATH="$HOME/.local/bin:$PATH"` |

---

## 11. Image credits

The 11 photos in `web/examples/` come from **Wikimedia Commons**. The full credits and links are
in `web/examples/credits.json`.

| File | Author | License |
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
