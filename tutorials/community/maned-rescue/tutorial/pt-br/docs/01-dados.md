# 1. Definir o problema e preparar as camadas

O LKP é a última posição sustentada pelas informações disponíveis. No exercício ele coincide com o ponto inicial de planejamento (*Initial Planning Point*, IPP) usado como referência para medir distâncias. A aplicação recebe esse ponto, altitude, hidrografia, trilhas e parâmetros de deslocamento. Ela devolve sete grades de probabilidade e um mapa que permite escolher um dia, ver a altitude e localizar as células prioritárias.

## Definir a área e os estados

A área de estudo é um quadrado sintético de 2.100 × 2.100 m. Use um sistema cartesiano local em metros, com origem no canto sudoeste, sem código EPSG. O eixo x cresce a leste e o eixo y cresce a norte. A grade tem 21 linhas e 21 colunas. Os índices começam em zero no canto noroeste. Cada célula tem 100 m de lado e área de 0,01 km². A célula `(i,j)` tem centro em `x = (j + 0,5) × 100` e `y = (20,5 − i) × 100` metros. O LKP (6, 4) fica em (450, 1.450) m. A altitude tem unidade vertical em metros e espaçamento horizontal de 100/3 m, com uma janela de 3 × 3 amostras por célula.

## Gerar as camadas

Rode o comando abaixo de `tutorial/pt-br` com Maned no PATH.

```bash
python3 codigo/scenario.py prepare work/base --lkp dados-exemplo/lkp.json
```

[`prepare`](../codigo/scenario.py) chama [`sintetico.mnd`](../../../sintetico.mnd) no diretório do cenário. Abra os flows `relevo_fino` e `mascaras` para ver como montar as camadas com índices de linha e coluna, comparações, produtos de matriz e operações ponto a ponto.

| Arquivo em `work/base/dados/` | Construção e uso |
| --- | --- |
| `altitude_fina.csv` | 63 × 63 amostras, em metros. A fórmula soma um vale que desce para sul, um morro perto de (5, 4) e um platô a oeste com borda íngreme. |
| `rio.csv`, `agua.csv` | Máscaras 21 × 21. A coluna 13 representa o rio do vale. No sintético, as duas máscaras são idênticas. |
| `trilha.csv`, `estrada.csv` | Máscaras 21 × 21. A trilha vai pela coluna 4 da linha 6 à 17 e vira para leste na linha 17 até a coluna 12. A camada de estradas contém zeros. |
| `lkp.csv` | Máscara 21 × 21. Depois de chamar o gerador, `prepare` grava um único valor 1 na posição do JSON. O resto vale zero. |
| `celula.csv` | Um valor de 100 m usado para calcular declives, distâncias e área. |

Os CSVs de entrada não têm cabeçalho e usam ponto decimal. O gerador inventa todas as coordenadas, feições e altitudes. Isso permite reproduzir o exemplo sem API ou registros de incidentes.

## Como o original prepara um ponto geográfico

O [pipeline real](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/real/README.md) começa com latitude, longitude e raio em km. `grade` em [`real/grade.mnd`](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/real/grade.mnd) usa um lado de célula de `2 × raio / 21`, converte o espaçamento para graus e ajusta a longitude pelo cosseno aproximado da latitude. [`baixa.py`](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/real/baixa.py) busca elevação SRTM 30 m via Open Topo Data e hidrografia, trilhas e estradas do OpenStreetMap via Overpass. [`importa_relevo.mnd`](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/real/importa_relevo.mnd) monta a grade de elevação, e `camadas` em [`rasteriza.mnd`](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/real/rasteriza.mnd) transforma os nós em máscaras e monta a camada fracionária de água. Os dois fluxos convergem no mesmo formato de entrada de [`resgate.mnd`](../../../resgate.mnd). O exercício usa o gerador local no lugar dessa etapa de aquisição.

Próximo capítulo · [Comportamento e terreno](02-perfil.md)
