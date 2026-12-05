# Agente de setup do PCA — tutorial

🇺🇸 [Read in English](../en/README.md)

Um guia do assistente do Claude Code que fica em
[`tutorials/pca-setup-agent`](../../pca-setup-agent): para que ele serve, o que é preciso e como
usar cada um dos comandos.

## O que é

O agente de setup do PCA é um **assistente do Claude Code** que instala um **explorador de
imagens com PCA** no seu computador, numa pasta só sua, e explica tudo em palavras simples.

O explorador é uma página web. Você envia imagens, e cada uma vira **54 números**: brilho,
bordas, onde está a luz, estrutura e frequência. A análise de componentes principais (PCA)
reduz esses 54 números a **3**, que aparecem num gráfico 3D com os valores dos componentes ao
lado. Tudo o que faz conta é um programa Maned que usa só números inteiros e roda atrás do
`maned-serve`.

O projeto que ele instala é o [`../../PCA-tutorial`](../../PCA-tutorial), explicado passo a passo
em <https://maned-lang.com/tutorial-pca.html>. O agente nunca altera essa pasta. Ele a copia
para `~/pca-<nome>`, e é essa cópia que você personaliza e roda.

## Para que serve

| se você quer... | o agente... |
|---|---|
| ver o PCA funcionando sem nunca ter aberto um terminal | roda cada comando por você, um de cada vez, pergunta antes de cada um e explica o que aconteceu |
| entender o que é PCA | conta como uma história (uma cesta com 12 frutas), com um exemplo pequeno que dá para conferir a lápis e um quiz curto |
| ter um explorador de imagens com a sua marca | coloca o nome da sua marca na página e as suas imagens (ou as 11 do tutorial) no botão **Load Example Images** |
| confiar nos números | confere o PCA só com inteiros contra o numpy antes de você abrir o navegador |
| rodar PCA nos seus próprios dados (um CSV) | roda um modelo pronto na sua tabela e lê o resultado com você |
| escrever um programa de PCA você mesmo | constrói junto com você, uma linha de cada vez, de uma tabela de frutas até um modelo salvo |

**O que ele não faz:**

- Nunca apaga nem sobrescreve seus arquivos. Só copia para uma pasta se ela ainda não existir, e
  copia suas imagens sem mover nem renomear os originais.
- Não roda `sudo`. Os comandos que precisam disso, como instalar o `git`, são mostrados para
  você mesmo rodar.
- Não guarda nada num servidor. Suas imagens, rótulos e números ficam no IndexedDB do seu
  navegador. O `maned-serve` só escuta neste computador (127.0.0.1) e não tem login.

## O que você precisa

- **Claude Code** e uma conta Claude. Instalação: <https://claude.com/claude-code>
- **macOS 11+ ou Linux** com glibc 2.35+ (Ubuntu 22.04, Debian 12, Fedora 36 ou mais novo).
  No Windows, só pelo **WSL** com Ubuntu 22.04 ou mais novo.
- **Maned 0.4.3 ou mais novo** (`maned-run`, `maned-serve`). O agente instala ou atualiza.
- Um navegador com **acesso à internet**: a página carrega o Plotly e o Bootstrap de uma CDN.
- Imagens são opcionais. Com pelo menos **3** suas (PNG ou JPEG), o gráfico mostra as suas.
  Sem nenhuma, o agente gera as 11 imagens de exemplo do tutorial e o gráfico funciona do mesmo
  jeito.
- Cerca de 15 minutos e menos de 1 MB de disco.

## Começo rápido

```sh
git clone https://github.com/FabianoDicheti/maned-lang-docs
cd maned-lang-docs/tutorials/pca-setup-agent
claude
```

Inicie o `claude` **dentro da pasta `tutorials/pca-setup-agent`**: é isso que carrega o
assistente (três skills, três comandos e um subagente, todos em `.claude/`). No Windows, faça
isso no terminal do WSL (Ubuntu), não no PowerShell.

