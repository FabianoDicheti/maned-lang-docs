# Como imitar um mockingbird usando Maned

*Um tutorial de uma ideia só, contado em oito programas pequenos: os pássaros
combinadores do livro* To Mock a Mockingbird*, de Raymond Smullyan, escritos em
Maned, da primeira linha que você lê até o único pássaro que a linguagem não
deixa escrever, e o que ela oferece no lugar. Todo programa desta página é
completo, e toda saída foi produzida rodando o programa.*

> **Está tudo nesta página.** Cada programa aparece inteiro, com o nome de
> arquivo que ele tem nesta pasta, então dá para ler o tutorial todo sem abrir
> mais nada. Para rodar um deles, salve com esse nome e chame o `maned-run`, ou
> clone o repositório e deixe o `sh check.sh` rodar todos contra as saídas
> gravadas. Ele precisa do Maned 0.4.3 ou mais novo e de mais nada.

## A floresta

No livro de Smullyan, uma floresta está cheia de pássaros. Você diz o nome de
um pássaro `x` para um pássaro `A`, e `A` responde com o nome de algum pássaro,
escrito `A x`. Cada espécie responde por uma regra própria:

- o **kestrel** `K`, ouvindo `x` e depois `y`, sempre responde `x`;
- o pássaro **identidade** `I` responde o nome que você disse;
- o **mockingbird** `M`, ouvindo `x`, responde o que `x` responderia se você
  dissesse `x` para o próprio `x`: `M x = x x`.

Os pássaros são **combinadores**: funções cujos únicos ingredientes são os
próprios argumentos. No cálculo λ, `K = λx.λy. x` e `M = λx. x x`. Um punhado
deles basta para expressar qualquer computação, e o mockingbird é a chave do
mais famoso: o sage bird `Y`, que dá a recursão.

