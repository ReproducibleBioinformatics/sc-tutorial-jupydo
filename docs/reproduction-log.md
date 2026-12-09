# Reproduction log

Every problem met while running the case study of Luecken & Theis (2019) in the authors'
own Docker images, in the order it was met, with its fix. Each fix is marked in the
notebook with a `# FIX <n>` comment (`scripts/patch.py` applies them to the authors'
notebook).

- Tutorial: [theislab/single-cell-tutorial](https://github.com/theislab/single-cell-tutorial),
  commit `12a86e1`, `latest_notebook/Case-study_Mouse-intestinal-epithelium_1906.ipynb`
  (119 code cells)
- Images: the three tags of `leanderd/single-cell-analysis` (`images.txt`); `latest` is
  the same image as `211119`
- Data: GEO GSE92332 (Haber et al. 2018)
- Machine: amd64 workstation (Intel Core Ultra 7 155H, 22 threads, 62 GB), Docker,
  December 2026

## The images

| Tag | Built | System | Python | scanpy | anndata | R |
|---|---|---|---|---|---|---|
| `200402` | 2020-04-10 | Debian 10 | 3.7.7 | 1.4.6 | 0.7.1 | 3.6.3 |
| `210114` | 2021-01-14 | Debian 10 | 3.8.6 | 1.6.1 | 0.7.5 | 4.0.3 |
| `211119` (`latest`) | 2021-11-29 | Debian 11 | 3.8 | 1.8.2 | 0.7.8 | 4.1.2 |

The tutorial's README says to use the image without a tag, so today one gets `211119`.

## Problems and fixes

| # | Problem | Images | Fix |
|---|---|---|---|
| 1 | Data download: the README's `wget ftp://...` hangs (FTP blocked on many networks) | all | the same files over HTTPS (`scripts/download_data.sh`) |
| 2 | README and notebook disagree on where the data goes: README next to the notebook, notebook in `../data/Haber-et-al_mouse-intestinal-epithelium/` | all | the data where the notebook reads it |
| 3 | Cell 5: `ValueError: cannot reindex from a duplicate axis`: the first sample's gene names are not made unique (the loop does it for the others); newer anndata refuses the concatenation. Issues #50, #57, #67, #82 (in #57 the authors advise their container, where it fails all the same) | 210114, 211119 | `adata.var_names_make_unique()` for the first sample |
| 4 | Cell 18 (R): scran's `computeSumFactors` no longer takes a matrix. The error is printed but does not stop the notebook; cell 20 fails with `NameError: size_factors`. Issues #60, #63, #66; the authors in #60: "you seem to be the victim of an updated docker container with a notebook that hasn't been updated yet" | 210114, 211119 | the authors' own fix from #60 (a `SingleCellExperiment`) |
| 5 | `AttributeError: ... no attribute 'default_64'` (and `godsnot_64`; cells 33, 51, 62, 69): not in any of the three images' scanpy | all | `default_102`, `godsnot_102` |
| 6 | Louvain finds 8 clusters, not the authors' 9 (cell 32), so cell 35 (`no field of name 8`), the renaming of cell 47 and every cell using the cluster names fail | all | cell 35 plots the clusters that exist; each cluster is named after the most common label Haber et al. gave its cells (see below) |
| 7 | Cell 97 (R): `Aesthetics must be either length 1 or the same as the data`: the histogram over pseudotime is coloured by bins computed with `cut()`, but ggplot picks its own bins; they agreed by chance on the authors' data | all | ggplot gets the same bins as `cut()`, as the cell's comment says |
| 8 | Cells 54, 65: `rank_genes_groups_violin` fails with a dense `adata.raw` (a column comes as an n x 1 matrix; reproduced on a toy dataset) | 200402, 210114 | only for these two plots, raw is a sparse copy of itself, restored right after |

With these fixes the notebook runs from the first cell to the last with no error in all
three images (nbconvert without `--allow-errors`).

## Why 8 clusters: the published results do not come from any of the images

The notebook's saved outputs were produced in June 2019 (commit `033b01b`) in the first
author's own conda environment, with a development version of scanpy
(`scanpy==1.4.3+80.g740c557`, from a git checkout, `/home/icb/malte.luecken/new_scanpy/`),
anndata 0.6.22rc1, Python 3.6. That version was never put in a Docker image. In December
2020 (commits `0dbe8df`, `7b5b3d7`, "fix bug") a few cells were run again and their
outputs replaced: the version line now says scanpy 1.4.6, the number of highly variable
genes changed from 4000 to 3999, while the clusters (2361, 2246, 2099, ...) are still
those of 2019. The conda file of the repository (`sc_tutorial_environment.yml`) pins no
versions.

The cells are the same in every run: 12457 after quality control, as for the authors.
Compared cell by cell with Haber et al.'s own labels (the column names of
`GSE92332_Regional_UMIcounts.txt`), the distinct cell types come out clean in every image
(Goblet, Enterocyte, Paneth, Enteroendocrine, Tuft, 76-100% of a cluster), with nearly the
authors' sizes; only the Stem / TA / EP continuum is split in 3 clusters instead of the
authors' 4.