Depois diga o que você quer com suas palavras ("quero um projeto PCA da minha marca",
"explorar minhas imagens com PCA") ou digite um dos comandos abaixo.

> **Nada roda sem o seu sim.** O Claude Code pergunta antes de cada comando. Aperte **Enter**
> para permitir ou **Esc** para parar. O agente responde no idioma em que você escrever.

## Os comandos

| digite | para quê | tempo |
|---|---|---|
| `/setup` | instalar e rodar o explorador do zero | ~15 min |
| `/explain` | entender o PCA e o que aparece na tela | quanto você quiser |
| `/build` | escrever um programa de PCA em Maned junto com o agente | ~20 min |
| "qual é o meu status?" | um check-up somente leitura da instalação | segundos |

### `/setup` — instalar o explorador

Ele começa com **três perguntas**, numa mensagem só:

1. **Um nome** para o projeto ou a marca. Ele vira a pasta `~/pca-<nome>`, em minúsculas e sem
   espaços ("Café Aurora" → `~/pca-cafe-aurora`).
2. **Seu computador**: macOS, Linux ou Windows (Windows só pelo WSL).
3. **Imagens**: você tem pelo menos 3 imagens PNG ou JPEG? Se não tiver, o agente oferece as 11
   imagens de exemplo do tutorial.

Depois ele segue estes passos, um comando de cada vez:

| passo | o que acontece |
|---|---|
| 1. Três perguntas | nome, sistema, imagens |
| 2. Verificação inicial | confere o sistema (glibc, versão do macOS, WSL), o `git`, o `curl` e o Maned 0.4.3+; instala o Maned se ele não estiver lá |
| 3. Pasta do projeto | copia o `../PCA-tutorial` para `~/pca-<nome>` (só se a pasta ainda não existir) e corrige as quebras de linha do Windows nos scripts |
| 4. Provar a matemática | roda o `check/check.sh`: os dois programas em 11 imagens guardadas, comparados com o numpy. O esperado é `RESULT: all checks passed` |
| 5. Deixar com a sua cara *(opcional)* | **a.** nome da marca no título e no cabeçalho da página · **b.** imagens de exemplo (as suas ou as 11 do tutorial) · **c.** `standardize: true` no `pca.mnd`, depois de explicar a troca |
| 6. Servir | inicia dois servidores `maned-serve`: o `features.mnd` na porta **8090** e o `pca.mnd` na porta **8091** |
| 7. Usar | abra **http://localhost:8090**, envie imagens (ou clique em **Load Example Images**) e leiam juntos o gráfico 3D |
| 8. Parar e voltar | `Ctrl+C` para; `cd ~/pca-<nome> && sh serve.sh` traz de volta |
| 9. PCA numa tabela *(opcional)* | a cesta de frutas (`/build`), a tabela de exemplo de estudantes ou o seu próprio CSV |

Nos **passos-chave** (4, 5b, 6–7 e 9), o agente para e conversa com você:

1. **Antes**: o que vai acontecer e por que isso importa.
2. **Depois**: o que aconteceu, mais uma *espiada* em algo concreto. Por exemplo, como o
   computador "vê" a foto de um pato como 54 números, ou qual imagem fica em cada ponta do PC1.
3. **Uma escolha**: *"Continuar, explicar melhor ou mostrar mais?"* Ele espera a sua resposta.

O `/setup` **retoma de onde parou**. Se você parar no meio e rodar de novo, ele detecta o que já
está feito (Maned instalado, pasta copiada, servidores rodando) e pula essas partes.

### `/explain` — entender o PCA

O `/explain` sozinho mostra um menu:

1. **A versão de um minuto**: o PCA num parágrafo.
2. **A cesta de frutas**: o PCA contado como uma história com 12 frutas de verdade, passo a passo.
3. **Um exemplo pequeno à mão**: quatro pontos que dá para conferir a lápis.
4. **As palavras**: cada termo com uma comparação do dia a dia (loadings = a receita de uma
   direção).
