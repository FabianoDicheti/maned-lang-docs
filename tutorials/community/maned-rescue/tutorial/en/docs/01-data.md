# 1. Define the problem and prepare the layers

The LKP is the last position supported by available information. In this exercise it doubles as the Initial Planning Point (IPP), the reference for measuring distances. The application takes that point, elevation, hydrography, trails, and movement parameters. It returns seven probability grids and a map where you can select a day, view elevation, and identify priority cells.

## Define the study area and states

The study area is a synthetic 2,100 × 2,100 m square. Use a local Cartesian coordinate system in meters with its origin at the southwest corner and no EPSG code. The x-axis increases eastward and the y-axis northward. The grid has 21 rows and 21 columns. Zero-based grid indices start at the northwest corner. Each cell is 100 m wide and covers 0.01 km². The center of cell `(i,j)` is at `x = (j + 0.5) × 100` and `y = (20.5 − i) × 100` meters. The LKP (6, 4) is at (450, 1,450) m. Elevation is in meters with horizontal sample spacing of 100/3 m and a 3 × 3 window of samples per cell.

## Generate the layers

Run the following command from `tutorial/en` with Maned on PATH.

```bash
python3 code/scenario.py prepare work/base --lkp sample-data/lkp.json
```

[`prepare`](../code/scenario.py) calls [`sintetico.mnd`](../../../sintetico.mnd) from the scenario directory. Open the `relevo_fino` and `mascaras` flows to see how they build the layers from row and column indices, comparisons, matrix multiplication, and element-wise operations.

| File in `work/base/dados/` | Construction and use |
| --- | --- |
| `altitude_fina.csv` | 63 × 63 samples, in meters. The formula combines a south-sloping valley, a hill near (5, 4), and a western plateau with a steep edge. |
| `rio.csv`, `agua.csv` | 21 × 21 masks. Column 13 represents the valley's river. The two masks are identical in the synthetic example. |
| `trilha.csv`, `estrada.csv` | 21 × 21 masks. The trail runs down column 4 from row 6 to row 17 and then turns east along row 17 to column 12. The road layer contains zeros. |
| `lkp.csv` | 21 × 21 mask. After running the generator, `prepare` writes a single 1 at the JSON position. All other cells are zero. |
| `celula.csv` | One value of 100 m used to calculate slope, distances, and area. |

Input CSVs are headerless and use decimal points. The generator invents all coordinates, features, and elevations. You can reproduce the exercise without APIs or incident records.

## How the original project prepares a geographic point

The [real-data pipeline](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/real/README.md) starts from latitude, longitude, and a radius in kilometers. The `grade` flow in [`real/grade.mnd`](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/real/grade.mnd) sets the cell size to `2 × radius / 21`, converts the spacing to degrees, and adjusts longitude using an approximation of the cosine of latitude. [`baixa.py`](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/real/baixa.py) retrieves SRTM 30 m elevation through Open Topo Data and hydrography, trails, and roads from OpenStreetMap through Overpass. [`importa_relevo.mnd`](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/real/importa_relevo.mnd) builds the elevation grid. The `camadas` flow in [`rasteriza.mnd`](https://github.com/gaatsu/maned-rescue/blob/4b2a84e9efe812a06764192f7ed8e948aeb007f7/real/rasteriza.mnd) turns nodes into masks and builds the fractional water layer. Both workflows converge on the same input format for [`resgate.mnd`](../../../resgate.mnd). The exercise uses the local generator for this data preparation step.

Next chapter · [Behavior and terrain](02-profile.md)
