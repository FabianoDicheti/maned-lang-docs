# 2. Traduzir comportamento e terreno em pesos

O perfil de referência é **caminhante em terreno montanhoso de região temperada** (*Hiker, Mountain, Temperate*), de Robert J. Koester, *Lost Person Behavior* (dbS Productions, 2008). A distância publicada é em linha reta do IPP ao local do achado. Neste exemplo, o IPP coincide com o LKP. As quatro distâncias e suas proporções acumuladas constam na tabela 1 do estudo aplicado que reproduz as estatísticas do livro. [Página da editora](https://dbs-sar.com/LPB/lpb.htm) · [Tabela 1, Journal of Search & Rescue](https://journalofsar.com/wp-content/uploads/2020/04/pragmatic-approach-sar.pdf#page=7)

## De onde vêm os valores

| Entrada ou hipótese | Valor | Origem e efeito |
| --- | --- | --- |
| `koester_km` | 1,1 / 3,1 / 5,8 / 11,3 km | Publicado para o perfil citado. Em `resumo`, cada raio define uma máscara de centros de célula dentro ou sobre seu limite. |
| `koester_p` | 25% / 50% / 75% / 95% | Proporções históricas acumuladas publicadas para os quatro raios. Em `resumo`, a soma dos quatro desvios absolutos produz `erro_koester.csv` para cada dia. |
| `mobilidade` original | 7 km²/dia (`70000`) | Calibração do projeto para Pico Paraná em [`real/calibra.sh`](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/real/calibra.sh). O projeto escolheu comparar o dia 2 aos quatro alvos. A mobilidade entra em `pesos` como chance de sair da célula. |
| `mobilidade` do exercício | 0,05 km²/dia (`500`) | Valor didático já adotado no [`roda.sh`](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/roda.sh) sintético. A versão tutorial o passa como `--mobility-q 500` nos dois cenários. |
| `terreno` | 1 em `base`, 0 em `uniform` | Comparação didática. Mistura a atração calculada do terreno com a atração uniforme das vizinhas existentes. |
| Hidrografia e caminhos | Rio +3, canal +3, trilha +2, estrada +0 | Pesos heurísticos do código original. `atrativos` soma os bônus ao peso base 1 da célula de destino. `usa_agua=0` seleciona o rio binário. `jusante=0` deixa desligado o bônus direcional de seguir o escoamento. |
| Topografia | +1 de atração por 20% de descida, limiar de paredão de 100% (45°) | Heurísticas do projeto, definidas por `declive_ponto=2000` e `declive_max=10000`. A descida aumenta a atração e os degraus íngremes reduzem a fração atravessável. |

As opções “perdida”, “atrasada” e “separada” do seletor original correspondem a rótulos de casos do YOSAR. A mobilidade associada a esses perfis vem dos ajustes do projeto. O tutorial usa uma única referência LPB para a comparação radial e mantém o mesmo caminhante nos dois cenários. A tabela de Koester entra no diagnóstico de distâncias e influenciou o modelo real pela calibração de mobilidade. O exemplo sintético tem uma grade pequena demais para reproduzir a distribuição publicada. No dia 2 de `base`, a primeira faixa já acumula `0.9997` da massa exportada em `koester.csv`. [Perfis do projeto](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/real/perfis.csv) · [Relatório](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/RELATORIO.md)

## Construir a atração de uma vizinha

Em [`resgate.mnd`](../../../resgate.mnd), `relevo` tira a média dos nove pontos por célula com `avgpool2d`. Em cada fronteira, compara os três degraus finos com o limiar de declive. Uma fronteira com dois degraus transitáveis, por exemplo, tem fração aproximada de 2/3. Em `atrativos`, cada célula drena para a vizinha de maior queda positiva. `drenagem` acumula a área de contribuição usando `escoa`; `drenagem_ok` testa se mais uma iteração altera o resultado. O limiar padrão de 10 km² excede os 4,41 km² totais do exercício, então `canal.csv` fica zerado. A camada de rio ainda afeta a transição.

`atracao` calcula o bônus de descida a partir da diferença de altitude média dividida por `lado_em_m × 0,2`, com mínimo zero. Some o bônus ao peso da célula de destino e multiplique pela fração atravessável. Para uma vizinha existente, a atração final é `T × A_terreno + (1 − T)`, com `T = terreno/10000`. Com `T=0`, cada vizinha existente recebe atração 1, e o modelo também ignora o bloqueio de paredões.

## Onde entra Maned

O guia e o lançamento usam **Maned**, nome de uma linguagem de fluxo de dados para álgebra linear com aritmética inteira. A origem do nome não é explicada nos materiais consultados. `maned-run` e `maned-serve` são os executáveis e `.mnd` é a extensão dos programas. Em notação pós-fixa, `p P matmul next =` empilha os operandos, multiplica e atribui a `next`. O gerador, o cálculo de terreno e a propagação são Maned. `maned-run --verify` compara o interpretador local com os flows de propagação roteados à VM Bark. A interface original usa `maned-serve` para expor o mesmo modelo por HTTP. A adaptação didática chama o CLI em Python, configura a máscara de LKP e converte os CSVs em mapa local. [Guia Maned](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/docs-maned/12_MANED_LANGUAGE_GUIDE.md) · [Maned 0.4.3](https://github.com/fabianodicheti/maned/releases/tag/v0.4.3)

Próximo capítulo · [Cadeia de Markov](03-markov.md)
