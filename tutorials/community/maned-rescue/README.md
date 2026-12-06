# Maned Rescue

**Authors:** [@PedroLeuchs](https://github.com/PedroLeuchs), [@gaatsu](https://github.com/gaatsu), [@DanielRossano](https://github.com/DanielRossano), [@JorgeLFGuedes](https://github.com/JorgeLFGuedes)

**Tested with:** Maned 0.4.3 (build `734ec0b`), Python 3.13.5, and Bash 5.2.37 on x86-64 Debian 13 under WSL 2. The original model was also checked against the local Bark VM. Also verified on macOS 26 (Apple silicon) with Python 3.14.

Build a search-priority map from a lost person's Last Known Position (LKP). The exercise starts with an empty Maned file and adds a Markov model, elevation and river attraction, and a comparison with Koester's published hiker distance statistics. A browser displays the modeled probability for each of seven days on synthetic terrain.

- [English build guide](tutorial/en/README.md)
- [Tutorial em português do Brasil](tutorial/pt-br/README.md)

## Requirements

- Bash, `curl`, Python 3.8+ with its standard library, and a current desktop browser
- Maned 0.4.3 ([install guide](https://maned-lang.com/install.html)). The command below installs the pinned version. Windows readers can run the commands in WSL 2.

## Run it

From the root of a fresh checkout of `maned-lang-docs`:

```bash
cd tutorials/community/maned-rescue/tutorial/en
bash code/install.sh
export PATH="$HOME/.local/share/maned-rescue-tutorial/0.4.3/bin:$PATH"
python3 code/scenario.py prepare work/build --lkp sample-data/lkp.json
python3 code/scenario.py build work/build --lang en
```

Expected checks:

```text
lkp_ok : [1] = [1]
rows_ok : [1] = [1]
mass_ok : [1] = [1]
```

Open `work/build/map.html` and select day 7. The highest-probability cell is row 11, column 13, at 4.000087%. The 31 outlined cells contain just over half of the modeled probability. The build generates its own inputs and works offline after installation.

## How it works

The `states` flow constructs coordinates with `reshape` and `matmul`, aggregates elevations with `avgpool2d`, and starts the distribution at the LKP. The `transitions` flow builds and checks a row-stochastic matrix. The `advance`, `day`, and `forecast` flows use fixed-point linear algebra and `repeat(8)` to produce daily maps. The `reference_rings` flow compares the day-7 distribution with the published reference distances. The build guide walks through each flow and shows how removing the river bonus changes the map.

## Files

| Path | What it contains |
| --- | --- |
| `tutorial/en/code/search.mnd` | Completed teaching model, also provided in the Portuguese track |
| `tutorial/en/code/two_cells.mnd` | Two-state matrix multiplication example |
| `sintetico.mnd` | Synthetic terrain, river, and trail generator from the original project |
| `resgate.mnd` | Original model for comparison, with cliff passability, drainage and Bark propagation |
| `tutorial/en/`, `tutorial/pt-br/` | Localized guides, scenario runner, LKP configuration, and offline viewer |

The [original project](https://github.com/gaatsu/maned-rescue) provides background on the research and the real-data pipeline. This contribution uses generated terrain and an invented LKP.