5. **O que acontece quando você envia uma imagem**: o explorador, do começo ao fim.
6. **Coisas para testar** e **um quiz curto**.

Com um argumento, ele explica só aquilo: uma palavra (`/explain loadings`), um número na
página, uma linha de saída ou um passo. Ele sempre dá o exemplo concreto antes da palavra
técnica e pede para você chutar antes de mostrar um resultado.

### `/build` — escrever o PCA você mesmo

Ele constrói um programa de PCA em Maned **junto com** você, uma etapa de cada vez. Em cada
etapa ele mostra as linhas novas, explica cada palavra, pergunta se você quer digitá-las você
mesmo, roda o arquivo e lê o resultado com você.

| etapa | o que você faz |
|---|---|
| 1 | olha a tabela de frutas (ainda sem código) |
| 2 | lê a tabela e dá uma espiada em como os números chegam |
| 3 | chama o `calc::ml::pca` |
| 4 | pede também a explicação (variância explicada, loadings) |
| 5 | vê o peso ganhar sem merecer e corrige com `standardize`: todas as colunas na mesma régua |
| 6 | grava os resultados e salva o modelo (`.mnm`) |
| 7 | posiciona uma fruta que o modelo nunca viu (o kiwi) |

Tudo vai para `<lab>/work/build`, onde `<lab>` é o seu `~/pca-<nome>` (ou `~/pca-lab`, se você
não tiver um). Para usar outra tabela, passe como argumento: `/build students` ou
`/build caminho/para/seu.csv`.

### "Qual é o meu status?" — o check-up `pca-doctor`

Pergunte "qual é o meu status?", "o que está faltando?", "por que falha?" ou "está rodando?", e
um subagente **somente leitura** confere o seguinte:

- o sistema (Windows nativo, glibc, versão do macOS) e a versão do Maned;
- as pastas `~/pca-*` e se todos os arquivos do projeto estão lá;
- quebras de linha do Windows (CRLF) nos scripts;
- as suas personalizações (`standardize`, imagens de exemplo, tabela própria, até onde o
  `/build` chegou);
- os servidores nas portas 8090 e 8091 (`/health`).

Ele responde com uma tabela (item | estado | evidência) e uma linha como
`Next: step 6 of /setup`. Nunca instala, grava, inicia nem para nada.

## Uma primeira sessão típica

```text
você   > /setup
agente > Um nome para o projeto, seu computador e se você tem 3+ imagens?
você   > Café Aurora, Linux, sem imagens
agente > Sua pasta vai ser ~/pca-cafe-aurora. ...confere o Maned... copia o projeto...
agente > Antes de confiar em qualquer imagem, conferimos a conta. [roda check/check.sh]
         RESULT: all checks passed. Continuar, explicar melhor ou mostrar mais?
você   > continuar
agente > Colocar "Café Aurora" na página? Gerar as 11 imagens de exemplo do tutorial?
...
agente > Abra http://localhost:8090 e clique em "Load Example Images".
```

## Usando o explorador

Abra **http://localhost:8090**. Use exatamente `localhost`, e não `127.0.0.1`: o servidor do PCA
só aceita chamadas desse endereço. A partir da **terceira** imagem, aparecem o gráfico 3D e o
cartão **PCA Components**.

- **PC1, PC2, PC3** são as três direções em que as suas imagens mais diferem. Cada ponto é uma
  imagem posicionada nelas.
- **Explained** é quanto de toda a diferença cada direção guarda, por exemplo `PC1 (92.0%)`. Com
  exatamente 3 imagens, o PC3 marca 0 %, porque três pontos formam só um plano.
- **Largest loadings** dizem o que um componente mede. Nos exemplos do tutorial, o PC1 é o
  brilho geral.
- As imagens e os números ficam **neste navegador** (IndexedDB). Limpar os dados do site apaga
  tudo.

**Parar:** aperte `Ctrl+C` no terminal que roda o `serve.sh`.
**Voltar outro dia:**

