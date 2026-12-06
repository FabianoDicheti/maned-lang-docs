# PCA Explorer — projeto do tutorial (Maned) rodando em Docker

A pasta `pca-explorer/` empacota o projeto do tutorial <https://maned-lang.com/tutorial-pca.html>
numa imagem Docker, para rodar sem instalar o Maned no sistema. Os programas, a página e a
verificação vêm de [`tutorials/PCA-tutorial`](../../PCA-tutorial): a imagem é montada a partir
dessa pasta, então nunca fica desatualizada em relação ao projeto publicado.

Os tutoriais passo a passo: [português](tutorial.md) · [English](tutorial-ingles.md).

## O que tem aqui

| Arquivo | O que é |
|---|---|
| `pca-explorer/Dockerfile` | Debian + instalador oficial do Maned 0.4.3 + os arquivos de `tutorials/PCA-tutorial` |
| `pca-explorer/Dockerfile.dockerignore` | manda para o build só o `PCA-tutorial/` e o `serve.sh` (o contexto é `tutorials/`) |
| `pca-explorer/docker-compose.yml` | monta a imagem, publica as portas 8090/8091 e monta `PCA-tutorial/web` como volume |
| `pca-explorer/serve.sh` | sobe `features.mnd` na 8090 (com `--static web`) e `pca.mnd` na 8091 (com `--cors`), em `0.0.0.0` |
| `tutorial.md`, `tutorial-ingles.md` | o tutorial de uso, em português e em inglês |

Vindos de [`tutorials/PCA-tutorial`](../../PCA-tutorial): `features.mnd` (1 imagem `[128,128]` em
tons de cinza → 54 números), `pca.mnd` (`[n,54]` → scores, loadings, variâncias), `web/index.html`
(a página: upload, canvas 128×128, IndexedDB, plot 3D Plotly) e `check/` (os dois programas contra
as respostas do numpy).

> **Ainda não incluídos:** a página traduzida para pt-BR e as 11 fotos de exemplo do Wikimedia
> Commons (`web/examples/` + `credits.json`) que os tutoriais mostram. Sem `web/examples/`, o botão
> **Load Example Images** fica escondido; envie suas próprias PNG/JPG.

## Como rodar

```powershell
cd pca-explorer
docker compose up -d --build
```

Abra <http://localhost:8090> — precisa ser `localhost` (o CORS libera exatamente essa origem).
Envie suas próprias PNG/JPG (ou clique em **Load Example Images**, se você tiver um `web/examples/`).

Se o `docker compose` não existir na sua instalação, o binário separado `docker-compose` aceita os
mesmos comandos.

Sem Docker (Linux ou macOS, com o Maned 0.4.3+ no PATH), a partir desta pasta:

```sh
sh ../../PCA-tutorial/serve.sh
```

Para parar:

```powershell
docker compose down
```

Verificação numérica (compara com as respostas do numpy embutidas em `check/expected.dqt`):

```powershell
docker compose run --rm --entrypoint sh pca-explorer check/check.sh
```

## Notas

* `web/examples/` é o que faz aparecer o botão **Load Example Images** na página.
* `../../PCA-tutorial/web` é montado como volume: editar a página, ou acrescentar `web/examples/`,
  não exige rebuild.
* O Docker precisa enxergar a pasta do repositório para montar o volume. Com Docker Desktop ou
  Colima, deixe o clone dentro da sua pasta pessoal (`~`), que é compartilhada por padrão.
* `serve.sh` usa `--host 0.0.0.0` porque, sem isso, o `maned-serve` escuta só em `127.0.0.1`
  dentro do contêiner e o Docker não consegue encaminhar as portas.
* A página carrega Bootstrap e Plotly de CDN, então o navegador precisa de internet.
* A porta do servidor de PCA é calculada pela página como "porta atual + 1". Se mudar as portas
  no compose, mantenha-as consecutivas e ajuste `CORS_ORIGIN`.
