# Classificação de vinhos com os built-ins de ML da Maned

*Um tutorial em um único notebook: pegue o clássico dataset UCI Wine, treine quatro
classificadores com os built-ins `calc::ml::` e veja o que a Maned garante no caminho:
aritmética só com inteiros, resultados idênticos bit a bit entre threads e workers, e
recusas com a conta exata antes que qualquer número estoure. Tudo roda localmente, no
Jupyter, dentro de um ambiente virtual Python. Todas as saídas mostradas aqui foram
produzidas rodando o código desta página com a Maned 0.4.3 em Linux x86\_64.*

> Os nomes de arquivos e de variáveis estão em inglês, iguais aos da
> \\\\\\\[versão em inglês](README.md) deste tutorial. Os comentários e os textos impressos
> foram traduzidos. As mensagens que a própria Maned imprime continuam em inglês.

## O que você vai construir

|Parte|O que faz|
|-|-|
|Preparação dos dados (Python)|carrega o UCI Wine do scikit-learn, divide em treino e teste, grava CSVs sem cabeçalho e calcula uma referência em float com o scikit-learn|
|`wine\\\\\\\_classify.mnd`|classificação em 3 classes com `decision\\\\\\\_tree` (sweep de profundidade), `knn` e `naive\\\\\\\_bayes`|
|`wine\\\\\\\_routed.mnd`|"é do cultivar 0?" com `logistic\\\\\\\_regression`, treinada num worker Bark com `@device`, sweep da taxa de aprendizado e `--verify`|
|Gráficos (Python)|leem só o que o `maned-run` imprimiu e mostram os resultados: acurácia, a árvore aprendida, a matriz de confusão, os cortes da árvore e o treino da logística|

Os resultados que você vai obter:

|Modelo|Maned (inteiros)|scikit-learn (float)|
|-|-|-|
|Árvore de decisão, profundidade 4|**98,1 %**|96,3 %|
|kNN, k = 5|94,4 %|94,4 %|
|Naive Bayes|100 %|100 %|
|Regressão logística, cultivar 0 contra o resto|100 %, `verify: PASS`|100 %|

## O dataset

