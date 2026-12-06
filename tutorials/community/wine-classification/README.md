# Wine classification with Maned's ML built-ins

**Authors:** [@TiagoHuf](https://github.com/TiagoHuf), [@venidobler](https://github.com/venidobler), [@utbrunocgp](https://github.com/utbrunocgp), [@GuilhermeViniciusNoll](https://github.com/GuilhermeViniciusNoll)

**Tested with:** Maned 0.4.3 (build `734ec0b`) on Linux x86-64, and on macOS (Apple silicon) with Python 3.14.

Train four classifiers on the UCI Wine dataset with `calc::ml::` built-ins, compare them with
scikit-learn, and see what Maned guarantees along the way:
- integer-only arithmetic;
- the same output with any number of threads;
- a model trained on a Bark worker and proven bit for bit with `--verify`;
- overflow refused before the program runs.

| | |
|---|---|
| 🇺🇸 English | [en/wine-classification-tutorial.md](en/wine-classification-tutorial.md) |
| 🇧🇷 Português (Brasil) | [pt-br/wine-classification-tutorial.pt-BR.md](pt-br/wine-classification-tutorial.pt-BR.md) |

The tutorial is a Jupyter notebook written out as a page. Each `python` block is one cell, in
order, and the plain block under it is the output you should see.

| Model | Maned (integers) | scikit-learn (float) |
|---|---|---|
| Decision tree, depth 4 | 98.1 % | 96.3 % |
| kNN, k = 5 | 94.4 % | 94.4 % |
| Naive Bayes | 100 % | 100 % |
| Logistic regression, cultivar 0 vs rest | 100 %, `verify: PASS` | 100 % |
