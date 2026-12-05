# 3. Build and propagate the Markov chain

## Compute two cells by hand

Take two neighboring cells, A and B, with the LKP in A. Use the following probabilities to practice matrix multiplication. The row is the origin and the column is the destination.

```text
              to A    to B
    from A    0.75    0.25
    from B    0.50    0.50

p₀ = [1, 0]
p₁ = p₀ P = [1 × 0.75 + 0 × 0.50, 1 × 0.25 + 0 × 0.50]
           = [0.75, 0.25]
p₂ = p₁ P = [0.75 × 0.75 + 0.25 × 0.50, 0.75 × 0.25 + 0.25 × 0.50]
           = [0.6875, 0.3125]
```

The `propagate` flow in [`two_cells.mnd`](../code/two_cells.mnd) implements these two multiplications. Fixed-point values have four decimal places, so the code uses `7500` for 0.75 and divides the product by 10,000 with `elemwise_div`. From `tutorial/en`, run `maned-run code/two_cells.mnd` and check for `[7500, 2500]` and `[6875, 3125]`.

## Apply the same calculation to the grid

1. **Initialize.** In [`resgate.mnd`](../../../resgate.mnd), `pesos` converts the LKP mask to `p0`. A single cell starts with probability 1. In row-major order, `(i,j)` maps to index `21i+j`, so the LKP (6, 4) has index 130.
2. **Allocate the chance of moving.** The movement budget per step is `m = min(1, mobility / (8 × cell_size_km²))`, where `cell_size_km²` is the square of the cell size in kilometers. At 0.05 km²/day with a cell size of 0.1 km, `m = 0.625`. `fatia` allocates `m × A / sum(A)` to east, west, south, and north neighbors. At the edge, directions outside the grid get zero. If total attraction is zero, all mass stays in the cell. In all cases, `W0 = 1 − (We + Ww + Ws + Wn)` retains the fixed-point rounding remainder.
3. **Check the matrix.** `confere` rebuilds the 441 × 441 matrix `P`. Each origin has up to five destinations, including itself. `P_estocastica` checks the row sums, and `P_ok` uses a test vector to compare `pP` with the five-grid implementation.
4. **Propagate without storing the dense matrix.** `espalha` multiplies the current grid element by element by each of the five transition grids. `desloca` constructs `S[i,j] = 1` when `j = i + 1`. For an eastward move, for example, `(p ∘ We) S` shifts mass one column to the right. Use `S` and its transpose for all four shifts and sum the results with `p ∘ W0`. This implements `p_{t+1} = p_t P`.
5. **Export one map per day.** `dia` repeats `passo` eight times. The `dia1` through `dia7` flows chain their outputs in the Bark VM. One step represents 1/8 of a simulated day, with either a stay or a move to one orthogonally adjacent cell. The day `d` map represents the distribution after `8d` steps.

The integer model uses four decimal places for weights and eight for mass (`100000000` stands for 1). `passo` splits mass into high and low parts to avoid 32-bit integer overflow and truncates the fractional part at each step. `massa_ok` permits a loss of up to `441 × 56 × 10⁻⁸` at the end of day 7. In `resumo`, multiplying a 7 × 441 matrix by a 441 × 4 radial mask sums the probability within each Koester radius for each day.

Next chapter · [Generate and interpret the map](04-map.md)
