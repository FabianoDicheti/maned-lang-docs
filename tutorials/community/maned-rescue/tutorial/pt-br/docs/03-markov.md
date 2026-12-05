# 3. Montar e propagar a cadeia de Markov

## Calcular duas células à mão

Considere duas células contíguas, A e B, com LKP em A. Use as probabilidades abaixo para praticar a multiplicação. A linha representa a origem e a coluna representa o destino.

```text
              para A   para B
    de A        0,75     0,25
    de B        0,50     0,50

p₀ = [1, 0]
p₁ = p₀ P = [1 × 0,75 + 0 × 0,50, 1 × 0,25 + 0 × 0,50]
           = [0,75, 0,25]
p₂ = p₁ P = [0,75 × 0,75 + 0,25 × 0,50, 0,75 × 0,25 + 0,25 × 0,50]
           = [0,6875, 0,3125]
```

O flow `propagate` em [`two_cells.mnd`](../codigo/two_cells.mnd) implementa exatamente essas duas multiplicações. A escala fixa tem quatro casas decimais, então o código usa `7500` para 0,75 e divide o produto por 10.000 com `elemwise_div`. De `tutorial/pt-br`, rode `maned-run codigo/two_cells.mnd` e confira `[7500, 2500]` e `[6875, 3125]`.

## Fazer a mesma conta na grade

1. **Inicializar.** Em [`resgate.mnd`](../../../resgate.mnd), `pesos` transforma a máscara do LKP em `p0`. Uma única célula começa com probabilidade 1. Em ordem por linhas, `(i,j)` corresponde ao índice `21i+j`; o LKP (6, 4) tem índice 130.
2. **Distribuir a chance de mover.** O teto de movimento por passo é `m = min(1, mobilidade / (8 × lado_em_km²))`, em que `lado_em_km²` representa o quadrado do lado medido em km. Com 0,05 km²/dia e lado de 0,1 km, `m = 0,625`. `fatia` distribui `m × A / soma(A)` entre as vizinhas a leste, oeste, sul e norte. Na borda, direções inexistentes recebem zero. Se a soma das atrações é zero, a massa fica na célula. Em todos os casos, `W0 = 1 − (We + Ww + Ws + Wn)` retém a sobra da divisão inteira.
3. **Conferir a matriz.** `confere` reconstrói `P` de tamanho 441 × 441. Cada origem tem até cinco destinos (incluindo ela mesma). `P_estocastica` confere a soma das linhas, e `P_ok` compara `pP` com a implementação em cinco grades usando um vetor de teste.
4. **Propagar sem guardar a matriz densa.** `espalha` multiplica a grade atual por cada uma das cinco grades de transição, elemento a elemento. `desloca` constrói `S[i,j] = 1` quando `j = i + 1`. Para leste, por exemplo, `(p ∘ We) S` transfere a massa uma coluna para a direita. Com `S` e sua transposta, faça os quatro deslocamentos e some os resultados com `p ∘ W0`. Isso implementa `p_{t+1} = p_t P`.
5. **Exportar um mapa por dia.** `dia` repete `passo` oito vezes. Os flows `dia1` a `dia7` encadeiam as saídas na VM Bark. Um passo equivale a 1/8 do dia simulado, com permanência ou deslocamento de até uma célula ortogonal. No dia `d`, o mapa representa a distribuição após `8d` passos.

O modelo inteiro usa quatro casas nos pesos e oito na massa (`100000000` vale 1). `passo` divide a massa em partes alta e baixa para evitar estouro de inteiros de 32 bits e trunca a parte fracionária a cada passo. `massa_ok` aceita uma perda de até `441 × 56 × 10⁻⁸` no fim do dia 7. Em `resumo`, a multiplicação de uma matriz 7 × 441 por uma máscara radial 441 × 4 soma a probabilidade em cada raio de Koester para cada dia.

Próximo capítulo · [Gerar e interpretar o mapa](04-mapa.md)
