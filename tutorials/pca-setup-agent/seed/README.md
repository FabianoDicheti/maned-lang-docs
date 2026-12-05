# seed/ — example images for the quick path

`export_examples.mnd` turns the 11 images stored in the PCA tutorial into PNG files, so a person
with no images of their own still gets the 3D plot. The `/setup` skill (step 5b) copies it into
the person's project, runs it, and points the page's `EXAMPLES` list at the files.

| what | where |
|---|---|
| source | `check/expected.dqt` of the PCA tutorial, tensors `img0`..`img10`: `[128,128]`, gray, 0..255 |
| output | `web/examples/img0.png` .. `img10.png`, 8-bit grayscale PNG, 128 × 128 |
| exactness | read back with `in::x = image(...)`, every pixel equals the stored tensor (max difference 0) |

## Provenance

These are the gray, 128 × 128 pixels of the eleven example images the tutorial page was
produced from (`img0` is the duck). The original photos are not published; their pixels are,
in `check/expected.dqt`, because `check/check.sh` runs on them. Since the page converts to gray
and resizes to 128 × 128, and these already are both, loading them gives the numbers on the
tutorial page closely (PC1 about 91–92 %).

## How it is written

Each `out::imgN` names the `in::imgN` it came from: writing an input back out is Maned's
format-conversion idiom (spec §12), so no pixel passes through an operation. The one flow a
script must have only computes the batch's pixel range, so a run prints `minmax : [2] = [0, 255]`
and the eleven `out::` lines instead of every pixel.