Então o título é uma pergunta de verdade. A
[página de cálculo lambda](https://maned-lang.com/guides/lambda-calculus.html) do Maned faz uma
afirmação forte: *numa linguagem postfix, as operações de pilha são os
combinadores*. Se for verdade, a floresta inteira pode ser escrita em Maned.
Este tutorial escreve, pássaro por pássaro, até chegar no mockingbird, e o
mockingbird é onde a linguagem diz não. O motivo desse não é a coisa mais
interessante da página.

## O que você constrói

| Arquivo | Parte | O que mostra |
|---|---|---|
| `01_leitura.mnd` | [Ler uma linha](#como-ler-uma-linha-de-maned) | como uma linha de Maned é lida: valores, depois a operação, depois o nome novo |
| `02_pilha.mnd` | [A pilha](#a-pilha-e-as-seis-palavras-que-a-reorganizam) | as seis palavras de pilha, passo a passo |
| `03_passaros.mnd` | [Os pássaros](#os-pássaros-que-você-escreve-em-vez-de-chamar) | `I K KI W C B T` como o formato de uma expressão |
| `04_starling.mnd` | [O starling](#o-starling-derivado) | o `S`, que a documentação não escreve, derivado e conferido |
| `05_booleanos.mnd` | [Booleanos](#booleanos-que-escolhem) | booleanos de Church como máscaras 0/1; `NOT AND OR` como termos λ |
| `06_numerais.mnd` | [Numerais](#números-que-repetem) | numerais de Church como `repeat(n)` |
| `07_mockingbird.py` | [O mockingbird](#o-mockingbird) | o pássaro que o Maned recusa, em Python, e quanto ele custa lá |
| `08_combustivel.mnd` | [Recursão com combustível](#recursão-com-combustível) | `@unroll(n)`: o que o Maned oferece no lugar do `Y` |
| `recusados/` | [O que é recusado](#tudo-o-que-o-maned-recusa-e-por-quê) | sete programas que têm que ser recusados |
| `check.sh` | | roda tudo e compara com `esperado/` |

## Como rodar

Você precisa do Maned 0.4.3 ou mais novo ([guia de instalação](https://maned-lang.com/install.html)):
`maned-run --version` tem que dizer isso. O Maned roda em Linux e macOS; no
Windows, use o WSL. A partir de um clone novo:

```sh
git clone https://github.com/FabianoDicheti/maned-lang-docs.git
cd maned-lang-docs/tutorials/community/logica-do-calculo-lambda-combinadores/pt-br
sh check.sh                          # todos os programas, contra esperado/
```

Saída esperada:

```text
programas
  ok    01_leitura
  ok    02_pilha
  ok    03_passaros
  ok    04_starling
  ok    05_booleanos
  ok    06_numerais
  ok    08_combustivel
  ok    06_numerais.x10
  ok    08_combustivel.fatorial_7
  ok    08_combustivel.fatorial_13
  ok    08_combustivel.fatorial_13_trap
  ok    08_combustivel.direto_12
  ok    08_combustivel.fibonacci_31
  ok    07_mockingbird
recusados (cada um TEM que ser recusado, com a mensagem da primeira linha)
  ok    recusados/01_kestrel_pelo_nome.mnd
  ok    recusados/02_ycombinator.mnd
  ok    recusados/03_lambda_anonima.mnd
  ok    recusados/04_recursao_mutua.mnd
  ok    recusados/05_auto_chamada_sem_unroll.mnd
  ok    recusados/06_repeat_zero.mnd
  ok    recusados/07_mockingbird.mnd
21 ok, 0 falha(s)
```

Qualquer programa também roda sozinho:

```sh
maned-run 03_passaros.mnd
maned-run 08_combustivel.mnd --flow fatorial --in n=7
```

A parte em Python do `check.sh` só roda onde houver `python3`; sem ele, aquela
linha diz `pulou` e a contagem fica em 20.

## Como ler uma linha de Maned

Antes de qualquer pássaro, um hábito tem que virar automático, porque toda
linha deste tutorial tem o mesmo formato:

```text
<valores e operações, em postfix>   <nome novo>   =
```

Primeiro os operandos, depois a operação, e o **nome no fim é onde o resultado
fica guardado**. Uma palavra sozinha é um valor: um parâmetro ou um resultado
anterior. Uma palavra seguida de `=` é um nome *novo*. Não existe "palavra
solta": `x mesmo =` não chama uma função chamada `mesmo`, ela diz "pegue o `x`
e chame de `mesmo`".

`01_leitura.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;

in::x = [[10,20],[30,40]];
in::y = [[99, 1],[ 7,77]];

calc::lambda_flow leitura(x, y) {
    x mesmo =                         # um valor, nenhuma operacao: so um nome novo
    x y elemwise_add total =          # dois valores, a operacao, o nome
    total 2 mul dobro =               # um resultado e um valor como outro qualquer
    x y elemwise_add 2 mul numa_linha =   # o mesmo, sem dar nome ao meio
} return mesmo, total, dobro, numa_linha;
```

```text
flow 'leitura' outputs:
mesmo : [2x2] = [10, 20, 30, 40]
total : [2x2] = [109, 21, 37, 117]
dobro : [2x2] = [218, 42, 74, 234]
numa_linha : [2x2] = [218, 42, 74, 234]
```

As três linhas `mnd::` são o preâmbulo de quantização que todo programa tem: a
faixa que as entradas podem ter e o número de casas decimais (zero: são
inteiros comuns). As linhas `in::` dão as entradas. `calc::lambda_flow` é uma
função com nome, o *flow*, e o `return` lista as saídas.

A última linha é a que merece atenção. `dobro` e `numa_linha` são o mesmo
número, porque o postfix não precisa de parênteses nem de nomes no meio do
caminho: a ordem em que você escreve as palavras *é* a ordem em que as coisas
acontecem. Guarde isso; daqui a pouco vira o bluebird.

## A pilha, e as seis palavras que a reorganizam

Lendo da esquerda para a direita, cada valor é **empilhado**, e cada operação
**desempilha** o que precisa e empilha o resultado. Uma operação binária usa o
penúltimo da pilha como operando da esquerda e o topo como o da direita, então
`a b elemwise_sub` é `a − b`.

Seis palavras reorganizam a pilha sem calcular nada:

| Palavra | Antes → depois |
|---|---|
| `dup` | `a` → `a a` |
| `drop` | `a b` → `a` |
| `swap` | `a b` → `b a` |
| `over` | `a b` → `a b a` |
| `rot` | `a b c` → `b c a` (o terceiro vem para o topo) |
| `-rot` | `a b c` → `c a b` (o do topo vai para a terceira posição) |

O exemplo da documentação usa `a = 100`, `b = 20`, `c = 3`. Cada linha abaixo é
independente e começa com a pilha vazia. **As três primeiras linhas empilham só
`a` e `b`; as duas últimas empilham `a`, `b` e `c`.** Esse detalhe passa
despercebido fácil, e sem ele a tabela parece inconsistente.

`02_pilha.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;

in::a = 100;
in::b = 20;
in::c = 3;

calc::lambda_flow pilha(a, b, c) {
    a b elemwise_sub sem_op =                           #  a b       -> a - b
    a b swap elemwise_sub com_swap =                    #  b a       -> b - a
    a b over elemwise_sub swap drop com_over =          #  a b a     -> a (b - a) -> b - a
    a b c rot elemwise_sub swap drop com_rot =          #  b c a     -> b (c - a) -> c - a
    a b c -rot elemwise_sub swap drop com_menos_rot =   #  c a b     -> c (a - b) -> a - b
} return sem_op, com_swap, com_over, com_rot, com_menos_rot;
```

```text
flow 'pilha' outputs:
sem_op : scalar = 80
com_swap : scalar = -80
com_over : scalar = -80
com_rot : scalar = -97
com_menos_rot : scalar = 80
```

Acompanhe a linha do `rot`, uma palavra por vez:

| Palavra | Pilha depois dela |
|---|---|
| `a` | `100` |
| `b` | `100 20` |
| `c` | `100 20 3` |
| `rot` | `20 3 100` |
| `elemwise_sub` | `20 -97` (ou seja, `3 − 100`) |
| `swap` | `-97 20` |
| `drop` | `-97` |

O `swap drop` do fim joga fora o valor que sobrou embaixo, para restar
exatamente um valor para o nome. Repare nesse par, *troca e depois descarta*,
porque ele é o kite da próxima parte.

## Os pássaros que você escreve em vez de chamar

Aqui a afirmação vira concreta. Cada pássaro abaixo não é uma função que você
chama, e sim um **formato** que você escreve:

| Pássaro | Termo λ | Maned postfix | Em palavras |
|---|---|---|---|
| identity `I` | `λx. x` | `x` | o próprio valor |
| kestrel `K` | `λx.λy. x` | `x y drop` | fica com o primeiro |
| kite `KI` | `λx.λy. y` | `x y swap drop` | fica com o segundo |
| warbler `W` | `λf.λx. f x x` | `x dup f` | entrega `x` duas vezes para `f` |
| cardinal `C` | `λf.λx.λy. f y x` | `x y swap f` | troca os argumentos |
| bluebird `B` | `λf.λg.λx. f (g x)` | `x g f` | composição |
| thrush `T` | `λx.λf. f x` | `x f` | o próprio postfix |

`03_passaros.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;

in::x = [[10,20],[30,40]];
in::y = [[99, 1],[ 7,77]];

calc::lambda_flow passaros(x, y) {
    x mesmo =                                   # I  : o proprio valor
    x y drop kestrel_fica_x =                   # K  : empilha os dois, descarta o 2o
    x y swap drop kite_fica_y =                 # KI : troca antes, depois descarta

    x dup elemwise_add warbler_dobra =          # W  : f = soma,   x + x
    x dup matmul warbler_quadrado =             # W  : f = matmul, x . x

    x y elemwise_sub cardinal_antes =           # f x y = x - y
    x y swap elemwise_sub cardinal_depois =     # C  : f y x = y - x

    x transpose relu bluebird_compoe =          # B  : g = transpose, depois f = relu
    x transpose thrush_aplica =                 # T  : x f - o proprio postfix
} return mesmo, kestrel_fica_x, kite_fica_y, warbler_dobra,
         warbler_quadrado, cardinal_antes, cardinal_depois, bluebird_compoe,
         thrush_aplica;
```

```text
flow 'passaros' outputs:
mesmo : [2x2] = [10, 20, 30, 40]
kestrel_fica_x : [2x2] = [10, 20, 30, 40]
kite_fica_y : [2x2] = [99, 1, 7, 77]
warbler_dobra : [2x2] = [20, 40, 60, 80]
warbler_quadrado : [2x2] = [700, 1000, 1500, 2200]
cardinal_antes : [2x2] = [-89, 19, 23, -37]
cardinal_depois : [2x2] = [89, -19, -23, 37]
bluebird_compoe : [2x2] = [10, 30, 20, 40]
thrush_aplica : [2x2] = [10, 30, 20, 40]
```

Três coisas para reparar:

- **O bluebird não custa nada.** `x transpose relu` *é* `relu(transpose(x))`:
  escrever `g` e depois `f` é compor. `B`, `T` e `I` não são funções que você
  aplica; eles são a própria notação.
- **O `f` de `W`, `C` e `B` é uma operação escrita no código**, não um valor
  recebido. O Maned é de primeira ordem: um valor é um tensor de inteiros, nunca
  uma função. O combinador vira o formato da expressão. Guarde esta frase; ela
  é todo o motivo de o mockingbird não funcionar.
- **Não dá para chamar um pássaro pelo nome.** Os nomes são reservados, então
  até `kestrel =` como nome de saída é erro de redefinição, e chamar um é
  recusado:

```text
parse error [9:9] combinator 'kestrel' in a flow body is not executable yet
(lambda expressions are not accepted inside a flow body). Use the postfix
stack-op spelling instead.
```

A última frase está exatamente certa: `x y drop` *é* o kestrel. Não falta nada
no seu programa.

## O starling, derivado

O starling `S = λf.λg.λx. f x (g x)` é a outra metade do par famoso: só `S` e
`K` bastam para construir todos os outros pássaros. A documentação não traz
grafia postfix para ele, então aqui está uma, derivada do que o `S` faz: **um
valor, usado duas vezes, uma do jeito que está e outra transformada por `g`, e
as duas juntadas por `f`**.

```text
x dup g f
```

O `dup` entrega `x` duas vezes, `g` consome a cópia de cima, e `f` recebe `x` e
`g x`. Por exemplo, com `f = soma` e `g = relu`, `z dup relu elemwise_add` é
`z + relu(z)`. E com `f = drop`, que é o kestrel, `g` é calculado e jogado fora:
`S K g = I`, a identidade, construída a partir dos outros dois.

Como conferir uma lei sobre funções sem poder comparar funções? **Computando.**
`==` devolve uma máscara 0/1, então uma saída feita só de 1s diz que a lei valeu
para aquela entrada. É uma verificação, não uma prova.

`04_starling.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;

in::x = [[10,20],[30,40]];
in::y = [[99, 1],[ 7,77]];

calc::lambda_flow starling_em_acao(x, y) {
    x y elemwise_sub z =                        # alguns negativos, para o relu agir
    z dup relu elemwise_add starling_z =        # S : f = soma, g = relu -> z + relu(z)
    z dup relu drop skk_e_identidade =          # S K g = I : relu(z) e calculado e descartado
} return z, starling_z, skk_e_identidade;

calc::lambda_flow leis(x, y) {
    x y drop x == lei_k =                                     # K x y = x
    x y swap drop y == lei_ki =                               # KI x y = y
    x dup elemwise_add x 2 mul == lei_w =                     # W (+) x = x + x
    x y swap elemwise_sub y x elemwise_sub == lei_c =         # C f x y = f y x
    x dup relu elemwise_add x x relu elemwise_add == lei_s =  # S f g x = f x (g x)
    x dup relu drop x == lei_skk =                            # S K K = I
} return lei_k, lei_ki, lei_w, lei_c, lei_s, lei_skk;
```

```text
flow 'starling_em_acao' outputs:
z : [2x2] = [-89, 19, 23, -37]
starling_z : [2x2] = [-89, 38, 46, -37]
skk_e_identidade : [2x2] = [-89, 19, 23, -37]
flow 'leis' outputs:
lei_k : [2x2] = [1, 1, 1, 1]
lei_ki : [2x2] = [1, 1, 1, 1]
lei_w : [2x2] = [1, 1, 1, 1]
lei_c : [2x2] = [1, 1, 1, 1]
lei_s : [2x2] = [1, 1, 1, 1]
lei_skk : [2x2] = [1, 1, 1, 1]
```

O `relu` deixa os positivos como estão e transforma negativos em 0, então
`starling_z` dobra as entradas positivas e mantém as negativas. O flow se chama
`starling_em_acao` e não `starling` pelo motivo acima: o nome do pássaro é
reservado.

## Booleanos que escolhem

No cálculo λ, **true é o kestrel e false é o kite**. `if c then a else b` é só
`c a b`: o booleano escolhe *sendo* uma função que devolve um dos seus dois
argumentos.

Um valor em Maned não pode ser uma função, então um predicado devolve uma
**máscara 0/1**, e a escolha vira aritmética sem desvio:

```text
escolhe(c, a, b)  =  c*a + (1-c)*b      c = 1 se comporta como K, c = 0 como KI
```

Com `escolhe` no papel de IF, os operadores lógicos são *literalmente* os
termos λ clássicos, escritos em postfix:

| Operador | Termo λ | Postfix |
|---|---|---|
| `NOT p` | `p FALSE TRUE` | `p 0 1 escolhe` |
| `AND p q` | `p q p` | `p q p escolhe` |
| `OR p q` | `p p q` | `p dup q escolhe` |

O `p p` do `OR` é o `dup` do warbler: o termo λ usa mesmo o `p` duas vezes. E
como as entradas são vetores, as quatro linhas de uma tabela-verdade rodam de
uma vez.

`05_booleanos.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;

in::p = [1, 1, 0, 0];          # todas as combinacoes de p e q de uma vez:
in::q = [1, 0, 1, 0];          # a tabela-verdade e um vetor
in::x = [[10,20],[30,40]];
in::y = [[99, 1],[ 7,77]];

# IF = λc.λa.λb. c a b
calc::lambda_flow escolhe(c, a, b) {
    c a elemwise_mul ramo_k =                 # o ramo do TRUE, ligado por c
    1 c sub b elemwise_mul ramo_ki =          # o ramo do FALSE, ligado por 1-c
    ramo_k ramo_ki elemwise_add r =
} return r;

calc::lambda_flow tabela_verdade(p, q) {
    p 0 1 escolhe nao_p =                     # NOT p   = p FALSE TRUE
    p q p escolhe p_e_q =                     # AND p q = p q p
    p dup q escolhe p_ou_q =                  # OR  p q = p p q
} return p, q, nao_p, p_e_q, p_ou_q;

calc::lambda_flow if_de_church(x, y) {
    1 x y escolhe um_escolhe_x =              # K x y  = x
    0 x y escolhe zero_escolhe_y =            # KI x y = y

    x y > c =                                 # um predicado: 1 onde x > y
    c x y escolhe maior =                     # IF (x>y) x y = maximo elemento a elemento
    c x y swap escolhe menor =                # C troca os ramos: minimo
} return um_escolhe_x, zero_escolhe_y, c, maior, menor;

# As versoes de Church batem com os operadores nativos do Maned.
calc::lambda_flow leis(p, q, x, y) {
    p 0 1 escolhe p not == lei_not =
    p q p escolhe p q and == lei_and =
    p dup q escolhe p q or == lei_or =
    1 x y escolhe x == lei_true_e_k =
    0 x y escolhe y == lei_false_e_ki =
    x y > x y swap escolhe  x y > not x y escolhe == lei_cardinal_e_not =
} return lei_not, lei_and, lei_or, lei_true_e_k, lei_false_e_ki,
         lei_cardinal_e_not;
```

```text
flow 'tabela_verdade' outputs:
p : [4] = [1, 1, 0, 0]
q : [4] = [1, 0, 1, 0]
nao_p : [4] = [0, 0, 1, 1]
p_e_q : [4] = [1, 0, 0, 0]
p_ou_q : [4] = [1, 1, 1, 0]
flow 'if_de_church' outputs:
um_escolhe_x : [2x2] = [10, 20, 30, 40]
zero_escolhe_y : [2x2] = [99, 1, 7, 77]
c : [2x2] = [0, 1, 1, 0]
maior : [2x2] = [99, 20, 30, 77]
menor : [2x2] = [10, 1, 7, 40]
flow 'leis' outputs:
lei_not : [4] = [1, 1, 1, 1]
lei_and : [4] = [1, 1, 1, 1]
lei_or : [4] = [1, 1, 1, 1]
lei_true_e_k : [2x2] = [1, 1, 1, 1]
lei_false_e_ki : [2x2] = [1, 1, 1, 1]
lei_cardinal_e_not : [2x2] = [1, 1, 1, 1]
```

O `escolhe` é chamado como qualquer operação: primeiro os operandos, depois o
nome. O `swap` da última linha de `if_de_church` é o cardinal: ele troca os
dois ramos, e o máximo vira mínimo sem mexer no predicado. O flow `leis` confere, por
computação, que cada operador de Church daqui bate com o `not`, o `and` e o `or`
nativos do Maned.

**Guarde um fato para depois.** O `escolhe` calcula `c*a` *e* `(1-c)*b`, sempre.
Os dois ramos são avaliados, seja qual for o escolhido. Na maioria dos programas
isso não faz diferença. Na história do mockingbird, decide tudo.

## Números que repetem

Um numeral de Church é "fazer `f`, *n* vezes": `3 = λf.λx. f (f (f x))`. O Maned
tem exatamente essa construção, o `repeat(n)`, então a ponte é direta:

| Church | Maned |
|---|---|
| `ZERO = λf.λx. x` | só `x` (`repeat(0)` é recusado: o limite é 1..256) |
| `TRES f x = f (f (f x))` | `repeat(3): x f x = end` |
| `SUCC n = λf.λx. f (n f x)` | `x tres mais_um` (o bluebird de novo: um depois do outro) |
| `ADD m n = λf.λx. m f (n f x)` | `x tres dois` |
| `MUL m n = λf. m (n f)` | `repeat(2): x tres x = end` (repetir um bloco) |
| `POW m n = n m` | `repeat(3): u dobra u = end`, com `dobra = x dup add` (o warbler) |

`06_numerais.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;

in::x = 0;
in::u = 1;

# O f das contagens: "mais um". Fazer n vezes a partir de 0 da o inteiro n.
calc::lambda_flow mais_um(x) {
    x 1 add y =
} return y;

# O f das potencias: o warbler aplicado a soma (x + x).
calc::lambda_flow dobra(x) {
    x dup add y =
} return y;

calc::lambda_flow um(x) {
    repeat(1):
      x mais_um x =
    end
} return x;

calc::lambda_flow dois(x) {
    repeat(2):
      x mais_um x =
    end
} return x;

calc::lambda_flow tres(x) {
    repeat(3):
      x mais_um x =
    end
} return x;

# MUL DOIS TRES = DOIS (TRES f): repetir duas vezes o bloco "f, tres vezes"
calc::lambda_flow dois_vezes_tres(x) {
    repeat(2):
      x tres x =
    end
} return x;

# POW DOIS TRES = TRES DOIS: dobrar, tres vezes -> 2^3
calc::lambda_flow dois_elevado_a_tres(u) {
    repeat(3):
      u dobra u =
    end
} return u;

# O mesmo TRES escrito como recursao limitada: @unroll(3) e o numeral 3.
@unroll(3)
calc::lambda_flow conta(x) {
    x mais_um y =
    y conta saida =
} return saida;

calc::lambda_flow numerais(x, u) {
    x zero =                                  # ZERO f x = x
    x um n1 =
    x dois n2 =
    x tres n3 =
    x tres mais_um succ_tres =                # SUCC 3 = 4
    x tres dois tres_mais_dois =              # ADD 3 2 = 5
    x dois_vezes_tres dois_x_tres =           # MUL 2 3 = 6
    u dois_elevado_a_tres potencia =          # POW 2 3 = 8
    x conta unroll_3 =                        # @unroll(3) = 3
} return zero, n1, n2, n3, succ_tres, tres_mais_dois, dois_x_tres,
         potencia, unroll_3;

# Leis que valem para QUALQUER x (rode com --in x=10 para ver).
calc::lambda_flow leis(x, u) {
    x tres mais_um x 4 add == lei_succ =
    x tres dois x dois tres == lei_add_comuta =
    x dois_vezes_tres x tres tres == lei_mul_e_composicao =
    x conta x tres == lei_unroll_e_numeral =
    u dois_elevado_a_tres u 8 mul == lei_pow =
} return lei_succ, lei_add_comuta, lei_mul_e_composicao,
         lei_unroll_e_numeral, lei_pow;
```

O flow `numerais` aplica cada numeral ao `x`, e `leis` confere algumas
identidades entre eles:

```text
flow 'numerais' outputs:
zero : scalar = 0
n1 : scalar = 1
n2 : scalar = 2
n3 : scalar = 3
succ_tres : scalar = 4
tres_mais_dois : scalar = 5
dois_x_tres : scalar = 6
potencia : scalar = 8
unroll_3 : scalar = 3
flow 'leis' outputs:
lei_succ : scalar = 1
lei_add_comuta : scalar = 1
lei_mul_e_composicao : scalar = 1
lei_unroll_e_numeral : scalar = 1
lei_pow : scalar = 1
```

Dentro do `repeat`, `x f x =` diz "aplique `f` ao `x` e chame o resultado de `x`
de novo": todo nome que o corpo de um `repeat` atribui passa para a rodada
seguinte. Rode com `--in x=10` e todas as contagens andam 10, porque um numeral
é o *número de vezes*, não o ponto de partida.

E aqui está o limite honesto, a primeira pista do mockingbird. Um numeral de
Church de verdade **recebe `f` como argumento**. Em Maned o `f` é fixo no código
e o `n` tem que ser um literal conhecido quando o programa compila, então cada
numeral é um flow próprio: uma macro, não um valor. Não existe `PRED`, nem
numeral calculado enquanto o programa roda. Em troca, tudo sempre termina.

## O mockingbird

Agora o título. O mockingbird é `M = λx. x x`: pegar um pássaro e chamá-lo com
ele mesmo. Em Maned, é um nome reservado, e é recusado:

```text
parse error [10:7] combinator 'mockingbird' in a flow body is not executable yet
(lambda expressions are not accepted inside a flow body). Use the postfix
stack-op spelling instead.
```

E desta vez não existe grafia postfix para usar no lugar. Todo pássaro até
aqui era um formato em volta de operações fixas no código. `x x` precisa que `x`
seja uma *função* que você possa entregar a ela mesma, e um valor em Maned é
sempre um tensor de inteiros. **Não há o que aplicar.**

Para ver do que a linguagem está protegendo você, vá para uma linguagem onde o
mockingbird pode ser escrito. `07_mockingbird.py` é Python puro, só
biblioteca padrão, e ele é inteiro assim:

```python
"""07_mockingbird.py - O mockingbird, onde ele PODE ser escrito.

O Maned recusa o mockingbird (ver recusados/07_mockingbird.mnd): os valores
dele sao tensores de inteiros, nunca funcoes, entao nada pode ser aplicado a
si mesmo. Em Python funcoes sao valores, entao aqui o M pode ser escrito - e
este arquivo mostra quanto isso custa. So biblioteca padrao:

    python3 07_mockingbird.py
"""

# --- O mockingbird: M x = x x ----------------------------------------------------
I = lambda x: x                        # identidade
M = lambda x: x(x)                     # mockingbird: responde o que x responderia a x


# --- O sage bird, montado com o truque do mockingbird ------------------------
# Y f = (λx. f (x x)) (λx. f (x x))  - cada x x e um M disfarcado.
Y = lambda f: (lambda x: f(x(x)))(lambda x: f(x(x)))

# Z: o mesmo, com x x embrulhado numa promessa (λv. x x v).
Z = lambda f: (lambda x: f(lambda v: x(x)(v)))(lambda x: f(lambda v: x(x)(v)))


# Uma receita com um buraco: "fatorial, se alguem me entregar o fatorial".
def fat_passo(rec):
    return lambda n: 1 if n == 0 else n * rec(n - 1)


# --- Numerais e booleanos de Church, para o IF tambem ser uma funcao ------------
TRUE = lambda a: lambda b: a           # kestrel
FALSE = lambda a: lambda b: b          # kite
IF = lambda c: lambda a: lambda b: c(a)(b)                    # estrito: a e b calculados antes
LAZY_IF = lambda c: lambda a: lambda b: c(a)(b)()             # a e b sao "thunks"
ZERO = lambda f: lambda x: x
SUCC = lambda n: lambda f: lambda x: f(n(f)(x))
MUL = lambda m: lambda n: lambda f: m(n(f))
IS_ZERO = lambda n: n(lambda _: FALSE)(TRUE)
PRED = lambda n: lambda f: lambda x: n(lambda g: lambda h: h(g(f)))(lambda _: x)(lambda u: u)
para_int = lambda n: n(lambda k: k + 1)(0)
UM = SUCC(ZERO)


def church(k):
    n = ZERO
    for _ in range(k):
        n = SUCC(n)
    return n


# Fatorial com numerais de Church, com o IF como funcao comum...
fat_passo_estrito = lambda rec: lambda n: IF(IS_ZERO(n))(UM)(MUL(n)(rec(PRED(n))))
# ...e com os dois ramos embrulhados em thunks.
fat_passo_preguicoso = lambda rec: lambda n: LAZY_IF(IS_ZERO(n))(lambda: UM)(lambda: MUL(n)(rec(PRED(n))))


def mostra(codigo):
    try:
        resultado = repr(eval(codigo))
    except RecursionError:
        resultado = "RecursionError (nunca termina)"
    print(f"{codigo:<44} -> {resultado}")


if __name__ == "__main__":
    print("# 1. o mockingbird")
    mostra("M(I) is I")
    mostra("M(M)")
    print("# 2. o sage bird, com a avaliacao estrita do Python")
    mostra("Y(fat_passo)(5)")
    mostra("Z(fat_passo)(5)")
    mostra("[Z(fat_passo)(n) for n in range(7)]")
    print("# 3. o Z de novo, mas o IF tambem e uma funcao")
    mostra("para_int(Z(fat_passo_estrito)(church(5)))")
    mostra("para_int(Z(fat_passo_preguicoso)(church(5)))")
```

```text
# 1. o mockingbird
M(I) is I                                    -> True
M(M)                                         -> RecursionError (nunca termina)
# 2. o sage bird, com a avaliacao estrita do Python
Y(fat_passo)(5)                              -> RecursionError (nunca termina)
Z(fat_passo)(5)                              -> 120
[Z(fat_passo)(n) for n in range(7)]          -> [1, 1, 2, 6, 24, 120, 720]
# 3. o Z de novo, mas o IF tambem e uma funcao
para_int(Z(fat_passo_estrito)(church(5)))    -> RecursionError (nunca termina)
para_int(Z(fat_passo_preguicoso)(church(5))) -> 120
```

Leia os três grupos em ordem.

**1. O mockingbird imitando a si mesmo nunca para.** `M M = M M = M M = …`: o
pássaro diz o próprio nome para sempre.

**2. Esse laço é exatamente a matéria-prima da recursão, e precisa ser
preguiçoso.** Uma função recursiva chama a si mesma pelo nome. O cálculo λ não
tem nomes, então o `fat_passo` é escrito com um buraco, `rec`, onde deveria
estar "eu mesma". O sage bird `Y` preenche o buraco: `Y f = f (Y f)`, um
estoque de cópias da receita, cada uma guardando a próxima. Cada `x x` dentro
do `Y` é um mockingbird. Mas o Python, como o Maned, calcula os argumentos
**antes** de chamar: para chamar `f(x(x))` ele precisa calcular `x(x)` primeiro,
que é `f(x(x))` de novo, e nunca chega a olhar o `n`. O `Z` é o mesmo pássaro
com uma mudança: onde o `Y` passa `x(x)`, o `Z` passa `lambda v: x(x)(v)`, uma
**promessa** de fazer a próxima cópia *quando for chamada*. Criar uma `lambda`
não calcula nada, então as cópias só são feitas enquanto `n > 0`, e em
`n == 0` ninguém chama a promessa. Esse truque se chama η-expansão (eta).

**3. Até o `Z` morre se o IF for estrito.** No `fat_passo`, o
`1 if n == 0 else …` do próprio Python calcula só o lado escolhido. Faça o IF
virar uma função comum, `IF(c)(a)(b)`, e o Python calcula **os dois**
argumentos antes, então até no zero ele calcula `n * rec(n - 1)`, chama a
promessa, e as cópias nunca param. A cura, `LAZY_IF`, embrulha os dois ramos em
`lambda: …` e chama só o escolhido: o mesmo truque da promessa, de novo.

Agora ponha o Maned ao lado desse terceiro grupo. O IF dele, o `escolhe`,
calcula os dois ramos, sempre: ele *é* um IF estrito. E o Maned não tem
promessas, porque uma promessa é um valor-função, e os valores do Maned são
tensores de inteiros. Então, em Maned, uma recursão **nunca conseguiria parar
sozinha**. É por isso que `mockingbird` é reservado e `ycombinator` é recusado,
e por isso as notas da linguagem dizem com todas as letras que o `Y` não pode
simplesmente ser implementado com um avaliador estrito.

## Recursão com combustível

Então você não consegue imitar um mockingbird em Maned. O que a linguagem dá no
lugar é o **`@unroll(n)`**: um flow só pode chamar a si mesmo com um limite
declarado. Na compilação, o corpo é expandido em exatamente `n` cópias, e a
auto-chamada mais interna, que não tem mais cópia para chamar, devolve os
próprios argumentos (`returns[i] = args[i]`).

Não há desvio durante a execução, então o caso base tem que ser aritmético: é a
máscara de Church da parte dos booleanos. **`@unroll(n)` mais uma máscara é um
ponto fixo com combustível**: a recursão roda no máximo `n` passos, e a máscara
faz os passos extras não mudarem nada.

Esta parte monta um programa só, o `08_combustivel.mnd`, um pedaço de cada vez:
os blocos de código dela, juntos e na ordem, são o arquivo inteiro. Ele começa
com o preâmbulo, as entradas que os flows abaixo usam e a sua própria cópia do
`escolhe`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;

in::W = [[1,1],[0,1]];
in::h = [[0],[1]];
in::n = 6;
in::k = 20;

# O IF de 05_booleanos.mnd (cada arquivo e independente)
calc::lambda_flow escolhe(c, a, b) {
    c a elemwise_mul ramo_k =
    1 c sub b elemwise_mul ramo_ki =
    ramo_k ramo_ki elemwise_add r =
} return r;
```

### O exemplo da documentação

```mnd
# --- 1. O exemplo da documentacao: o n do unroll aparece na resposta -------
@unroll(5)
calc::lambda_flow potencia(h, W) {
    W h matmul h2 =
    h2 W potencia saida =
} return saida;

calc::lambda_flow guia(h, W) {
    h W potencia p =                     # W^5 . h = [5, 1]
} return p;
```

```text
flow 'guia' outputs:
p : [2x1] = [5, 1]
```

O combustível aparece na resposta: cinco cópias, um 5 no canto.

### Fatorial, com testemunha

O estado da recursão vai nas posições devolvidas: `(n, acc)`. Cada passo
multiplica `acc` por `n` e diminui `n` *enquanto* `n > 0`; quando `n` chega em 0,
a máscara congela os dois:

```mnd
# --- 2. Fatorial com acumulador: o estado e (n, acc) ------------------------
# passo: se n > 0 entao (n-1, acc*n) senao (n, acc)    <- caso base por mascara
@unroll(12)
calc::lambda_flow fat_passo(n, acc) {
    n 0 > c =
    c n 1 escolhe fator =                # fator = n se c, senao 1 (acc congela)
    acc fator mul acc2 =
    n c sub n2 =                         # n so desce enquanto c = 1
    n2 acc2 fat_passo n3, acc3 =
} return n3, acc3;

# Combustivel 12: exato para n <= 12. `resto` e o n que nao foi consumido: se
# for > 0, o combustivel acabou e `fat` esta errado. O acumulador deixa o erro
# DETECTAVEL; o estilo direto, abaixo, nao.
calc::lambda_flow fatorial(n) {
    n 1 fat_passo resto, fat =
} return fat, resto;
```

`n2 acc2 fat_passo n3, acc3 =` mostra como se chama um flow com duas saídas: os
nomes novos são separados por vírgula. Com `n = 6`:

```text
flow 'fatorial' outputs:
fat : scalar = 720
resto : scalar = 0
```

O `resto` é a parte do `n` que o combustível não alcançou. Se não for 0, o
combustível acabou e o `fat` está errado, e o programa **sabe disso**. Esse é o
preço do `@unroll` dito com honestidade: se você escolhe um limite pequeno
demais, a resposta sai errada *em silêncio*, a não ser que o programa carregue
uma testemunha como o `resto`.

### Fatorial do jeito dos livros

O estilo que a maioria dos livros usa é direto, `n * fat(n − 1)`, sem
acumulador:

```mnd
# --- 3. Fatorial "direto", n * fat(n-1), o estilo dos livros ---------------
# Precisa de n+1 copias, nao n: o caso base (n = 0 -> 1) ocupa uma copia. Com
# n = 12 e @unroll(12) a copia mais interna devolve o argumento 0 no lugar de
# 0! = 1, e o produto inteiro vira 0. Exato para n <= 11.
@unroll(12)
calc::lambda_flow fat_direto_passo(n) {
    n 0 > c =
    n c sub fat_direto_passo r0 =
    c n r0 mul 1 escolhe r =             # IF (n>0) (n * fat(n-1)) 1
} return r;

calc::lambda_flow fatorial_direto(n) {
    n fat_direto_passo fat =
} return fat;
```

Com `n = 6` ele também dá 720. Mas o caso base dele ocupa uma cópia própria,
então ele precisa de **n + 1** cópias. Com `@unroll(12)` e `n = 12`
(`--flow fatorial_direto --in n=12`), a cópia mais interna devolve o argumento 0
no lugar de `0! = 1`, e o produto inteiro desaba, sem testemunha nenhuma para
avisar:

```text
flow 'fatorial_direto' outputs:
fat : scalar = 0
```

### Fibonacci

O estado é `(a, b, k)`, e cada passo leva ele para `(b, a+b, k-1)` enquanto
`k > 0`:

```mnd
# --- 4. Fibonacci: estado (a, b, k) -> (b, a+b, k-1) enquanto k > 0 --------
@unroll(30)
calc::lambda_flow fib_passo(a, b, k) {
    k 0 > c =
    c b a escolhe a2 =
    c a b add b escolhe b2 =
    k c sub k2 =
    a2 b2 k2 fib_passo a3, b3, k3 =
} return a3, b3, k3;

# Combustivel 30: exato para k <= 30 (k = 31 devolve fib(30) sem aviso;
# `resto` > 0 denuncia).
calc::lambda_flow fibonacci(k) {
    0 1 k fib_passo fib, prox, resto =
} return fib, prox, resto;
```

Com o `k = 20` padrão ele dá `fib(20) = 6765`. Pedido para `k = 31`
(`--flow fibonacci --in k=31`), um passo além do combustível, ele devolve
`fib(30)` sem dizer nada, e só o `resto` avisa:

```text
flow 'fibonacci' outputs:
fib : scalar = 832040
prox : scalar = 1346269
resto : scalar = 1
```

### Quando o combustível acaba

O último pedaço do programa roda os mesmos dois estilos de fatorial com só
`@unroll(3)`, para `n = 6`, que precisa de seis passos:

```mnd
# --- 5. Combustivel insuficiente: errado, em silencio -----------------------
# Os mesmos passos com @unroll(3). Para n = 6 faltam tres copias.
@unroll(3)
calc::lambda_flow fat_passo_curto(n, acc) {
    n 0 > c =
    c n 1 escolhe fator =
    acc fator mul acc2 =
    n c sub n2 =
    n2 acc2 fat_passo_curto n3, acc3 =
} return n3, acc3;

@unroll(3)
calc::lambda_flow fat_direto_curto(n) {
    n 0 > c =
    n c sub fat_direto_curto r0 =
    c n r0 mul 1 escolhe r =
} return r;

# Os dois estilos erram, e erram DIFERENTE, porque a copia mais interna
# devolve os argumentos:
#   acumulador: devolve (n=3, acc=6*5*4)              -> 120, e resto = 3 avisa
#   direto:     devolve o argumento n=3 no lugar de fat(3) -> 6*5*4*3 = 360
calc::lambda_flow sem_combustivel(n) {
    n 1 fat_passo_curto resto, acumulador =
    n fat_direto_curto direto =
} return resto, acumulador, direto;
```

```text
flow 'sem_combustivel' outputs:
resto : scalar = 3
acumulador : scalar = 120
direto : scalar = 360
```

Os dois estão errados (6! é 720), e erram *diferente*, porque a cópia mais
interna devolve os argumentos:

- o estilo **acumulador** para em `n = 3, acc = 6·5·4`, dá 120, e o
  `resto = 3` denuncia o erro;
- o estilo **direto**, `n * fat(n − 1)`, recebe de volta o argumento `3` no
  lugar de `fat(3) = 6`, dá `6·5·4·3 = 360`, e não tem testemunha nenhuma.

### Um número grande demais

`13!` não cabe num int32. A aritmética do Maned dá a volta módulo 2³²: é um
contrato documentado, o mesmo em toda máquina. Então pedir `n = 13`
(`--flow fatorial --in n=13`) devolve 13! mod 2³²; o `resto = 1` aqui só diz
que faltou uma multiplicação por 1, que não muda nada:

```text
flow 'fatorial' outputs:
fat : scalar = 1932053504
resto : scalar = 1
```

O preâmbulo de quantização não pega isso, porque ele limita as *entradas*, não
os resultados intermediários. O `--trap-overflow` pega:

```text
error: flow 'fatorial': runtime error: overflow trap: op 'mul' (value v78 -> 'fat_passo$57$fat_passo$48$acc2') element 0 is 3113510400, outside int32 [-2147483648, 2147483647]; on a worker this wraps mod 2^32 silently - rescale an operand before this statement (the quant preamble bounds inputs, not intermediates)
```

## Tudo o que o Maned recusa, e por quê

`recusados/` tem sete programas que **têm** que falhar. A primeira linha de cada
um diz com qual mensagem, e o `check.sh` falha se algum deles chegar a rodar.

| Programa | Mensagem | Por quê |
|---|---|---|
| `x y kestrel` | `combinator 'kestrel' in a flow body is not executable yet` | pássaros se escrevem, não se chamam: `x y drop` |
| `x ycombinator` | `combinator 'ycombinator' in a flow body is not executable yet` | um ponto fixo diverge com avaliação estrita; use `@unroll(n)` |
| `x => x` | `lambda expressions (x => body / lambda ... end) are retracted` | a lambda anônima foi especificada, nunca implementada, e retirada (`E017`) |
| `e_par` chama `e_impar`, que chama `e_par` | `circular call between flows` | o grafo de chamadas tem que ser um DAG |
| `f` chama `f` | `in-body recursion requires a declared bound` | sem limite, sem recursão |
| `repeat(0)` | `repeat(0) is outside the macro-expansion bound 1..256` | o `ZERO` de Church é só `x` |
| `x mockingbird` | `combinator 'mockingbird' in a flow body is not executable yet` | valores são tensores, nunca funções |

Aqui estão eles, cada um completo. A linha `# ESPERA:` não é um comentário
para você: o `check.sh` lê essa linha e exige exatamente essa mensagem.

`recusados/01_kestrel_pelo_nome.mnd`:

```mnd
# ESPERA: combinator 'kestrel' in a flow body is not executable yet
# O passaro existe como termo λ, mas nao pode ser chamado pelo nome. Escreva: x y drop.
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;
in::x = 1;
in::y = 2;
calc::lambda_flow f(x, y) {
    x y kestrel r =
} return r;
```

`recusados/02_ycombinator.mnd`:

```mnd
# ESPERA: combinator 'ycombinator' in a flow body is not executable yet
# O Y e reservado e recusado: com avaliacao estrita, um ponto fixo diverge.
# O substituto e @unroll(n) (08_combustivel.mnd).
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;
in::x = 1;
in::y = 2;
calc::lambda_flow f(x) {
    x ycombinator r =
} return r;
```

`recusados/03_lambda_anonima.mnd`:

```mnd
# ESPERA: lambda expressions (x => body / lambda ... end) are retracted
# A lambda anonima foi especificada, nunca implementada, e retirada (E017).
# A abstracao que ficou e o calc::lambda_flow com nome.
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;
in::x = 1;
in::y = 2;
calc::lambda_flow f(x) {
    x => x r =
} return r;
```

`recusados/04_recursao_mutua.mnd`:

```mnd
# ESPERA: circular call between flows
# Recursao mutua e sempre erro: o grafo de chamadas tem que ser um DAG.
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;
in::x = 1;
in::y = 2;
calc::lambda_flow e_par(x) {
    x e_impar r =
} return r;

calc::lambda_flow e_impar(x) {
    x e_par r =
} return r;
```

`recusados/05_auto_chamada_sem_unroll.mnd`:

```mnd
# ESPERA: in-body recursion requires a declared bound
# Um flow so pode chamar a si mesmo com @unroll(n): sem limite, sem recursao.
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;
in::x = 1;
in::y = 2;
calc::lambda_flow f(x) {
    x 1 add y =
    y f r =
} return r;
```

`recusados/06_repeat_zero.mnd`:

```mnd
# ESPERA: repeat(0) is outside the macro-expansion bound 1..256
# O ZERO de Church (aplicar f zero vezes) nao e repeat(0): e so o x.
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;
in::x = 1;
in::y = 2;
calc::lambda_flow f(x) {
    repeat(0):
      x 1 add x =
    end
} return x;
```

`recusados/07_mockingbird.mnd`:

```mnd
# ESPERA: mockingbird
# M x = x x (auto-aplicacao) e reservado sem implementacao: um valor em
# Maned e um tensor de inteiros, nunca uma funcao, entao nada se aplica a si.
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=0;
in::x = 1;
in::y = 2;
calc::lambda_flow f(x) {
    x mockingbird r =
} return r;
```

Lidas juntas, as recusas dizem uma coisa só. **Todo programa termina, e o custo
dele é conhecido antes de rodar.** Sem ponto fixo ilimitado, sem
auto-aplicação, sem ciclo nas chamadas, sem laço sem contagem. É isso que
permite que o mesmo programa rode igual numa CPU, num
[worker Bark](https://maned-lang.com/kernel.html) ou em hardware futuro. E o preço é igualmente
claro: a linguagem não é Turing-completa, e o limite é escolha de quem
programa, com uma resposta errada em silêncio se a escolha for pequena demais.

## Então, como imitar um mockingbird?

Não dá. Em Maned você **escreve** os pássaros em vez de chamá-los, e isso
funciona para todo pássaro cujo `f` pode ficar fixo no código:

| Pássaro | Termo λ | Em Maned |
|---|---|---|
| `I` | `λx. x` | `x` |
| `K` | `λx.λy. x` | `x y drop` |
| `KI` | `λx.λy. y` | `x y swap drop` |
| `W` | `λf.λx. f x x` | `x dup f` |
| `C` | `λf.λx.λy. f y x` | `x y swap f` |
| `B` | `λf.λg.λx. f (g x)` | `x g f` |
| `T` | `λx.λf. f x` | `x f` |
| `S` | `λf.λg.λx. f x (g x)` | `x dup g f` (derivado nesta página) |
| `TRUE`, `FALSE`, `IF` | `K`, `KI`, `c a b` | máscaras 1 e 0, `c*a + (1-c)*b` |
| numeral `n` | `λf.λx. fⁿ x` | `repeat(n)` / `@unroll(n)` |
| `M` | `λx. x x` | **impossível**: um valor nunca é uma função |
| `Y` | `λf.(λx.f(x x))(λx.f(x x))` | **recusado**; `@unroll(n)` com máscara no lugar |

O mockingbird é o único pássaro que precisa que um valor *seja* uma função, e
essa é a única coisa que o Maned não deixa um valor ser. Todo o resto da
floresta já está no seu programa, na ordem em que você escreveu as palavras.

## Próximos passos

- [Lambda calculus and the birds](https://maned-lang.com/guides/lambda-calculus.html): a referência que este tutorial percorre, incluindo o status de cada nome de pássaro reservado.
- [Linear algebra](https://maned-lang.com/linear-algebra.html): iteração limitada em matrizes de verdade, e onde mora o corpo de um laço.
- [RPN syntax specification](https://maned-lang.com/spec/rpn-syntax.html): a especificação normativa, incluindo os avisos de retirada completos.
- Raymond Smullyan, *To Mock a Mockingbird* (1985), de onde vem a floresta.
