# The Luecken & Theis single-cell tutorial, reproduced in JupyDo

The case study of [Luecken & Theis (2019)](https://doi.org/10.15252/msb.20188746),
"Current best practices in single-cell RNA-seq analysis: a tutorial"
([theislab/single-cell-tutorial](https://github.com/theislab/single-cell-tutorial)), run
today in the authors' own Docker images, with every problem met and its fix, and the same
images ready for [JupyDo](https://github.com/Vehx35/JupyDo).

In short:

- the notebook does not run as published in any of the authors' three images: 8 fixes are
  needed (data download, data location, library changes, a latent plotting bug);
- the published results were produced in the first author's own environment with a
  development version of scanpy that was never put in an image: in every image Louvain
  finds 8 clusters instead of 9 (the distinct cell types are the same; the stem/progenitor
  continuum is split differently);
- the authors' images are on Debian 10/11, which JupyDo does not build: JupyDo is added
  by hand (`docker/`), and it does not change the results;
- a fourth image rebuilds the environment that produced the published results from the
  versions the notebook prints: there the authors' notebook runs unchanged and finds the
  published 9 clusters (within 1% of the cells).

Details: [docs/reproduction-log.md](docs/reproduction-log.md).

## Run it in JupyDo

1. In the spawn form, "Custom Image": one of
   `ghcr.io/reproduciblebioinformatics/sc-tutorial-jupydo:200402`, `:210114` or `:211119`
   (the authors' tags; `211119` is their `latest`), or `:2019` (the rebuilt 2019
   environment), and tick **"Use the image as it is"**.
2. In a terminal:

   ```bash
   git clone https://github.com/ReproducibleBioinformatics/sc-tutorial-jupydo.git
   cd sc-tutorial-jupydo
   scripts/download_data.sh
   scripts/run_notebook.sh
   ```

   `run_notebook.sh` runs the notebook of the image it is in, from the first cell to the
   last (35-50 min), and writes the executed notebook and its final data to `results/`.
   To go through it cell by cell instead, open `notebooks/patched_<tag>.ipynb` in
   JupyterLab after the same steps (`work/` holds the data).

## Run it without JupyDo

The same scripts work in the authors' images directly, e.g.:

```bash
docker run --rm -it -v $PWD:/repo -w /repo leanderd/single-cell-analysis@sha256:b8bcb2b2927ff2559971af85f3d7d4ba642195a355c8943bb72d126367689769 \
  bash -c "scripts/download_data.sh && scripts/run_notebook.sh"
```

Two runs can be compared (cell outputs, cluster of every cell, embeddings, expression):
`python scripts/compare.py <run A> <run B>` (names of `results/`).

## Contents

| Path | What |
|---|---|
| `notebooks/original_1906.ipynb` | the authors' notebook, as published (commit `12a86e1`) |
| `notebooks/patched_<tag>.ipynb` | the same with the fixes that image needs (`scripts/patch.py` makes them) |
| `docker-2019/` | the environment of the published run (June 2019), rebuilt |
| `docs/figure.png` | the summary figure (`scripts/make_figure.py`) |
| `docker/Dockerfile.jupydo` | adds JupyDo to an image JupyDo does not build: [docs/add-jupydo-to-your-image.md](docs/add-jupydo-to-your-image.md) |
| `.github/workflows/build.yml` | builds the four images with JupyDo and publishes them on ghcr.io |
| `images.txt` | the authors' images, pinned by digest |
| `scripts/` | data download (with checksums), run, comparison |
| `docs/reproduction-log.md` | every problem and fix, the comparisons |

## Credits

Tutorial and images: M. D. Luecken, F. J. Theis and co-authors (Mol Syst Biol 15:e8746,
2019). Data: Haber et al., Nature 551:333-339 (2017), GEO GSE92332.

The first, independent reproduction was done by Filippo Dalla Volta ([@Sourdv](https://github.com/Sourdv), [Sourdv/sc-tutorial](https://github.com/Sourdv/sc-tutorial)):
it found the same 8 clusters and the first fixes, and was the starting point of this work.
