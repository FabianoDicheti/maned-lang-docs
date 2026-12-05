# Build your own search map in Maned

You will write a `.mnd` program that starts from an LKP, builds a transition matrix using terrain and hydrography, and exports seven maps. The synthetic terrain and viewer are provided so you can focus on the language and model. [`search.mnd`](../code/search.mnd) is the reference solution, organized into the four sections below.

## 1. Declare the inputs and put the LKP on the grid

After installing the dependencies from the [README](../README.md), run these commands from `tutorial/en`.

```bash
maned-run code/two_cells.mnd
python3 code/scenario.py prepare work/mine --lkp sample-data/lkp.json
cd work/mine
mkdir -p saida
```

Create an empty `search.mnd` in `work/mine`. Type the `mnd::` directives, the `in::` inputs, and the `states` flow from the first block of the [solution](../code/search.mnd). Keep the CSV paths relative to `work/mine`. The `idx` input holds indices 0 through 20. Use `reshape` to create a row and a column vector. Compare each vector with itself to make vectors of ones and use `matmul` to replicate the indices across the grid. Flatten the two grids into 441 × 1 columns in row-major order.

Use `avgpool2d` with a window of 3 and a stride of 3 to turn the 63 × 63 elevation samples into means for the 21 × 21 cells. Convert fixed-point elevations to integer meters by dividing by 10,000. Flatten the river into a row vector and the LKP mask into `seed`. Multiply `seed` by 10,000 so the initial distribution uses eight decimal places. Read the Maned postfix instruction from left to right.

```maned
seed 10000 scalar_mul p0 =
```

Run `maned-run search.mnd`. Check for `lkp_ok : [1] = [1]` and the `[1x441]` shape of `p0`. With the LKP at (6, 4), index 130 contains 100,000,000. All other indices are zero. The chapter on [data and coordinates](01-data.md) explains how to edit the LKP.

## 2. Build the transitions and test the rows

Append the `transitions` flow from the second block. Read each element `P[a,b]` as “if I start in a, what is the chance I end up at b?”. To compare every pair, multiply a coordinate column by a row of ones to put the origin coordinate along each row. Transpose the column and multiply it by a column of ones to put the destination coordinate down each column.

1. **Identify neighbors.** Compute `distance2 = dr² + dc²` with `elemwise_mul` to square each difference. The condition `distance2 1 == neighbor =` allows orthogonal moves only. A squared distance of zero identifies the stay diagonal.
2. **Choose weights.** Use a base weight of 1, plus `max(0, origin_elevation − destination_elevation) / 20 m`, with a maximum downhill bonus of 4. Add +2 for river destinations. Apply the neighbor mask to the total weight. Both bonuses are teaching assumptions.
3. **Allocate probability.** Use `{axis: 1} tensor_sum` to sum attractions by origin. Assign `move × A[a,b] / sum A[a,*]` to each neighbor. Put the remainder on the diagonal so every row sums to 1 even after truncating the divisions.

At `move_q=6250`, the chance of moving is 0.625. This corresponds to the [original model's](03-markov.md) teaching mobility of 0.05 km²/day with eight steps per day and 100 m cells. If a cell's two neighbors have attractions `[1, 3]`, their movement probabilities are 0.1562 and 0.4687 after truncation. Staying gets 0.3751. Run `maned-run search.mnd` again and check for `P : [441x441]` and `rows_ok : [1] = [1]`.

## 3. Chain the steps and generate the map

Type `advance`, `day`, `forecast`, and the seven `out::mapa_d*` declarations from the third block. One step multiplies the row vector by `P`, as in the [two-cell example](03-markov.md). With eight decimal places, `p × P` is too large for a 32-bit integer. Reuse the original project's technique. Split `p = hi × 10000 + lo`, compute `hi P` and `lo P`, and add `hi P + trunc(lo P / 10000)`.

`repeat(8)` builds one day. The `forecast` flow passes each day's output to the next and uses `reshape` to export 21 × 21 grids. Run `maned-run search.mnd` and verify `mass_ok : [1] = [1]` and seven `saida/mapa_d*.csv` files.

## 4. Compare with the published profile and test the weights

Append `reference_rings` and its two output declarations. With 100 m cells, 1.1 km is 11 cells, so the first squared radius is 121. The `radius2` vector repeats this conversion for [Koester's four radii](02-profile.md). Compute the squared distances from the LKP to the cell centers and use `<=` to build a 441 × 4 mask. Multiply by the day-7 distribution and compare the result with the historical shares. This is a diagnostic exercise that uses day 7. The original project used day 2 for calibration, and the synthetic grid limits the interpretation of both comparisons.

From `work/mine`, check the output directly, then return to the tutorial directory to build the HTML using your own source file.

```bash
maned-run search.mnd > build.log
cat saida/lpb_modeled_d7.csv
cd ../..
python3 code/scenario.py build work/mine --source work/mine/search.mnd --lang en
python3 code/scenario.py prepare work/build-no-river --lkp sample-data/lkp.json
python3 code/scenario.py build work/build-no-river --source work/mine/search.mnd --lang en --river-bonus-q 0
```

Open `work/mine/map.html` and `work/build-no-river/map.html` in a browser and compare day 7. With a river bonus, the peak is at (11, 13), at **4.000087%**. With the bonus set to zero, the peak is at (12, 13), at **2.435326%**. The outline highlights the highest-probability cells until they cover at least 50% of the modeled mass for that day. The mass within 1.1 km in the first scenario is `0.5314` in `lpb_modeled_d7.csv`. The `lpb_difference_d7.csv` file holds the modeled probability minus the published target at each radius. Notice that the map still draws the river at a bonus of zero, even though the river mask has no direct effect on transitions.

For a next exercise, add trail attraction using the same technique as for the river. Read `dados/trilha.csv`, set a fixed or adjustable weight, and create a third scenario with the same LKP and mobility. Compare `summary.csv` before and after. The [original model](04-map.md) adds cliff passability, drainage channels, and Bark propagation. Its [Markov chain](03-markov.md) shows how to replace the dense matrix with five grids as the problem grows.
