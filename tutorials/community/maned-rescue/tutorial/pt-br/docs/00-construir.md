# Construa seu próprio mapa de busca em Maned

Você vai escrever um programa `.mnd` que parte do LKP, monta uma matriz de transição com relevo e hidrografia e exporta sete mapas. O terreno sintético e o visualizador já estão disponíveis, assim você pode se concentrar na linguagem e no modelo. O [`search.mnd`](../codigo/search.mnd) é a solução de referência, organizada nos mesmos quatro blocos deste guia.

## 1. Declare as entradas e coloque o LKP na grade

Depois de instalar as dependências pelo [README](../README.md), rode estes comandos de `tutorial/pt-br`.

```bash
maned-run codigo/two_cells.mnd
python3 codigo/scenario.py prepare work/mine --lkp dados-exemplo/lkp.json
cd work/mine
mkdir -p saida
```

Crie um arquivo vazio `search.mnd` em `work/mine`. Digite as diretivas `mnd::`, as entradas `in::` e o flow `states` do primeiro bloco da [solução](../codigo/search.mnd). Mantenha os caminhos dos CSVs relativos a `work/mine`. A entrada `idx` é um vetor com os índices 0 a 20. Use `reshape` para obter um vetor linha e um vetor coluna. Gere vetores de uns com uma comparação de cada vetor consigo mesmo e use `matmul` para repetir os índices pela grade. Achate as duas grades em colunas 441 × 1, preservando a ordem por linhas.

Use `avgpool2d` de janela 3 e passo 3 para converter as 63 × 63 amostras de altitude em médias das 21 × 21 células. Converta a altitude de escala fixa para metros inteiros por divisão por 10.000. Achate o rio em um vetor linha e a máscara do LKP em `seed`. Multiplique `seed` por 10.000 para que a distribuição inicial use oito casas decimais. Na notação pós-fixa de Maned, a instrução que faz isso se lê da esquerda para a direita.

```maned
seed 10000 scalar_mul p0 =
```

Rode `maned-run search.mnd`. Confira `lkp_ok : [1] = [1]` e a forma `[1x441]` de `p0`. Com o LKP (6, 4), o índice 130 tem valor 100.000.000. Os demais índices têm valor zero. Os [dados e coordenadas](01-dados.md) explicam como editar o LKP.

## 2. Monte as transições e teste as linhas

Acrescente o flow `transitions` do segundo bloco. Pense em cada elemento `P[a,b]` como “saindo de a, qual a chance de acabar em b?”. Para comparar todos os pares, multiplique cada coluna de coordenadas por uma linha de uns para obter a coordenada da origem em cada linha. Transponha a coluna e multiplique-a por uma coluna de uns para obter a coordenada do destino em cada coluna.

1. **Identifique vizinhas.** Calcule `distance2 = dr² + dc²` usando `elemwise_mul` para elevar cada diferença ao quadrado. A condição `distance2 1 == neighbor =` permite apenas movimentos ortogonais. Distância quadrada zero identifica a diagonal de permanência.
2. **Escolha o peso.** Use peso base 1, mais `max(0, altitude_origem − altitude_destino) / 20 m`, limitado a 4 para o bônus de descida. Adicione +2 para destinos no rio. Aplique a máscara de vizinhas ao peso total. Os bônus são hipóteses didáticas.
3. **Divida a massa.** Use `{axis: 1} tensor_sum` para somar as atrações por origem. Para cada vizinha, atribua `move × A[a,b] / soma A[a,*]`. Coloque o restante na diagonal para cada linha somar exatamente 1, inclusive após truncar as divisões.

Com `move_q=6250`, a chance de mover é 0,625. Esse valor corresponde à mobilidade didática de 0,05 km²/dia no [modelo original](03-markov.md), com oito passos por dia e células de 100 m. Se as atrações forem `[1, 3]` nas duas vizinhas de uma célula, as probabilidades de movimento são 0,1562 e 0,4687 após truncar. A permanência recebe 0,3751. Rode `maned-run search.mnd` de novo e confira `P : [441x441]` e `rows_ok : [1] = [1]`.

## 3. Encadeie os passos e gere o mapa

Digite `advance`, `day`, `forecast` e as sete declarações `out::mapa_d*` do terceiro bloco. Em um passo o vetor linha é multiplicado por `P`, como no [exemplo de duas células](03-markov.md). A escala de oito casas torna `p × P` grande demais para um inteiro de 32 bits. Para usar a técnica do projeto original, separe `p = hi × 10000 + lo`, calcule `hi P` e `lo P` e some `hi P + trunc(lo P / 10000)`.

`repeat(8)` constrói um dia. `forecast` passa a saída de cada dia à entrada do próximo e usa `reshape` para exportar grades 21 × 21. Rode `maned-run search.mnd` e confirme `mass_ok : [1] = [1]` e os sete arquivos `saida/mapa_d*.csv`.

## 4. Compare com o perfil publicado e teste os pesos

Acrescente `reference_rings` e suas duas declarações de saída. Em células de 100 m, 1,1 km equivale a 11 células. Logo o primeiro raio quadrado vale 121. O vetor `radius2` repete a conversão para os quatro [raios de Koester](02-perfil.md). Calcule a distância quadrada de cada centro ao LKP e use `<=` para formar a máscara 441 × 4. Multiplique pela distribuição do dia 7 e compare com as proporções históricas. Essa comparação é um exercício de diagnóstico escolhido para o dia 7. O projeto original usou o dia 2 na calibração, e a grade sintética limita a interpretação dos dois testes.

De `work/mine`, confira primeiro a saída direta e volte ao diretório do tutorial para gerar o HTML com seu próprio arquivo.

```bash
maned-run search.mnd > build.log
cat saida/lpb_modeled_d7.csv
cd ../..
python3 codigo/scenario.py build work/mine --source work/mine/search.mnd --lang pt-BR
python3 codigo/scenario.py prepare work/build-no-river --lkp dados-exemplo/lkp.json
python3 codigo/scenario.py build work/build-no-river --source work/mine/search.mnd --lang pt-BR --river-bonus-q 0
```

Abra `work/mine/map.html` e `work/build-no-river/map.html` no navegador e compare o dia 7. Com o bônus de rio, o pico fica em (11, 13), com **4,000087%**. Com bônus zero, o pico fica em (12, 13), com **2,435326%**. O contorno destaca as células de maior probabilidade até alcançar pelo menos 50% da massa modelada naquele dia. A massa até 1,1 km no primeiro cenário aparece como `0.5314` em `lpb_modeled_d7.csv`. O arquivo `lpb_difference_d7.csv` guarda a probabilidade modelada menos o alvo publicado em cada raio. Observe como o mapa conserva o desenho do rio quando o bônus está zerado, mesmo sem influência direta da máscara sobre a transição.

Como próximo exercício, acrescente uma atração de trilha com a mesma técnica usada para o rio. Leia `dados/trilha.csv`, indique um peso fixo ou ajustável e crie um terceiro cenário, mantendo o LKP e a mobilidade. Compare `summary.csv` antes e depois. O [modelo original](04-mapa.md) acrescenta passagens de paredão, canais de drenagem e propagação em Bark. A [cadeia original](03-markov.md) mostra como trocar a matriz densa por cinco grades quando o tamanho do problema cresce.
