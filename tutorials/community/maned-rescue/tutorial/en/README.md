# Build a search map in Maned

Write a Maned program that estimates where a lost person might be on days 1 through 7 from their Last Known Position (LKP). You will define states, build a transition matrix, and propagate probability using terrain and hydrography. The exercise provides synthetic data and a local viewer. You can then compare your model with the original implementation.

[Leia em português](../pt-br/README.md)

## Install

Use the full repository, with `resgate.mnd` and `sintetico.mnd` at its root. You need Bash, `curl`, Python 3.8+ (standard library), Maned 0.4.3 with the Bark worker, and a modern browser. The installer pins the Maned version and needs internet access. The scenario runs offline after installation. On Debian or Ubuntu, install any missing system dependencies with `sudo apt-get update && sudo apt-get install -y bash curl python3 ca-certificates`.

On **Windows PowerShell**, check your distribution with `wsl -l -v`. If you have yet to install WSL, run `wsl --install -d Ubuntu` in PowerShell as administrator and finish setting up Ubuntu. From the repository root in PowerShell, enter the tutorial and open WSL Bash.

```powershell
Set-Location .\tutorial\en
wsl -- bash
```

On Linux or macOS, enter `tutorial/en` from the repository root. Run the commands below in the **same Bash session**, from `tutorial/en`. The [lkp.json](sample-data/lkp.json) file sets the LKP at row 6, column 4. You can edit `row` and `column` (integers from 0 to 20) before preparing the data.

```bash
bash code/install.sh
export PATH="$HOME/.local/share/maned-rescue-tutorial/0.4.3/bin:$PATH"
```

## Build the application

Follow the [Maned build guide](docs/00-build.md) to create `work/mine/search.mnd` from an empty file. Run each part as you add flows for states, transitions, propagation, and comparison with Koester's published profile.

To check the finished solution before writing your own, run the following commands in the same Bash session. The river bonus is the only setting that changes between runs.

```bash
maned-run code/two_cells.mnd
python3 code/scenario.py prepare work/build --lkp sample-data/lkp.json
python3 code/scenario.py build work/build --lang en
python3 code/scenario.py prepare work/build-no-river --lkp sample-data/lkp.json
python3 code/scenario.py build work/build-no-river --lang en --river-bonus-q 0
```

Open both maps in your system browser. On Windows, leave Bash with `exit` and run the following in PowerShell, still in `tutorial/en`.

```powershell
Invoke-Item .\work\build\map.html
Invoke-Item .\work\build-no-river\map.html
```

On macOS, run `open work/build/map.html work/build-no-river/map.html`. On a Linux desktop, run `xdg-open work/build/map.html` and `xdg-open work/build-no-river/map.html`. You can also open the files from the browser menu.

Each scenario directory contains inputs in `dados/`, outputs in `saida/`, the `prepare.log` and `build.log` logs, and a `map.html`. `--move-q` accepts 0 to 10000, representing a 0 to 1 chance of movement per step. `--river-bonus-q` accepts 0 to 20000, adding 0 to 2 to the attraction of a river destination. `--source` selects your own Maned file. To try a different LKP or parameter value, use another directory under `work/` and repeat `prepare` and `build`.

## Expected results

- The two-cell Maned example outputs `p1 = [7500, 2500]` and `p2 = [6875, 3125]`.
- In each scenario, `lkp_ok`, `rows_ok`, and `mass_ok` equal 1. The map shows 441 cells with day and elevation-layer controls.
- On day 7, the peak is (11, 13) at 4.000087%, with 31 cells inside the priority outline. With a river bonus of zero, the peak is (12, 13) at 2.435326%, with 42 priority cells. Find all seven days in `saida/summary.csv`.

## Explore and compare

1. [Define the problem and prepare the layers](docs/01-data.md)
2. [Translate behavior and terrain into weights](docs/02-profile.md)
3. [Build and propagate the Markov chain](docs/03-markov.md)
4. [Run the original model and interpret the map](docs/04-map.md)

Verified on x86-64 Debian 13 under WSL 2 with Bash 5.2.37, Python 3.13.5, and Maned 0.4.3 (build `734ec0b`). Each stage in the build guide ran successfully. The two scenarios' CSVs matched byte for byte across languages, and the maps were tested in Edge 158.0.4370.61. Chapter 4 records the verification scope for the original model. Also verified on macOS 26 (Apple silicon) with Python 3.14 and the same Maned build: every stage ran, the en and pt-br CSVs matched byte for byte, and both day-7 results above were reproduced exactly.
