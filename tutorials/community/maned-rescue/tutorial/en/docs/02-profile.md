# 2. Translate behavior and terrain into weights

The reference profile is **a hiker in mountainous terrain in a temperate region** (*Hiker, Mountain, Temperate*), from Robert J. Koester's *Lost Person Behavior* (dbS Productions, 2008). The published distance is the straight-line distance from the IPP to the find location. In this exercise, the IPP coincides with the LKP. Table 1 of the applied study reproduces the four distances and cumulative shares from the book. [Publisher's book page](https://dbs-sar.com/LPB/lpb.htm) · [Table 1, Journal of Search & Rescue](https://journalofsar.com/wp-content/uploads/2020/04/pragmatic-approach-sar.pdf#page=7)

## Where the values come from

| Input or assumption | Value | Source and effect |
| --- | --- | --- |
| `koester_km` | 1.1 / 3.1 / 5.8 / 11.3 km | Published for the reference profile. In `resumo`, each radius defines a mask of cell centers within or on its boundary. |
| `koester_p` | 25% / 50% / 75% / 95% | Published historical cumulative shares for the four radii. In `resumo`, the sum of the four absolute differences produces `erro_koester.csv` for each day. |
| Original `mobilidade` | 7 km²/day (`70000`) | The project's Pico Paraná calibration in [`real/calibra.sh`](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/real/calibra.sh). The project chose to compare day 2 with the four targets. Mobility enters `pesos` as the chance of leaving a cell. |
| Exercise `mobilidade` | 0.05 km²/day (`500`) | Teaching value already used in the synthetic [`roda.sh`](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/roda.sh). The tutorial passes it as `--mobility-q 500` in both runs. |
| `terreno` | 1 in `base`, 0 in `uniform` | Teaching comparison. Blends terrain-based attraction with uniform attraction across existing neighbors. |
| Hydrography and paths | River +3, channel +3, trail +2, road +0 | Heuristic weights from the original code. `atrativos` adds the bonuses to the destination's base weight of 1. `usa_agua=0` selects the binary river layer. `jusante=0` disables the downstream direction bonus. |
| Topography | +1 attraction per 20% downhill grade, 100% (45°) cliff threshold | Project heuristics set by `declive_ponto=2000` and `declive_max=10000`. Downhill movement increases attraction and steep steps lower the crossable fraction. |

The original interface's “lost,” “overdue,” and “separated” choices come from YOSAR case labels. Mobility for those profiles comes from the project's own fitting. The tutorial uses a single LPB reference for the radial comparison and keeps the same hiker in both scenarios. Koester's table feeds the distance diagnostic and informed the real-data model through mobility calibration. The synthetic grid is too small to reproduce the published distribution. On day 2 in `base`, the first radius already contains `0.9997` of the mass reported in `koester.csv`. [Project profiles](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/real/perfis.csv) · [Project report](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/RELATORIO.md)

## Build a neighbor's attraction

In [`resgate.mnd`](../../../resgate.mnd), `relevo` averages the nine samples per cell with `avgpool2d`. At each cell boundary it compares the three fine elevation steps to the grade threshold. A boundary with two passable steps, for example, has a crossable fraction of about 2/3. In `atrativos`, each cell drains toward its neighbor with the largest positive drop. `drenagem` accumulates the contributing area using `escoa`, and `drenagem_ok` checks whether one more iteration changes the result. The default 10 km² threshold exceeds the exercise's total 4.41 km², so `canal.csv` is all zero. The mapped river still affects transitions.

`atracao` computes the downhill bonus as the mean elevation difference divided by `cell_size_in_m × 0.2`, floored at zero. Add that bonus to the destination weight and multiply by the crossable fraction. For an existing neighbor, final attraction is `T × A_terrain + (1 − T)`, with `T = terreno/10000`. At `T=0`, each existing neighbor has attraction 1, and the model also ignores cliff barriers.

## Where Maned fits

The language guide and the release use **Maned** for an integer dataflow language for linear algebra. The origin of the name is undocumented in the sources consulted. `maned-run` and `maned-serve` are the executables, and `.mnd` is the program extension. The language uses postfix operations. For example, `p P matmul next =` stacks the operands, multiplies them, and assigns the result to `next`. The generator, terrain calculations, and propagation all run in Maned. `maned-run --verify` compares the local interpreter with the propagation flows routed to the Bark VM. The original interface uses `maned-serve` to expose the same model over HTTP. The teaching adaptation uses Python to call the CLI, configure the LKP mask, and convert CSVs to a local map. [Maned guide](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/docs-maned/12_MANED_LANGUAGE_GUIDE.md) · [Maned 0.4.3](https://github.com/fabianodicheti/maned/releases/tag/v0.4.3)

Next chapter · [Markov chain](03-markov.md)