```sh
cd ~/pca-<nome> && sh serve.sh
```

Depois abra http://localhost:8090 de novo. Suas imagens continuam no navegador.

## PCA na sua própria tabela

O PCA não serve só para imagens. Ele funciona em qualquer tabela com uma linha por coisa e uma
coluna por medida. O passo 9 do `/setup` roda o PCA com `maned-run`, sem servidores e sem
navegador.

| arquivo (em `own-data/`) | o que é |
|---|---|
| `pca_table.mnd` | PCA de qualquer CSV numérico: explained, loadings, scores e o modelo (`.mnm`) |
| `sample.csv` | uma tabela inventada: 10 estudantes × `study_hours`, `exam_grade`, `phone_hours`, `sleep_hours` |
| `fruits.csv` | 12 frutas × 5 medidas (peso, açúcar, acidez, água, vitamina C), para o `/explain` e o `/build` |
| `kiwi.csv` | uma fruta que o modelo nunca viu, para a última etapa do `/build` |

Regras para o seu CSV:

- só números, uma linha por coisa (uma primeira linha com nomes de coluna é ignorada);
- pelo menos tantas linhas quanto `components`;
- `standardize: true` fica ligado quando as colunas têm unidades diferentes (horas, notas,
  reais).

## Quando algo falha

| você vê | faça |
|---|---|
| `maned-run: command not found` | coloque a pasta de instalação no PATH (`export PATH="$HOME/.local/bin:$PATH"`) e abra um terminal novo |
| uma operação desconhecida (`eigendecomp`, `fft2d`, `calc::ml::pca`) ou opção desconhecida (`--static`, `--cors`) | o Maned é anterior à 0.4.3: rode o instalador de novo ou `brew upgrade maned` |
| o `uname` mostra `MINGW`/`MSYS`/`CYGWIN` | o Claude Code está no Windows nativo: inicie o `claude` dentro do terminal do WSL |
| `Address already in use` na 8090/8091 | um servidor antigo ainda está rodando: pare-o (passo 8), não troque a porta |
| `Could not reach ...` na página | os servidores estão parados, ou a página foi aberta em `127.0.0.1`: rode o passo 6 e abra `http://localhost:8090` |
| `Add at least 3 images` | envie mais imagens |
| sem gráfico e sem estilo na página | sem internet para a CDN: conecte e recarregue |
| `set: Illegal option -` ou `\r` ao rodar um `.sh` | quebras de linha CRLF: o passo 3 converte |
| `FAIL PCA matches numpy` depois de `standardize: true` | isso é esperado (o check compara com o numpy só centralizado) |

Na dúvida, pergunte **"qual é o meu status?"**. A tabela completa de falhas está no fim do
[`setup-pca/SKILL.md`](../../pca-setup-agent/.claude/skills/setup-pca/SKILL.md).

## Dentro da pasta do agente

```
.claude/skills/setup-pca/SKILL.md   o roteiro: 9 passos, quem roda o quê, tabela de falhas
.claude/skills/learn-pca/SKILL.md   o tour: menu, cesta de frutas, exemplo pequeno, palavras, quiz
.claude/skills/build-pca/SKILL.md   a construção guiada: 7 etapas, da tabela de frutas ao modelo salvo
.claude/commands/setup.md           /setup
.claude/commands/explain.md         /explain
.claude/commands/build.md           /build
.claude/agents/pca-doctor.md        o check-up somente leitura
seed/export_examples.mnd            gera as 11 imagens de exemplo do tutorial em PNG
own-data/                           pca_table.mnd e as tabelas de exemplo
```

As skills são escritas em inglês, mas o agente responde em português se você escrever em
português.

Veja também: o [README](../../pca-setup-agent/README.md) do próprio agente, o
[README](../../PCA-tutorial/README.md) do projeto e o
[tutorial do explorador PCA](https://maned-lang.com/tutorial-pca.html).