O [UCI Wine](https://archive.ics.uci.edu/dataset/109/wine) vem com o scikit-learn como
`load\\\\\\\_wine()`: 178 vinhos da mesma região da Itália, de **3 cultivares** (variedades de
uva, rotuladas 0, 1 e 2), com **13 medidas químicas** cada: álcool, ácido málico,
cinzas, alcalinidade das cinzas, magnésio, fenóis totais, flavonoides, fenóis não
flavonoides, proantocianinas, intensidade de cor, matiz, OD280/OD315 e prolina. A
tarefa é descobrir o cultivar a partir da química.

## O que você precisa

|Seu sistema|O que fazer|
|-|-|
|**Windows 10 (versão 2004 ou posterior) ou 11**|a Maned só tem versão para macOS e Linux, então tudo roda dentro do **WSL** (passo 1)|
|**Linux** (x86-64 ou ARM64)|vá direto para o passo 2|
|**macOS** (Apple Silicon ou Intel)|vá direto para o passo 2|

Você também precisa do Python 3.10 ou mais recente e de uns 500 MB livres em disco para
os pacotes Python.

\---

## 1\. Só no Windows: configurar o WSL

O WSL (Windows Subsystem for Linux) roda um Linux de verdade dentro do Windows. A Maned
funciona nele exatamente como no Linux.

1. Abra o **PowerShell como Administrador** (clique com o botão direito no menu Iniciar →
*Terminal (Admin)* ou *Windows PowerShell (Admin)*) e rode:

```powershell
   wsl --install
   ```

Isso instala o WSL 2 com o Ubuntu.

2. **Reinicie** o Windows quando for pedido.
3. O Ubuntu abre sozinho depois da reinicialização (se não abrir, procure **Ubuntu** no
menu Iniciar). Escolha um nome de usuário e uma senha para o Linux. Essa é a senha que
o `sudo` vai pedir depois.
4. Atualize a lista de pacotes:

```sh
   sudo apt update \\\\\\\&\\\\\\\& sudo apt upgrade -y
   ```

Daqui em diante, **todos os comandos rodam no terminal do Ubuntu**, não no PowerShell.

> \\\\\\\*\\\\\\\*Trabalhe na sua pasta pessoal do Linux, não no `C:`.\\\\\\\*\\\\\\\* Crie o projeto dentro de `\\\\\\\~`
> (por exemplo, `\\\\\\\~/maned-wine`). Caminhos como `/mnt/c/Users/...` funcionam, mas são bem
> mais lentos. Para ver a pasta do projeto no Explorador de Arquivos do Windows, rode
> `explorer.exe .` de dentro dela.

## 2\. Instalar a Maned

```sh
curl -fsSL https://fabianodicheti.github.io/maned/install.sh | sh
```

O instalador baixa a versão para a sua máquina, confere o SHA-256 e instala o
`maned-run`, o `maned-serve`, o `maned-lint`, o `bark-vm` e o `maned-bark-here`. Ele
nunca usa `sudo` e nunca altera a configuração do seu shell. No macOS, dá para usar o
Homebrew no lugar: `brew install fabianodicheti/maned/maned`.

Confira:

```sh
maned-run --version
```

```
maned-run 0.4.3
build: 734ec0b (x86\\\\\\\_64-unknown-linux-gnu)
```

**Apareceu `maned-run: command not found`?** O instalador usou `\\\\\\\~/.local/bin` porque não
conseguiu gravar em `/usr/local/bin`. Adicione essa pasta ao PATH e abra um terminal
novo:

```sh
echo 'export PATH="$HOME/.local/bin:$PATH"' >> \\\\\\\~/.bashrc    # zsh (padrão do macOS): \\\\\\\~/.zshrc
source \\\\\\\~/.bashrc
```

Este tutorial precisa da **Maned 0.4.3 ou mais recente**.

## 3\. Criar o ambiente Python

A parte em Python prepara os dados e desenha os gráficos. Ela fica num ambiente virtual
(venv) dentro da pasta do projeto, então nada é instalado no sistema todo.

**Ubuntu / Debian / WSL:** instale antes o módulo de venv.

```sh
sudo apt install -y python3-venv python3-pip
```

**macOS:** o `python3` vem com as Command Line Tools do Xcode (`xcode-select --install`)
ou com o Homebrew (`brew install python`).

Depois, em qualquer sistema:

```sh
mkdir -p \\\\\\\~/maned-wine \\\\\\\&\\\\\\\& cd \\\\\\\~/maned-wine
python3 -m venv .venv
source .venv/bin/activate          # o prompt passa a começar com (.venv)
pip install --upgrade pip
pip install jupyterlab numpy scikit-learn matplotlib
```

Abra o Jupyter **neste mesmo terminal**, para o notebook enxergar tanto o venv quanto o
PATH onde a Maned está:

```sh
jupyter lab
```

No **WSL**, o navegador pode não abrir sozinho. Nesse caso, rode
`jupyter lab --no-browser` e cole o endereço `http://localhost:8888/lab?token=...` que
ele imprime num navegador do Windows.

No JupyterLab, crie um notebook (**File → New → Notebook**, kernel *Python 3*) e salve
como `wine.ipynb`. Cada passo abaixo é uma célula: cole e rode com **Shift + Enter**. As
linhas que começam com `!` rodam no shell, e `%%writefile` salva a célula como arquivo.

Confira se o notebook enxerga a Maned:

```python
!maned-run --version
```

Se aparecer *command not found* no notebook enquanto no terminal funciona, veja
[Problemas comuns](#problemas-comuns).

Nas próximas vezes, basta:

```sh
cd \\\\\\\~/maned-wine \\\\\\\&\\\\\\\& source .venv/bin/activate \\\\\\\&\\\\\\\& jupyter lab
```

## 4\. Preparar os dados

O `csv()` da Maned lê CSVs numéricos **sem cabeçalho** e converte cada valor pela
quantização do próprio programa (com `quantres = 3`, `13.75` é lido como `13750`). Esta
célula grava quatro pares de arquivos:

|Arquivos|Conteúdo|Lido por|
|-|-|-|
|`wine\\\\\\\_X\\\\\\\_train.csv`, `wine\\\\\\\_X\\\\\\\_test.csv`|as 13 features cruas|`wine\\\\\\\_classify.mnd`|
|`wine\\\\\\\_y\\\\\\\_train.csv`, `wine\\\\\\\_y\\\\\\\_test.csv`|o cultivar: 0, 1 ou 2|`wine\\\\\\\_classify.mnd`|
|`wine\\\\\\\_Xz\\\\\\\_train.csv`, `wine\\\\\\\_Xz\\\\\\\_test.csv`|features padronizadas (z-score)|`wine\\\\\\\_routed.mnd`|
|`wine\\\\\\\_ybin\\\\\\\_train.csv`, `wine\\\\\\\_ybin\\\\\\\_test.csv`|1 se for o cultivar 0, senão 0|`wine\\\\\\\_routed.mnd`|

Dois detalhes importam:

* A divisão é **estratificada, 70/30** (`random\\\\\\\_state=42`): 124 vinhos para treino e 54
para teste, com a mesma proporção de cada cultivar nos dois lados.
* O z-score usa a média e o desvio-padrão **só do treino**, para nenhuma informação dos
vinhos de teste vazar para a preparação.

A célula também treina os mesmos algoritmos no scikit-learn, em ponto flutuante. Esses
números são a régua de comparação para os resultados da Maned.

```python
import numpy as np
from sklearn.datasets import load\\\\\\\_wine
from sklearn.model\\\\\\\_selection import train\\\\\\\_test\\\\\\\_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive\\\\\\\_bayes import GaussianNB
from sklearn.linear\\\\\\\_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make\\\\\\\_pipeline

X, y = load\\\\\\\_wine(return\\\\\\\_X\\\\\\\_y=True)
Xtr, Xte, ytr, yte = train\\\\\\\_test\\\\\\\_split(X, y, test\\\\\\\_size=0.3, stratify=y, random\\\\\\\_state=42)

def save(name, arr):
    """CSV sem cabeçalho: o csv() da Maned lê só números."""
    arr = np.asarray(arr)
    if arr.ndim == 1:
        arr = arr.reshape(-1, 1)
    np.savetxt(name, arr, delimiter=",", fmt="%.3f")

mu, sd = Xtr.mean(0), Xtr.std(0)            # estatísticas só do TREINO
save("wine\\\\\\\_X\\\\\\\_train.csv", Xtr);              save("wine\\\\\\\_X\\\\\\\_test.csv", Xte)
save("wine\\\\\\\_Xz\\\\\\\_train.csv", (Xtr - mu) / sd); save("wine\\\\\\\_Xz\\\\\\\_test.csv", (Xte - mu) / sd)
save("wine\\\\\\\_y\\\\\\\_train.csv", ytr);              save("wine\\\\\\\_y\\\\\\\_test.csv", yte)
save("wine\\\\\\\_ybin\\\\\\\_train.csv", (ytr == 0).astype(int))
save("wine\\\\\\\_ybin\\\\\\\_test.csv", (yte == 0).astype(int))

print(f"treino {Xtr.shape} | teste {Xte.shape}")
print(f"maior feature crua: {np.abs(X).max():.0f} (prolina) | maior |z|: {np.abs((Xtr - mu) / sd).max():.2f}\\\\\\\\n")

print("Referência scikit-learn (float):")
ref = {
    "decision\\\\\\\_tree (max\\\\\\\_depth=4)": DecisionTreeClassifier(max\\\\\\\_depth=4, random\\\\\\\_state=0),
    "knn (k=5, padronizado)":      make\\\\\\\_pipeline(StandardScaler(), KNeighborsClassifier(5)),
    "naive\\\\\\\_bayes":                 GaussianNB(),
}
for name, m in ref.items():
    m.fit(Xtr, ytr)
    print(f"  {name:30s} {(m.predict(Xte) == yte).mean():.1%}")
lr = make\\\\\\\_pipeline(StandardScaler(), LogisticRegression()).fit(Xtr, ytr == 0)
print(f"  {'logística cultivar 0 vs resto':30s} {(lr.predict(Xte) == (yte == 0)).mean():.1%}")
```

```
treino (124, 13) | teste (54, 13)
maior feature crua: 1680 (prolina) | maior |z|: 4.08

Referência scikit-learn (float):
  decision\\\\\\\_tree (max\\\\\\\_depth=4)    96.3%
  knn (k=5, padronizado)         94.4%
  naive\\\\\\\_bayes                    100.0%
  logística cultivar 0 vs resto  100.0%
```

Guarde os dois números da segunda linha. A prolina chega a 1680, enquanto depois da
padronização nenhum valor passa de 4,08 desvios-padrão. Essa diferença decide o contrato
de quantização do segundo programa (passo 6).

## 5\. Programa 1: classificação em 3 classes

```python
%%writefile wine\\\\\\\_classify.mnd
# ============================================================================
# wine\\\\\\\_classify.mnd - classificação de vinhos em 3 classes com os built-ins calc::ml::
#
# UCI Wine: 178 vinhos de 3 cultivares, 13 medidas químicas cada.
# Divisão estratificada 70/30: 124 vinhos para treino, 54 para teste.
#
# Três built-ins multiclasse, todos Tier B (treinam pelo kernel nativo
# ml\\\\\\\_fit, só no coordenador):
#   - decision\\\\\\\_tree  (com sweep de profundidade)
#   - knn
#   - naive\\\\\\\_bayes
#
# RODAR:  maned-run wine\\\\\\\_classify.mnd
#         maned-run wine\\\\\\\_classify.mnd --threads 1   (tem que imprimir exatamente igual)
# ============================================================================

# --- Contrato de quantização -------------------------------------------------
# quantres=3: todo número é o valor real x 1000, então 13.75 vira 13750.
# quantmax/quantmin são em unidade REAL. A maior feature é a prolina (até
# 1680), então a faixa precisa cobrir pelo menos isso; +-2 000 000 sobra.
# Os rótulos também passam pelo quantizador: classe 0/1/2 vira 0/1000/2000.
# decision\\\\\\\_tree, knn e naive\\\\\\\_bayes devolvem os rótulos exatamente como
# receberam, então comparar as previsões com yt continua na mesma escala.
mnd::quantmax = 2000000;
mnd::quantmin = -2000000;
mnd::quantres = 3;

# --- Dados -------------------------------------------------------------------
in::X  = csv("wine\\\\\\\_X\\\\\\\_train.csv");   # \\\\\\\[124, 13]
in::y  = csv("wine\\\\\\\_y\\\\\\\_train.csv");   # \\\\\\\[124, 1]
in::Xt = csv("wine\\\\\\\_X\\\\\\\_test.csv");    # \\\\\\\[54, 13]
in::yt = csv("wine\\\\\\\_y\\\\\\\_test.csv");    # \\\\\\\[54, 1]

# --- 1) Árvore de decisão (CART) ---------------------------------------------
# Uma lista como hiperparâmetro é um SWEEP: uma árvore por valor, uma definição.
# A árvore compara os valores crus das features, então não precisa padronizar.
calc::ml::decision\\\\\\\_tree fit\\\\\\\_tree(X, y) {
    max\\\\\\\_depth: \\\\\\\[2, 4, 6],
    min\\\\\\\_samples: 2
} return tree2, tree4, tree6;

# --- 2) k vizinhos mais próximos ---------------------------------------------
# No Tier B o padrão é standardize: false. Para distância euclidiana isso é
# ruim aqui: a prolina (centenas) pesaria mais que todas as outras features.
calc::ml::knn fit\\\\\\\_knn(X, y) {
    k: 5,
    standardize: true
} return knn5;

# --- 3) Naive Bayes gaussiano ------------------------------------------------
# Padronizado para as variâncias das features ficarem na mesma ordem de grandeza.
calc::ml::naive\\\\\\\_bayes fit\\\\\\\_nb(X, y) {
    standardize: true
} return nb;

# --- Avaliação no conjunto de teste ------------------------------------------
# pred yt ==            -> 1 onde a previsão acertou, 0 onde errou
# 1000 mul tensor\\\\\\\_mean  -> acurácia em por mil (963 = 96,3 %)
# Estes flows não dependem uns dos outros, então o runtime roda em paralelo.

calc::lambda\\\\\\\_flow score\\\\\\\_tree(tree2, tree4, tree6, Xt, yt) {
    tree2 Xt ml\\\\\\\_predict p2 =
    p2 yt == ok2 =
    ok2 1000 mul tensor\\\\\\\_mean acc\\\\\\\_tree2 =

    tree4 Xt ml\\\\\\\_predict pred\\\\\\\_tree =
    pred\\\\\\\_tree yt == ok4 =
    ok4 1000 mul tensor\\\\\\\_mean acc\\\\\\\_tree4 =

    tree6 Xt ml\\\\\\\_predict p6 =
    p6 yt == ok6 =
    ok6 1000 mul tensor\\\\\\\_mean acc\\\\\\\_tree6 =
} return acc\\\\\\\_tree2, acc\\\\\\\_tree4, acc\\\\\\\_tree6, pred\\\\\\\_tree;

calc::lambda\\\\\\\_flow score\\\\\\\_knn(knn5, Xt, yt) {
    knn5 Xt ml\\\\\\\_predict pred\\\\\\\_knn =
    pred\\\\\\\_knn yt == ok =
    ok 1000 mul tensor\\\\\\\_mean acc\\\\\\\_knn =
} return acc\\\\\\\_knn;

calc::lambda\\\\\\\_flow score\\\\\\\_nb(nb, Xt, yt) {
    nb Xt ml\\\\\\\_predict pred\\\\\\\_nb =
    pred\\\\\\\_nb yt == ok =
    ok 1000 mul tensor\\\\\\\_mean acc\\\\\\\_nb =
} return acc\\\\\\\_nb;

# --- Saídas ------------------------------------------------------------------
out::tree4     = model("wine\\\\\\\_tree.mnm");   # modelo persistido (int64 + checksum)
out::pred\\\\\\\_tree = csv("pred\\\\\\\_tree.csv");     # decodificado de volta: 0.000 / 1.000 / 2.000
```

Como ler:

* **O contrato de quantização** são as três primeiras linhas. A Maned não tem ponto
flutuante: `quantres = 3` guarda três casas decimais, então todo número é o valor real
× 1000. `quantmax` e `quantmin` são a faixa permitida, em **unidade real**. Os rótulos
também são quantizados, e as classes 0/1/2 chegam como 0/1000/2000. Esses três
algoritmos devolvem os rótulos exatamente como receberam, então as previsões se
comparam direto com `yt`.
* **`calc::ml::<algoritmo> nome(X, y) { ... } return ...;`** é um built-in. As chaves
guardam hiperparâmetros, não código: o compilador gera o programa de treino.
* **`max\\\\\\\_depth: \\\\\\\[2, 4, 6]`** é um **sweep**. Uma lista treina um modelo independente
para cada valor, a partir de uma definição só, e devolve um modelo por valor (`tree2`,
`tree4`, `tree6`).
* **`standardize: true`** no kNN e no Naive Bayes. Eles são algoritmos Tier B, cujo
padrão é `false`. Sem padronizar, a prolina (na casa das centenas) dominaria as
distâncias do kNN. A árvore compara valores crus, então não precisa.
* **A decisão** acontece no `calc::lambda\\\\\\\_flow`, com `modelo Xt ml\\\\\\\_predict pred =`. O
resto está em notação polonesa reversa: `pred yt ==` dá 1 onde a previsão acertou e 0
onde errou, e `1000 mul tensor\\\\\\\_mean` transforma isso em acurácia **por mil** (981 =
98,1 %).
* Os três flows `score\\\\\\\_\\\\\\\*` não dependem uns dos outros, então o runtime os executa em
paralelo.

Os três algoritmos são **Tier B**: treinam pelo kernel nativo `ml\\\\\\\_fit`, só no
coordenador. Colocar `@device` neles é recusado. É para isso que existe o segundo
programa.

## 6\. Programa 2: treino roteado, sweep e verificação

O segundo programa faz uma pergunta binária, *"este vinho é do cultivar 0?"*, com
`logistic\\\\\\\_regression`. É um algoritmo **Tier A**: o compilador transforma o treino em
flows comuns (inicialização local → rodadas de gradiente → finalização local), e esses
flows podem ser enviados a um worker Bark com `@device` e provados bit a bit com
`--verify`.

```python
%%writefile wine\\\\\\\_routed.mnd
# ============================================================================
# wine\\\\\\\_routed.mnd - os mesmos dados, vistos pelo lado das otimizações
#
# Pergunta binária: "este vinho é do cultivar 0?" (um contra o resto).
# Usa logistic\\\\\\\_regression, que é Tier A: o compilador transforma o treino
# em flows comuns (init local -> rodadas de gradiente -> finalização local),
# e esses flows podem ser roteados para um worker Bark e provados bit a bit.
#
# RODAR:
#   maned-run wine\\\\\\\_routed.mnd             # treina no worker local (bark-vm)
#   maned-run wine\\\\\\\_routed.mnd --verify    # roda no worker E local, compara exato
#   maned-lint wine\\\\\\\_routed.mnd            # confere antes o orçamento de registradores
# ============================================================================

# O Tier A checa overflow de int32 antes de treinar:
#   (features + intercepto) x limite da feature x (quantmax x 10^q) < int32 max
# quantmax é em unidade REAL. Com as features cruas (prolina até 1680) o
# produto estoura. Por isso as features chegam pré-padronizadas
# (|z| <= 4,1), e um teto de 50 basta: 14 x 1600 x 5000 = 112 milhões,
# bem abaixo de 2 147 483 647.
mnd::quantmax = 50;
mnd::quantmin = -50;
mnd::quantres = 2;

in::X   = csv("wine\\\\\\\_Xz\\\\\\\_train.csv");     # \\\\\\\[124, 13] z-scores
in::yb  = csv("wine\\\\\\\_ybin\\\\\\\_train.csv");   # 0 / 100  (classe 1 = 10^q)
in::Xt  = csv("wine\\\\\\\_Xz\\\\\\\_test.csv");      # \\\\\\\[54, 13] z-scores (média/desvio do treino)
in::ybt = csv("wine\\\\\\\_ybin\\\\\\\_test.csv");    # 0 / 100

# --- Worker ------------------------------------------------------------------
# host = "local" é reservado: sobe o bark-vm, o núcleo real de execução do
# worker compilado para a sua máquina (não é uma simulação).
device::vm { host = "local"; }

# --- Treino roteado + sweep --------------------------------------------------
# lr em lista = 3 configurações independentes (0.01, 0.02, 0.05).
# O lr escala o gradiente SOMADO (não tem 1/n), por isso os valores pequenos.
# O iters é quebrado em flows de rodada que cabem no orçamento de registradores
# (aparecem como fit\\\\\\\_logreg#c0#r0, fit\\\\\\\_logreg#c0#r1, ...).
# budget: 1024 deixa cada rodada menor, para caber na arena de memória do
# bark-vm; o resultado é idêntico bit a bit ao de uma execução sem ele.
# loss\\\\\\\_before mostra se o treino andou: loss == loss\\\\\\\_before quer dizer travado.
calc::ml::logistic\\\\\\\_regression fit\\\\\\\_logreg(X, yb) @device(vm) {
    iters: 300,
    lr: \\\\\\\[1, 2, 5],
    features: 13,
    budget: 1024,
    standardize: false     # os CSVs wine\\\\\\\_Xz\\\\\\\_\\\\\\\* já vêm padronizados
} return m0, l0, s0, b0, m1, l1, s1, b1, m2, l2, s2, b2;

# --- Avaliação (local: o ml\\\\\\\_predict não cruza o fio, por projeto) ------------
calc::lambda\\\\\\\_flow score\\\\\\\_logreg(m0, m1, m2, Xt, ybt) {
    ybt 50 > truth =                   # rótulo verdadeiro como 0/1

    m0 Xt ml\\\\\\\_predict prob0 =           # probabilidade na escala q (100 = 100 %)
    prob0 50 > cls0 =                  # o mesmo literal 50: o otimizador guarda UM valor
    cls0 truth == ok0 =
    ok0 1000 mul tensor\\\\\\\_mean acc\\\\\\\_lr1 =

    m1 Xt ml\\\\\\\_predict prob1 =
    prob1 50 > cls1 =
    cls1 truth == ok1 =
    ok1 1000 mul tensor\\\\\\\_mean acc\\\\\\\_lr2 =

    m2 Xt ml\\\\\\\_predict prob2 =
    prob2 50 > cls2 =
    cls2 truth == ok2 =
    ok2 1000 mul tensor\\\\\\\_mean acc\\\\\\\_lr5 =

    prob1 tensor\\\\\\\_max debug\\\\\\\_pmax =      # ninguém lê, ninguém retorna: é removido
} return acc\\\\\\\_lr1, acc\\\\\\\_lr2, acc\\\\\\\_lr5;
```

Para que serve cada escolha:

|Linha|Por quê|
|-|-|
|`quantmax = 50`, `quantres = 2`, entradas padronizadas|o Tier A confere, antes de treinar, que nenhuma conta intermediária passa do int32: `(features + intercepto) × limite da feature × (quantmax × 10^q)`. Com a prolina crua, o produto estoura (o passo 11 mostra a recusa). Com z-scores, 50 sobra: `14 × 1600 × 5000 ≈ 112 milhões`|
|`standardize: false`|as entradas já vêm padronizadas, e `standardize: true` acrescentaria uma checagem própria sobre as entradas ao quadrado|
|`device::vm { host = "local"; }` + `@device(vm)`|`local` é um host reservado: ele sobe o `bark-vm`, o núcleo real do worker compilado para a sua máquina, sem precisar de uma segunda máquina|
|`lr: \\\\\\\[1, 2, 5]`|um sweep: 0,01, 0,02 e 0,05 (com `quantres = 2`), três treinos independentes. O `lr` escala o gradiente **somado**, por isso os valores são pequenos|
|`budget: 1024`|as `iters: 300` são divididas em flows de rodada que cabem num orçamento de registradores. Com o orçamento padrão, uma rodada precisava de \~18,7 MB contra a arena de \~8,5 MB do bark-vm e era recusada. Rodadas menores cabem, e o resultado é idêntico bit a bit|
|`return m0, l0, s0, b0, ...`|para cada configuração: o modelo, a loss final, a escala decimal da loss e a loss antes do treino|
|`ybt 50 > truth =`|os rótulos chegam como 0/100, então `> 50` os transforma em 0/1. O mesmo teste transforma cada probabilidade prevista numa classe|
|`debug\\\\\\\_pmax`|morto de propósito: nada lê esse valor, então o otimizador o remove e o lint avisa (passo 7)|

A avaliação roda localmente: o `ml\\\\\\\_predict` não cruza o fio, por projeto.

## 7\. Checar os dois programas sem executar

O `maned-lint` confere a sintaxe, o orçamento de registradores do worker (256 ou 4096
valores) e as operações que não podem rodar, sem executar nada.

```python
!maned-lint wine\\\\\\\_classify.mnd
!maned-lint wine\\\\\\\_routed.mnd
```

```
wine\\\\\\\_routed.mnd:70:5: warning\\\\\\\[W004]: unused variable 'debug\\\\\\\_pmax'
```

O `wine\\\\\\\_classify.mnd` passa limpo. O único aviso é o binding morto deixado de propósito:
o otimizador remove bindings que nada lê, e o lint os aponta. Os parâmetros nunca são
removidos, para a numeração dos slots do worker nunca mudar.

## 8\. Rodar o programa 1 e provar o determinismo

Rode duas vezes, uma com as threads padrão e outra com uma thread só, e compare:

```python
!maned-run wine\\\\\\\_classify.mnd > out\\\\\\\_classify.txt
!maned-run wine\\\\\\\_classify.mnd --threads 1 > out\\\\\\\_1thread.txt
!diff -q out\\\\\\\_classify.txt out\\\\\\\_1thread.txt \\\\\\\&\\\\\\\& echo "Saídas IDÊNTICAS com threads padrão e com --threads 1"
!grep -E "acc\\\\\\\_" out\\\\\\\_classify.txt
```

```
Saídas IDÊNTICAS com threads padrão e com --threads 1
acc\\\\\\\_tree2 : \\\\\\\[1] = \\\\\\\[888]
acc\\\\\\\_tree4 : \\\\\\\[1] = \\\\\\\[981]
acc\\\\\\\_tree6 : \\\\\\\[1] = \\\\\\\[981]
acc\\\\\\\_knn : \\\\\\\[1] = \\\\\\\[944]
acc\\\\\\\_nb : \\\\\\\[1] = \\\\\\\[1000]
```

A Maned divide o trabalho em faixas fixas de linhas e nunca divide um acumulador, então
o número de threads muda o tempo, nunca o resultado. Em ponto flutuante, somar em outra
ordem pode mudar os últimos bits.

|Modelo|Maned|scikit-learn|
|-|-|-|
|Árvore, profundidade 2|88,8 %|não calculado|
|Árvore, profundidade 4|**98,1 %** (53 de 54)|96,3 %|
|Árvore, profundidade 6|98,1 %|não calculado|
|kNN, k = 5|94,4 %|94,4 %|
|Naive Bayes|**100 %**|100 %|

A profundidade 2 é rasa demais. A profundidade 4 já acerta 53 dos 54 vinhos, e a 6 não
muda nada. A diferença em relação ao scikit-learn vem dos **desempates fixos**: a Maned
escolhe o menor índice de feature e de threshold, sem aleatoriedade.

A execução também gravou dois arquivos: `wine\\\\\\\_tree.mnm`, o modelo de profundidade 4
(valores int64 com checksum), e `pred\\\\\\\_tree.csv`, as 54 previsões dele decodificadas de
volta para 0.000 / 1.000 / 2.000.

Todo modelo treinado aparece como um vetor de inteiros. O primeiro valor, `1296974925`, é
o número mágico `MNDM` do formato de modelo, seguido da versão, do id do algoritmo, da
`quantres` e do formato dos dados.

## 9\. Rodar o programa 2 com verificação

Com `--verify`, o treino roteado roda no worker **e** no interpretador local, e as
saídas são comparadas bit a bit:

```python
!maned-run wine\\\\\\\_routed.mnd --verify | tee out\\\\\\\_routed.txt
```

```
flow 'fit\\\\\\\_logreg' outputs:
m0 : \\\\\\\[22] = \\\\\\\[1296974925, 1, 2, 2, 13, 1, 1, 14, 133, 24, 79, -145, 15, 35, 108, -14, -25, 20, 13, 58, 177, -145]
l0 : \\\\\\\[1] = \\\\\\\[47]
s0 : \\\\\\\[1] = \\\\\\\[4]
b0 : \\\\\\\[1] = \\\\\\\[2500]
m1 : \\\\\\\[22] = \\\\\\\[1296974925, 1, 2, 2, 13, 1, 1, 14, 155, 47, 110, -188, 14, 49, 136, -1, -40, 27, 10, 84, 219, -173]
l1 : \\\\\\\[1] = \\\\\\\[18]
s1 : \\\\\\\[1] = \\\\\\\[4]
b1 : \\\\\\\[1] = \\\\\\\[2500]
m2 : \\\\\\\[22] = \\\\\\\[1296974925, 1, 2, 2, 13, 1, 1, 14, 231, 75, 154, -265, 18, 89, 186, 17, -64, 43, 9, 129, 279, -231]
l2 : \\\\\\\[1] = \\\\\\\[3]
s2 : \\\\\\\[1] = \\\\\\\[4]
b2 : \\\\\\\[1] = \\\\\\\[2500]
flow 'score\\\\\\\_logreg' outputs:
acc\\\\\\\_lr1 : \\\\\\\[1] = \\\\\\\[1000]
acc\\\\\\\_lr2 : \\\\\\\[1] = \\\\\\\[1000]
acc\\\\\\\_lr5 : \\\\\\\[1] = \\\\\\\[1000]
verify: PASS (compared local interpreter vs routed targets)
```

|lr|Loss antes|Loss depois|Acurácia no teste|
|-|-|-|-|
|0,01|2500 (0,25)|47 (0,0047)|1000 (100 %)|
|0,02|2500 (0,25)|18 (0,0018)|1000 (100 %)|
|0,05|2500 (0,25)|3 (0,0003)|1000 (100 %)|

* As losses saem na escala 10⁴ (`s0 = 4`). A loss inicial de 0,25 é o erro quadrático de
chutar 50 % para todos os vinhos. As três configurações convergiram, e a taxa maior
chegou mais baixo.
* **`verify: PASS`**: o treino roteado ao worker deu exatamente os mesmos bits que o
treino local.
* O modelo se lê direto: `m2` é `MNDM`, versão 1, algoritmo 2 (logística), quantres 2,
13 features, 1 saída, flag 1 (com intercepto), 14 valores; depois vêm os 13 pesos e o
intercepto.

## 10\. Ver o treino e as decisões

Todo modelo passou por duas fases:

|Fase|No código|O que acontece|
|-|-|-|
|**Treino**|`calc::ml::<algoritmo> { ... }`|a árvore escolhe os cortes pela pureza de Gini, o kNN guarda os vinhos padronizados, o Naive Bayes calcula médias e variâncias por classe, a regressão logística roda o gradiente descendente. O resultado é um **modelo**: um vetor de inteiros|
|**Decisão**|`modelo Xt ml\\\\\\\_predict pred =`|a árvore percorre os nós até uma folha, o kNN faz uma votação entre os 5 vinhos mais próximos, o Naive Bayes escolhe a classe de maior score, a regressão logística dá uma probabilidade que o `> 50` transforma em classe|

Os gráficos abaixo leem **só o que a Maned imprimiu** (`out\\\\\\\_classify.txt`,
`out\\\\\\\_routed.txt`, `pred\\\\\\\_tree.csv`). Nenhum modelo é treinado de novo em Python.

Leia as saídas:

```python
import re
import numpy as np
import matplotlib.pyplot as plt

FEATURES = \\\\\\\["álcool", "ácido málico", "cinzas", "alcalinidade", "magnésio", "fenóis totais",
            "flavonoides", "fenóis não flav.", "proantocianinas", "intensidade de cor",
            "matiz", "OD280/OD315", "prolina"]
CORES = \\\\\\\["#3b6fb6", "#e08a2e", "#4a9d5b"]          # cultivar 0, 1, 2

def read\\\\\\\_output(path):
    """Lê as linhas 'nome : \\\\\\\[shape] = \\\\\\\[v1, v2, ...]' que o maned-run imprime."""
    vals = {}
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\\\\\\\\s\\\\\\\*(\\\\\\\\w+)\\\\\\\\s\\\\\\\*:\\\\\\\\s\\\\\\\*\\\\\\\\\\\\\\\[\\\\\\\[^\\\\\\\\]]\\\\\\\*\\\\\\\\]\\\\\\\\s\\\\\\\*=\\\\\\\\s\\\\\\\*\\\\\\\\\\\\\\\[(.\\\\\\\*)\\\\\\\\]\\\\\\\\s\\\\\\\*$", line)
        if m:
            vals\\\\\\\[m.group(1)] = \\\\\\\[int(v) for v in m.group(2).split(",")]
    return vals

s1 = read\\\\\\\_output("out\\\\\\\_classify.txt")     # programa 1
s2 = read\\\\\\\_output("out\\\\\\\_routed.txt")       # programa 2
y\\\\\\\_test = np.loadtxt("wine\\\\\\\_y\\\\\\\_test.csv", delimiter=",").astype(int)
X\\\\\\\_test = np.loadtxt("wine\\\\\\\_X\\\\\\\_test.csv", delimiter=",")
print("valores lidos:", sorted(s1), sorted(s2))
```

**Acurácia.** Cada modelo da Maned ao lado da régua do scikit-learn:

```python
# --- Gráfico 1: acurácia de cada modelo, Maned x scikit-learn --------------
models = \\\\\\\["Árvore d=2", "Árvore d=4", "Árvore d=6", "kNN k=5", "Naive Bayes", "Logística\\\\\\\\n(cult. 0 vs resto)"]
maned = \\\\\\\[s1\\\\\\\["acc\\\\\\\_tree2"]\\\\\\\[0], s1\\\\\\\["acc\\\\\\\_tree4"]\\\\\\\[0], s1\\\\\\\["acc\\\\\\\_tree6"]\\\\\\\[0],
         s1\\\\\\\["acc\\\\\\\_knn"]\\\\\\\[0], s1\\\\\\\["acc\\\\\\\_nb"]\\\\\\\[0], s2\\\\\\\["acc\\\\\\\_lr5"]\\\\\\\[0]]
maned = \\\\\\\[v / 10 for v in maned]                       # por mil -> %
sk = \\\\\\\[np.nan, 96.3, np.nan, 94.4, 100.0, 100.0]       # referência float do passo 4

x = np.arange(len(models))
fig, ax = plt.subplots(figsize=(10, 4.5))
b1 = ax.bar(x - 0.2, maned, 0.4, label="Maned (inteiros)", color="#3b6fb6")
ax.bar(x + 0.2, sk, 0.4, label="scikit-learn (float)", color="#b9c4d4")
ax.bar\\\\\\\_label(b1, fmt="%.1f%%", padding=2, fontsize=9)
ax.set\\\\\\\_xticks(x, models)
ax.set\\\\\\\_ylim(80, 103)
ax.set\\\\\\\_ylabel("acurácia no teste (%)")
ax.set\\\\\\\_title("Acurácia no conjunto de teste (54 vinhos)")
ax.legend(loc="lower right")
ax.spines\\\\\\\[\\\\\\\["top", "right"]].set\\\\\\\_visible(False)
plt.tight\\\\\\\_layout(); plt.show()
```

**A árvore aprendida.** Desenhada a partir do modelo `tree4` que a Maned devolveu. Para
`decision\\\\\\\_tree`, o modelo é uma tabela de nós `(feature, threshold, esquerda, direita, rótulo)`, e decidir é só seguir `x\\\\\\\[feature] <= threshold` até uma folha. A célula refaz
esse caminho em Python e confere que ele reproduz exatamente as 54 previsões da Maned:

```python
# --- Gráfico 2: a árvore que a Maned aprendeu, lida do próprio modelo -------
# Descritor: 8 slots de cabeçalho, depois o payload. Para decision\\\\\\\_tree o
# payload é \\\\\\\[n\\\\\\\_nodes, (feature, threshold, left, right, label) x n\\\\\\\_nodes].
# Folha = feature -1. Regra de decisão: x\\\\\\\[feature] <= threshold -> esquerda.
m = s1\\\\\\\["tree4"]
assert m\\\\\\\[0] == 1296974925 and m\\\\\\\[2] == 7, "não é um modelo decision\\\\\\\_tree"
q = 10 \\\\\\\*\\\\\\\* m\\\\\\\[3]                                     # a quantres do modelo
pl = m\\\\\\\[8:]
nodes = \\\\\\\[pl\\\\\\\[1 + 5 \\\\\\\* i: 6 + 5 \\\\\\\* i] for i in range(pl\\\\\\\[0])]

def decide(x\\\\\\\_int):
    i = 0
    while nodes\\\\\\\[i]\\\\\\\[0] != -1:
        f, t, left, right, \\\\\\\_ = nodes\\\\\\\[i]
        i = left if x\\\\\\\_int\\\\\\\[f] <= t else right
    return nodes\\\\\\\[i]\\\\\\\[4]

# prova: refazer o caminho em Python dá exatamente as previsões da Maned
pred\\\\\\\_maned = np.round(np.loadtxt("pred\\\\\\\_tree.csv") \\\\\\\* q).astype(int)
pred\\\\\\\_py = np.array(\\\\\\\[decide(xi) for xi in np.round(X\\\\\\\_test \\\\\\\* q).astype(int)])
print("caminho em Python == previsões da Maned:", np.array\\\\\\\_equal(pred\\\\\\\_py, pred\\\\\\\_maned))

pos = {}
def layout(i, depth, x0, x1):
    pos\\\\\\\[i] = ((x0 + x1) / 2, -depth)
    f, t, left, right, \\\\\\\_ = nodes\\\\\\\[i]
    if f != -1:
        layout(left, depth + 1, x0, (x0 + x1) / 2)
        layout(right, depth + 1, (x0 + x1) / 2, x1)
layout(0, 0, 0, 1)

fig, ax = plt.subplots(figsize=(12, 5.5))
for i, (f, t, left, right, label) in enumerate(nodes):
    xi, yi = pos\\\\\\\[i]
    if f != -1:
        for child, txt in ((left, "sim"), (right, "não")):
            xf, yf = pos\\\\\\\[child]
            ax.plot(\\\\\\\[xi, xf], \\\\\\\[yi, yf], color="#999", lw=1, zorder=1)
            ax.text((xi + xf) / 2, (yi + yf) / 2, txt, fontsize=8, color="#666",
                    ha="center", backgroundcolor="white")
        ax.text(xi, yi, f"{FEATURES\\\\\\\[f]}\\\\\\\\n≤ {t / q:g} ?", ha="center", va="center", fontsize=9,
                bbox=dict(boxstyle="round", fc="#f2f2f2", ec="#888"), zorder=2)
    else:
        c = label // q
        ax.text(xi, yi, f"cultivar {c}", ha="center", va="center", fontsize=9, color="white",
                bbox=dict(boxstyle="round", fc=CORES\\\\\\\[c], ec="none"), zorder=2)
ax.set\\\\\\\_axis\\\\\\\_off()
ax.set\\\\\\\_title(f"Árvore de decisão (max\\\\\\\_depth=4) aprendida pela Maned: {sum(n\\\\\\\[0] != -1 for n in nodes)} perguntas, "
             f"{sum(n\\\\\\\[0] == -1 for n in nodes)} folhas")
plt.tight\\\\\\\_layout(); plt.show()
```

```
caminho em Python == previsões da Maned: True
```

A primeira pergunta é *intensidade de cor ≤ 3,82?*, seguida de flavonoides, prolina e
outras: 7 perguntas e 8 folhas.

**Matriz de confusão.** A diagonal são as previsões corretas:

```python
# --- Gráfico 3: matriz de confusão da árvore --------------------------------
pred = pred\\\\\\\_maned // q
cm = np.zeros((3, 3), int)
for true, p in zip(y\\\\\\\_test, pred):
    cm\\\\\\\[true, p] += 1

fig, ax = plt.subplots(figsize=(4.8, 4.2))
ax.imshow(cm, cmap="Blues")
for i in range(3):
    for j in range(3):
        ax.text(j, i, cm\\\\\\\[i, j], ha="center", va="center", fontsize=14,
                color="white" if cm\\\\\\\[i, j] > cm.max() / 2 else "black")
ax.set\\\\\\\_xticks(range(3), \\\\\\\[f"cult. {k}" for k in range(3)])
ax.set\\\\\\\_yticks(range(3), \\\\\\\[f"cult. {k}" for k in range(3)])
ax.set\\\\\\\_xlabel("previsto pela Maned"); ax.set\\\\\\\_ylabel("real")
ax.set\\\\\\\_title(f"Árvore d=4: {np.trace(cm)}/{cm.sum()} acertos")
plt.tight\\\\\\\_layout(); plt.show()
```

**Os cortes da árvore no plano.** Os vinhos de teste nas duas features das primeiras
perguntas da árvore, com os thresholds aprendidos como linhas e o único erro circulado.
Só esses dois cortes já separam quase tudo:

```python
# --- Gráfico 4: as duas primeiras perguntas da árvore no plano --------------
# Eixos = as features usadas na raiz e no seu filho direito.
f\\\\\\\_root, t\\\\\\\_root = nodes\\\\\\\[0]\\\\\\\[0], nodes\\\\\\\[0]\\\\\\\[1] / q
f\\\\\\\_right, t\\\\\\\_right = nodes\\\\\\\[nodes\\\\\\\[0]\\\\\\\[3]]\\\\\\\[0], nodes\\\\\\\[nodes\\\\\\\[0]\\\\\\\[3]]\\\\\\\[1] / q

fig, ax = plt.subplots(figsize=(7, 5))
for c in range(3):
    sel = y\\\\\\\_test == c
    ax.scatter(X\\\\\\\_test\\\\\\\[sel, f\\\\\\\_root], X\\\\\\\_test\\\\\\\[sel, f\\\\\\\_right], s=45, color=CORES\\\\\\\[c],
               label=f"cultivar {c}", edgecolor="white", lw=0.5)
wrong = pred != y\\\\\\\_test
ax.scatter(X\\\\\\\_test\\\\\\\[wrong, f\\\\\\\_root], X\\\\\\\_test\\\\\\\[wrong, f\\\\\\\_right], s=160, facecolor="none",
           edgecolor="red", lw=1.8, label="erro da árvore")
ax.axvline(t\\\\\\\_root, color="#555", ls="--", lw=1)
ax.axhline(t\\\\\\\_right, xmin=(t\\\\\\\_root - ax.get\\\\\\\_xlim()\\\\\\\[0]) / np.ptp(ax.get\\\\\\\_xlim()), color="#555", ls=":", lw=1)
ax.set\\\\\\\_xlabel(f"{FEATURES\\\\\\\[f\\\\\\\_root]}  (1ª pergunta: ≤ {t\\\\\\\_root:g})")
ax.set\\\\\\\_ylabel(f"{FEATURES\\\\\\\[f\\\\\\\_right]}  (2ª pergunta: ≤ {t\\\\\\\_right:g})")
ax.set\\\\\\\_title("Vinhos de teste e os cortes da árvore")
ax.legend(fontsize=8)
ax.spines\\\\\\\[\\\\\\\["top", "right"]].set\\\\\\\_visible(False)
plt.tight\\\\\\\_layout(); plt.show()
```

**O treino da logística.** À esquerda, a loss antes e depois do treino em cada
configuração do sweep (escala log). À direita, os pesos do melhor modelo. Prolina,
álcool e flavonoides altos empurram para o cultivar 0; alcalinidade das cinzas alta
empurra contra.

```python
# --- Gráfico 5: o treino da logística (sweep de lr) -------------------------
lrs = \\\\\\\["0,01", "0,02", "0,05"]
scale = 10 \\\\\\\*\\\\\\\* s2\\\\\\\["s0"]\\\\\\\[0]
before = \\\\\\\[s2\\\\\\\[f"b{i}"]\\\\\\\[0] / scale for i in range(3)]
after = \\\\\\\[s2\\\\\\\[f"l{i}"]\\\\\\\[0] / scale for i in range(3)]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.2), gridspec\\\\\\\_kw={"width\\\\\\\_ratios": \\\\\\\[1, 1.6]})
xx = np.arange(3)
a1.bar(xx - 0.2, before, 0.4, label="antes do treino", color="#b9c4d4")
bb = a1.bar(xx + 0.2, after, 0.4, label="depois (300 iterações)", color="#3b6fb6")
a1.bar\\\\\\\_label(bb, fmt="%.4f", fontsize=8, padding=2)
a1.set\\\\\\\_yscale("log"); a1.set\\\\\\\_ylim(1e-4, 3); a1.set\\\\\\\_xticks(xx, \\\\\\\[f"lr {v}" for v in lrs])
a1.set\\\\\\\_ylabel("erro quadrático médio (escala log)")
a1.set\\\\\\\_title("Loss antes x depois, por configuração do sweep")
a1.legend(fontsize=8); a1.spines\\\\\\\[\\\\\\\["top", "right"]].set\\\\\\\_visible(False)

# --- e o que o melhor modelo aprendeu: pesos sobre as features padronizadas --
m2 = s2\\\\\\\["m2"]
qq = 10 \\\\\\\*\\\\\\\* m2\\\\\\\[3]
weights = np.array(m2\\\\\\\[8:8 + 13]) / qq        # 13 pesos, depois o intercepto
order = np.argsort(weights)
a2.barh(\\\\\\\[FEATURES\\\\\\\[i] for i in order], weights\\\\\\\[order],
        color=\\\\\\\["#c0504d" if w < 0 else "#3b6fb6" for w in weights\\\\\\\[order]])
a2.axvline(0, color="#555", lw=0.8)
a2.set\\\\\\\_xlabel("peso (positivo empurra para 'cultivar 0')")
a2.set\\\\\\\_title(f"Pesos da logística, lr 0,05 (intercepto {m2\\\\\\\[8 + 13] / qq:+.2f})")
a2.spines\\\\\\\[\\\\\\\["top", "right"]].set\\\\\\\_visible(False)
plt.tight\\\\\\\_layout(); plt.show()
```

## 11\. Recusas antes de executar

A Maned recusa, com a conta exata, em vez de deixar um número dar a volta em silêncio.
Rode uma cópia do programa 2 com a faixa que a prolina crua exigiria:

```python
!sed 's/quantmax = 50;/quantmax = 2000000;/; s/quantmin = -50;/quantmin = -2000000;/' wine\\\\\\\_routed.mnd > overflow\\\\\\\_demo.mnd
!maned-run overflow\\\\\\\_demo.mnd
```

```
ml error \\\\\\\[43:1] ml definition 'fit\\\\\\\_logreg' (logistic\\\\\\\_regression): a scale-2q intermediate can reach 14 (features+intercept) \\\\\\\* 200000000 (feature bound) \\\\\\\* 200000000 (coefficient bound, the declared quant cap) > int32 max 2147483647 - on a worker this wraps mod 2^32 silently and the model is garbage; tighten mnd::quantmax/quantmin, lower quantres, or reduce features (standardize: true also shrinks the feature bound)
```

Nada foi treinado. Com `standardize: false`, o limite da feature é o próprio teto
declarado (2 000 000 × 10² = 200 000 000), e o limite do coeficiente também. A mensagem
termina com as correções possíveis.

Construir o programa 2 esbarrou em três recusas, todas antes da execução:

|Recusa|Causa|Correção no `wine\\\\\\\_routed.mnd`|
|-|-|-|
|Overflow dos coeficientes|`features × limite da feature × quantmax·10^q` passava do int32|entradas padronizadas e `quantmax = 50`|
|Overflow da variância|`standardize: true` eleva ao quadrado as entradas centradas|`standardize: false`, já que as entradas chegam padronizadas|
|`ARENA` (memória do worker)|uma rodada de treino estimada em 18,7 MB contra os \~8,5 MB do bark-vm|`budget: 1024`: rodadas menores, mesmo resultado|

Em ponto flutuante, as duas primeiras teriam passado sem aviso e gerado um modelo
corrompido.

## 12\. As otimizações, neste tutorial

|Otimização|Onde você viu|
|-|-|
|**Literais repetidos colapsam**|`50` e `1000` no `score\\\\\\\_logreg` ocupam um registrador cada|
|**Bindings mortos são removidos**|`debug\\\\\\\_pmax`, apontado pelo lint (W004) e retirado do grafo. Os parâmetros nunca são removidos|
|**Orçamento de registradores checado antes de enviar**|`maned-lint` e `maned-run` recusam com o número medido em vez de truncar|
|**Treino em rodadas**|`iters: 300` vira flows de rodada (`fit\\\\\\\_logreg#c0#r0`, `#r1`, ...) que cabem no orçamento; o `budget:` define o tamanho deles|
|**Sweeps**|`max\\\\\\\_depth: \\\\\\\[2, 4, 6]` e `lr: \\\\\\\[1, 2, 5]`: N configurações a partir de uma definição|
|**Flows independentes em paralelo**|`score\\\\\\\_tree`, `score\\\\\\\_knn` e `score\\\\\\\_nb`|
|**Threads nunca mudam o resultado**|`diff` idêntico entre as threads padrão e `--threads 1`|
|**Roteamento por flow (`@device`)**|o treino da logística roda no `bark-vm`; num algoritmo Tier B, o `@device` é recusado|
|**Determinismo verificável**|`verify: PASS`|
|**Checagens de capacidade antes de executar**|as recusas de overflow e de `ARENA` do passo 11|

**Sobre velocidade:** rotear uma cadeia de treino para um worker costuma deixar tudo
**mais lento**, não mais rápido. As rodadas de gradiente são barreiras sequenciais, e o
worker faz menos trabalho por unidade de tempo. Aqui, o `@device` prova que o treino
transformado é válido no fio e libera o coordenador. O ganho real de velocidade vem de
**distribuir as configurações de um sweep entre vários workers**, já que elas não têm
barreiras entre si.

## Problemas comuns

|Sintoma|Solução|
|-|-|
|`maned-run: command not found` no terminal|adicione `\\\\\\\~/.local/bin` ao PATH (passo 2) e abra um terminal novo|
|Funciona no terminal, mas dá `command not found` no notebook|o Jupyter foi aberto num shell sem esse PATH. Feche e abra o `jupyter lab` de novo num terminal onde `maned-run --version` funciona, ou use `!\\\\\\\~/.local/bin/maned-run`|
|`No module named sklearn` (ou numpy, matplotlib)|o notebook não está usando o venv: abra o Jupyter depois de `source .venv/bin/activate`|
|`ensurepip is not available` ao criar o venv|`sudo apt install -y python3-venv`|
|WSL: o navegador não abre|`jupyter lab --no-browser` e cole a URL `localhost` impressa num navegador do Windows|
|`pre-flight failed (ARENA)` no `wine\\\\\\\_routed.mnd`|baixe o `budget:` para `512`|
|`ml error ... > int32 max`|confira se o `wine\\\\\\\_routed.mnd` lê os arquivos `wine\\\\\\\_Xz\\\\\\\_\\\\\\\*` e tem `quantmax = 50`|
|Acurácias diferentes das desta página|a divisão mudou: mantenha `random\\\\\\\_state=42` e `stratify=y` no passo 4|

## Próximos passos

* [Machine learning](https://maned-lang.com/machine-learning.html): os 11 built-ins, os
hiperparâmetros e os formatos de modelo.
* [ML em paralelo](https://maned-lang.com/ml-parallel.html): sweeps em vários workers e
quando o roteamento compensa.
* [Bark machines](https://maned-lang.com/bark-machines.html): transformar uma máquina
x86-64 real num worker, em vez de `host = "local"`.
* Teste outro built-in com os mesmos CSVs: `svm` (binário, rótulos `-100`/`+100` com
`quantres = 2`) ou `xgboost` (binário, Tier A, pode ser roteado como a regressão
logística).


