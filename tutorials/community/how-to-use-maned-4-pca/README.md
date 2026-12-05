# PCA Explorer — projeto do tutorial (Maned) rodando em Docker

A pasta `pca-explorer/` é o projeto do tutorial <https://maned-lang.com/tutorial-pca.html>
(original em <https://github.com/FabianoDicheti/maned-lang-docs/tree/main/tutorials/PCA-tutorial>)
empacotado em uma imagem Docker, para rodar sem instalar o Maned no sistema.

## O que tem aqui

| Arquivo | O que é |
|---|---|
| `features.mnd` | programa Maned: 1 imagem `[128,128]` em tons de cinza → 54 números (histograma, Sobel, 4 blocos, valores singulares, frequência) |
| `pca.mnd` | programa Maned: `[n,54]` → scores, loadings, variâncias, variância explicada e total |
| `web/index.html` | a página (HTML/JS puro): upload, canvas 128×128, IndexedDB, plot 3D Plotly e tabelas |
| `web/examples/` | 11 imagens de exemplo do Wikimedia Commons (6 escuras + 5 claras) e `credits.json` |
| `check/` | verificação dos dois programas contra as respostas do numpy |
| `Dockerfile` / `docker-compose.yml` | imagem Debian + instalador oficial do Maned, e o compose que publica as portas |
| `serve.sh` | sobe `features.mnd` na 8090 (com `--static web`) e `pca.mnd` na 8091 (com `--cors`) |
| `README-tutorial.md` | README original do tutorial, mantido para referência |

## Como rodar

```powershell
cd pca-explorer
docker compose up -d --build
```

Abra <http://localhost:8090> — precisa ser `localhost` (o CORS libera exatamente essa origem).
Clique em **Carregar imagens de exemplo** ou envie suas próprias PNG/JPG.

Para parar:

```powershell
docker compose down
```

Verificação numérica (compara com as respostas do numpy embutidas em `check/expected.dqt`):

```powershell
docker compose run --rm --entrypoint sh pca-explorer check/check.sh
```

## Notas

* `web/examples/` é o que faz aparecer o botão **Carregar imagens de exemplo** na página.
  As imagens estão lá com a atribuição em `credits.json`.
* `web/` é montado como volume: trocar/editar arquivos da página não exige rebuild.
* A interface foi traduzida para pt-BR; a lógica dos programas `.mnd` é a original do tutorial.
* `serve.sh` usa `--host 0.0.0.0` porque, sem isso, o `maned-serve` escuta só em `127.0.0.1`
  dentro do contêiner e o Docker não consegue encaminhar as portas.
* A página carrega Bootstrap e Plotly de CDN, então o navegador precisa de internet.
* A porta do servidor de PCA é calculada pela página como "porta atual + 1". Se mudar as portas
  no compose, mantenha-as consecutivas e ajuste `CORS_ORIGIN`.
