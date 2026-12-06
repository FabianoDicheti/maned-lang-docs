# 4. Executar o modelo original e interpretar o mapa

Depois de [construir seu modelo em Maned](00-construir.md), compare com o `resgate.mnd` do projeto original. De `tutorial/pt-br`, prepare o cenário e execute o original com terreno. Para a comparação, prepare as mesmas entradas em outro diretório e zere o peso do terreno. Mantenha a mobilidade e o LKP iguais.

```bash
python3 codigo/scenario.py prepare work/base --lkp dados-exemplo/lkp.json
python3 codigo/scenario.py run work/base --lang pt-BR --mobility-q 500 --terrain-q 10000
python3 codigo/scenario.py prepare work/uniform --lkp dados-exemplo/lkp.json
python3 codigo/scenario.py run work/uniform --lang pt-BR --mobility-q 500 --terrain-q 0
```

## Montar a visualização

[`run`](../codigo/scenario.py) chama `resgate.mnd --verify` e confere seis indicadores do modelo. O flow `resumo` grava `saida/mapa_d1.csv` a `saida/mapa_d7.csv`. Cada valor de mapa representa `p × 10.000`. Por exemplo, `547.9021 / 10000 = 0.05479021`, ou 5,479021%. As saídas auxiliares são `peso.csv` (peso base do destino com atrativos), `penhasco.csv`, `canal.csv`, `koester.csv`, `erro_koester.csv` e `topo.csv` (máscara de máximos, um bit por dia).

Para montar sua própria visualização, siga [`summarize` e `render`](../codigo/render_map.py). Leia os CSVs, converta as probabilidades e ordene as células em ordem decrescente. Em caso de empate, use linha e coluna crescentes. Selecione células até atingir pelo menos 0,5 de probabilidade acumulada. Como todas têm a mesma área, o prefixo ordenado dá a menor quantidade de células para atingir esse limiar. Elas podem estar separadas. O código exporta os totais e o pico para `saida/summary.csv`. [`draw()`](../codigo/map.html) pinta as células com uma escala fixa de 0 a 5% (cores saturadas acima disso), marca o conjunto prioritário e mantém o LKP, o rio e a trilha visíveis. Selecione **Altitude média** para comparar a distribuição com o relevo. Passe o cursor sobre uma célula para ver seus índices, probabilidade e altitude.

## Ler a comparação

Abra `work/base/map.html` e `work/uniform/map.html` pelo menu do navegador ou com `Invoke-Item` no PowerShell, a partir de `tutorial/pt-br`. Selecione o dia 2 nos dois. A área abaixo é o número de células contornadas multiplicado por 0,01 km².

| Cenário | Pico (linha, coluna) | Probabilidade no pico | Células prioritárias | Área | Massa nas células prioritárias |
| --- | --- | --- | --- | --- | --- |
| `base` | (9, 7) | 5,479021% | 15 | 0,15 km² | 52,002778% |
| `uniform` | (6, 4) | 3,150318% | 22 | 0,22 km² | 50,515276% |

Com o terreno ativado, a descida e as feições lineares redistribuem a massa e a fronteira do platô dificulta o movimento a leste. O pico chega à coluna 7, junto à borda do platô. Sem essas influências, no dia 2 o pico permanece no LKP. Esse experimento mede o efeito conjunto de mudar `terreno`, incluindo o efeito dos paredões. Para ver como um LKP diferente muda a distribuição, edite `row` e `column` no JSON e repita os passos em uma nova pasta de cenário.

O mapa modela a posição no fim de cada dia. A distribuição parte de um LKP exato, mantém transições fixas, limita as direções de movimento e retém massa na área de estudo. Próximo à borda, esse confinamento pode distorcer a forma da mancha. O tutorial usa relevo idealizado e deixa de fora pistas novas, áreas já vasculhadas, esforço, acesso das equipes ou probabilidade de detecção. Assim, a cobertura de 50% se refere à distribuição modelada, sem estimar a chance de êxito da busca. A validação histórica do trabalho original está no [relatório](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/RELATORIO.md).

## Verificação

`drenagem_ok`, `linhas_ok`, `lkp_ok`, `P_ok`, `P_estocastica` e `massa_ok` devem valer 1 em `run.log`, com `verify: PASS`. No dia 7 a massa total em `summary.csv` é `0.99993355` em `base` e `0.99990985` em `uniform`. Os pequenos desvios de 1 vêm do truncamento descrito no [capítulo 3](03-markov.md).

Os comandos de preparação e execução do modelo original foram verificados em PowerShell com WSL 2. Os 42 CSVs de cada idioma coincidiram byte a byte. Os quatro arquivos HTML foram abertos no Microsoft Edge 158.0.4370.61, com os controles de dia e de altitude testados. A verificação cobre a aplicação sintética. A instalação inicial do WSL, a aquisição dos dados reais e os comandos de abertura em Linux desktop ficaram fora da verificação por não fazerem parte do ambiente de teste. No macOS 26 (Apple silicon), as duas execuções imprimiram `verify: PASS` contra a Bark VM local e reproduziram exatamente a tabela acima e os totais do dia 7.