| Cluster (r0.5) | Authors (2019) | 200402 | 210114 | 211119 |
|---|---|---|---|---|
| sizes | 2361, 2246, 2099, 1804, 1479, 1309, 646, 268, 245 | 3359, 2840, 2007, 1801, 1223, 690, 280, 257 | 3359, 2840, 2007, 1801, 1223, 690, 280, 257 | 4684, 2660, 1776, 1360, 749, 684, 287, 257 |

200402 and 210114 give the same partition; 211119 another one.

Side finding: in GEO's raw files the Duodenum and Jejunum samples are swapped with respect
to Haber et al.'s processed file (the barcodes of `GSM2836573_Regional_Duo_M1` are those of
`Jejunum_m1`, etc.; Ileum matches). It changes only the region labels in the tutorial.

## JupyDo added to the images changes nothing

JupyDo's automatic build does not support Debian 10/11, so JupyDo is added by hand
(`docker/Dockerfile.jupydo`; the system packages come from snapshot.debian.org at the
image's build date, and none of the image's packages is updated). The notebook was run in
each image and in the same image with JupyDo (started through JupyDo's entrypoint, as a
personal user), and the two runs compared with `scripts/compare.py`:

| Image | Result |
|---|---|
| 211119 | identical: 119/119 cell outputs; the final AnnData (12457 cells x 12818 genes): every cluster label, score, PCA, tSNE, UMAP, diffusion map, X, difference 0 |
| 200402 | identical except the tSNE and the cell-cycle scores (max 3e-7); two runs of the authors' image WITHOUT JupyDo differ in exactly the same way (multithreaded MulticoreTSNE, float rounding): the image's own run-to-run variation |
| 210114 | identical except the tSNE and the cell-cycle scores (max 3e-7) and one empty line in the log of cell 16; two runs of the authors' image without JupyDo differ in the same way (tSNE, scores 2.8e-7) |
| 2019 (rebuilt) | identical except the tSNE (multithreaded) and the cell-cycle scores (1e-15) |

## A fourth image: the 2019 environment

`docker-2019/` rebuilds the environment of the published run from the versions the
notebook of June 2019 prints: scanpy at commit `740c557` (`1.4.3+80.g740c557d`), anndata
0.6.22rc1, umap 0.3.9, numpy 1.16.2, scipy 1.3.0, pandas 0.24.1, scikit-learn 0.20.2,
statsmodels 0.10.0rc2, python-igraph 0.7.1, louvain 0.6.1, Python 3.6; every other Python
package as on PyPI on 2019-06-25 (`requirements-2019.lock`); R 3.6.0 and Bioconductor 3.9
(the R versions were never recorded; Bioconductor serves only the last version of a
release, so CRAN as of its last day, 2019-10-29); Debian 9 from archive.debian.org.

In it the authors' notebook runs **unchanged, with no error**, and finds the published
**9 clusters**:

| Cluster | Published (2019) | Rebuilt 2019 environment |
|---|---|---|
| TA | 2361 | 2478 |
| EP (early) | 2246 | 2308 |
| Stem | 2099 | 2110 |
| Goblet | 1804 | 1809 |
| EP (stress) | 1479 | 1382 |
| Enterocyte | 1309 | 1216 |
| Paneth | 646 | 641 |
| Enteroendocrine | 268 | 268 |
| Tuft | 245 | 245 |

The remaining differences (at most 117 cells, under 1%) are in the stem/progenitor
continuum; the notebook's own warning about randomized PCA "not exactly reproducible across
different computational platforms" (cell 16) and the unrecorded R versions are the likely
causes. Problems met building it: python-igraph 0.7.1 and louvain 0.6.1 download their C
core from a site that no longer exists (igraph 0.7.1 from Debian 9 instead); `uv` no
longer supports Python 3.6 (pypi-timemachine instead); Debian 9's archive signing keys have
expired; R built without X11 needs `bitmapType = "cairo"` for the notebook's plots.

## Agreement between environments

Cell by cell, the clusters of different environments agree only partly (adjusted Rand
index of `louvain_r0.5`): 200402 and 210114 give identical clusters (1.00); 211119 vs them
0.71; the rebuilt 2019 environment vs the images 0.52-0.58. The distinct cell types are the
same everywhere (`docs/figure.png`, panel b); the stem/progenitor continuum is split
differently.

![Summary figure](figure.png)
