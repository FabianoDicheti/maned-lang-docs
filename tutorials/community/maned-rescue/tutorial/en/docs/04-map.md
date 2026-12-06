# 4. Run the original model and interpret the map

After [building your Maned model](00-build.md), compare it with the original project's `resgate.mnd`. From `tutorial/en`, prepare the scenario and run the original model with terrain. For comparison, prepare the same inputs in another directory and set the terrain weight to zero. Keep mobility and the LKP fixed.

```bash
python3 code/scenario.py prepare work/base --lkp sample-data/lkp.json
python3 code/scenario.py run work/base --lang en --mobility-q 500 --terrain-q 10000
python3 code/scenario.py prepare work/uniform --lkp sample-data/lkp.json
python3 code/scenario.py run work/uniform --lang en --mobility-q 500 --terrain-q 0
```

## Assemble the visualization

[`run`](../code/scenario.py) calls `resgate.mnd --verify` and checks six model indicators. The `resumo` flow writes `saida/mapa_d1.csv` through `saida/mapa_d7.csv`. Each exported map value represents `p × 10,000`. For example, `547.9021 / 10000 = 0.05479021`, or 5.479021%. The auxiliary outputs are `peso.csv` (destination weight including attractors), `penhasco.csv`, `canal.csv`, `koester.csv`, `erro_koester.csv`, and `topo.csv` (mask of maximum-probability cells, one bit per day).

To assemble your own visualization, follow [`summarize` and `render`](../code/render_map.py). Read the CSVs, convert the probabilities, and sort cells in descending order. Break ties by ascending row and column. Select cells until their cumulative probability reaches at least 0.5. Because all cells have the same area, the sorted prefix gives the fewest cells needed to meet that threshold. Those cells can be disjoint. The code exports totals and peak values to `saida/summary.csv`. [`draw()`](../code/map.html) colors cells on a fixed 0–5% scale (with saturation above that), outlines the priority set, and keeps the LKP, river, and trail visible. Select **Mean elevation** to compare the distribution with the terrain. Hover over a cell to see its indices, probability, and elevation.

## Read the comparison

Open `work/base/map.html` and `work/uniform/map.html` through the browser menu or use `Invoke-Item` from `tutorial/en` in PowerShell. Select day 2 on both. The area below is the number of outlined cells multiplied by 0.01 km².

| Scenario | Peak (row, column) | Peak probability | Priority cells | Area | Mass in priority cells |
| --- | --- | --- | --- | --- | --- |
| `base` | (9, 7) | 5.479021% | 15 | 0.15 km² | 52.002778% |
| `uniform` | (6, 4) | 3.150318% | 22 | 0.22 km² | 50.515276% |

With terrain enabled, downhill movement and linear features redistribute mass, and the plateau boundary makes eastward movement harder. The peak shifts to column 7, beside the plateau edge. With those influences disabled, the day 2 peak stays at the LKP. This exercise measures the combined effect of changing `terreno`, including the cliff barriers. To see how a different LKP changes the distribution, edit `row` and `column` in the JSON and repeat the steps in a new scenario directory.

The map models position at the end of each day. The distribution starts from an exact LKP, uses fixed transitions, limits movement directions, and retains mass inside the study area. This confinement can distort the distribution near the edge. The tutorial uses idealized terrain and leaves out new clues, areas already searched, search effort, team access, and detection probability. The 50% coverage therefore describes the modeled distribution. It does not estimate the probability of search success. The original project's historical evaluation is in the [report](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/RELATORIO.md).

## Verification

`drenagem_ok`, `linhas_ok`, `lkp_ok`, `P_ok`, `P_estocastica`, and `massa_ok` should each equal 1 in `run.log`, with `verify: PASS`. On day 7, the total mass in `summary.csv` is `0.99993355` in `base` and `0.99990985` in `uniform`. Small deviations from 1 come from truncation as described in [chapter 3](03-markov.md).

The original model's preparation and run commands were verified from PowerShell with WSL 2. All 42 CSVs per language matched byte for byte. The four HTML files were opened in Microsoft Edge 158.0.4370.61, and the day and elevation controls were tested. Verification covers the synthetic application. Initial WSL setup, real-data acquisition, and the desktop Linux opening commands fell outside the test environment. On macOS 26 (Apple silicon), both runs printed `verify: PASS` against the local Bark VM and reproduced the table above and the day-7 totals exactly.
