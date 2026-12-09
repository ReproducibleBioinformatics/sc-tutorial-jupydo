# Applies the fixes, one by one, to a copy of the authors' notebook; each fix is marked
# in the cell with a "# FIX <n>" comment and listed in LOG.md.
# The fixes each image needs (tags of leanderd/single-cell-analysis):
#   200402  (2020-04-10): fixes 5, 6, 7, 8
#   210114  (2021-01-14): fixes 3-8
#   211119  (2021-11-19, = latest): fixes 3-7
# Usage (from the repository folder): python3 scripts/patch.py 200402|210114|211119
#   reads notebooks/original_1906.ipynb, writes notebooks/patched_<tag>.ipynb
import json, sys
image = sys.argv[1]
assert image in ("200402", "210114", "211119"), "usage: patch.py 200402|210114|211119"
out = f"notebooks/patched_{image}.ipynb"
nb = json.load(open("notebooks/original_1906.ipynb"))
code = [c for c in nb["cells"] if c["cell_type"] == "code"]
def edit(i, old, new, n):
    s = "".join(code[i]["source"])
    assert old in s, (n, i, old[:60])
    s = s.replace(old, new, 1)
    code[i]["source"] = s
    code[i]["outputs"] = []
if image in ("211119", "210114"):
    # FIX 3: the first sample's gene names made unique, as the loop does for the others
    edit(4, "adata.var = genes\n", "adata.var = genes\nadata.var_names_make_unique()  # FIX 3: as for the other samples (issues #50, #57, #67, #82)\n", 3)
    # FIX 4: scran's computeSumFactors now needs a SingleCellExperiment (authors' fix in issue #60)
    edit(18, "size_factors = computeSumFactors(data_mat, clusters=input_groups, min.mean=0.1)",
         "size_factors = sizeFactors(computeSumFactors(SingleCellExperiment(list(counts=data_mat)), clusters=input_groups, min.mean=0.1))  # FIX 4: issue #60", 4)
# FIX 5: the 64-colour palettes are not in these scanpy versions (102 colours instead)
for i in (33, 69): edit(i, "palettes.default_64", "palettes.default_102", 5)
for i in (51, 51, 62): edit(i, "palettes.godsnot_64", "palettes.godsnot_102", 5)  # cell 51 has it twice
# FIX 6: the clustering gives a different number of clusters than the authors' (LOG.md):
# plot only the clusters that exist, and name each cluster after Haber et al.'s labels
edit(35, "groups=['6', '7', '8'], fontsize=12)",
     "groups=[g for g in ['6', '7', '8'] if g in adata.obs['louvain_r0.5'].cat.categories], fontsize=12)  # FIX 6", 6)
edit(47, "adata.rename_categories('louvain_r0.5', ['TA', 'EP (early)', 'Stem', 'Goblet', 'EP (stress)', 'Enterocyte', 'Paneth', 'Enteroendocrine', 'Tuft'])",
"""# FIX 6: this run does not find the authors' 9 clusters (see LOG.md), so their names
# cannot be given as a fixed list. Each cluster is named after the most common cell type
# Haber et al. gave its cells (column names of GSE92332_Regional_UMIcounts.txt:
# barcode_region_mouse_type); a second cluster with the same type gets a number.
# In GEO's raw files Duodenum and Jejunum are swapped with respect to that file (the
# barcodes show it), hence the region mapping below.
haber = {}
with open('../data/Haber-et-al_mouse-intestinal-epithelium/GSE92332_Regional_UMIcounts.txt') as f:
    for h in f.readline().split():
        bc, reg, mouse, ct = h.split('_', 3)
        haber[(bc, {'Duodenum': 'Jej', 'Jejunum': 'Duo', 'Ileum': 'Il'}[reg], mouse.upper())] = ct
haber_label = pd.Series([haber.get(k) for k in zip(adata.obs_names, adata.obs['region'], adata.obs['donor'])], index=adata.obs_names)
frac = pd.crosstab(adata.obs['louvain_r0.5'], haber_label, normalize='index')
best, top = frac.idxmax(axis=1), frac.max(axis=1)
names = {}
for ct in best.unique():
    for k, c in enumerate(top[best == ct].sort_values(ascending=False).index):
        names[c] = ct if k == 0 else ct + ' ' + str(k + 1)
print(pd.DataFrame({'name': pd.Series(names), 'fraction of cells': top.round(2)}))
adata.rename_categories('louvain_r0.5', [names[c] for c in adata.obs['louvain_r0.5'].cat.categories])""", 6)
# FIX 7: the histogram of cell 97 is coloured by the dominant cluster of each pseudotime
# bin, computed with cut() on bins of width 0.5, but ggplot chose its own bins
# (binwidth): the two counts agree only by chance (they did on the authors' data). ggplot
# is given the same bins as cut(), as the cell's own comment says ("Bin clusters in same
# way as pseudotime")
edit(97, "binwidth=bin_width, fill=I(cmap[dominant_clusters])",
     "breaks=seq(-bin_width/2, max_bin, bin_width), fill=I(cmap[dominant_clusters])", 7)
edit(97, "#Plot meta-stable states\n",
     "#Plot meta-stable states\n# FIX 7: ggplot gets the same bins as cut() above (with binwidth it chose its own)\n", 7)
if image in ("200402", "210114"):
    # FIX 8: scanpy 1.4.6's and 1.6.1's rank_genes_groups_violin fails with a dense adata.raw
    # ("Data must be 1-dimensional": a raw column comes as an n x 1 matrix). Only for
    # these two plots, raw is a sparse copy of itself (same values), restored right after
    for i, var in ((54, "entero_clusts"), (65, "entero_mat_clusts")):
        edit(i, "\nfor clust in %s:" % var,
             "\nraw_dense = adata.raw.to_adata()  # FIX 8: scanpy 1.4.6 needs a sparse raw here\n"
             "adata.raw = sc.AnnData(sp.sparse.csr_matrix(raw_dense.X), obs=adata.obs[[]], var=raw_dense.var)\n"
             "for clust in %s:" % var, 8)
        code[i]["source"] += "\nadata.raw = raw_dense  # FIX 8: the original raw back"
for c in nb["cells"]:
    if c["cell_type"] == "code": c["outputs"] = []; c["execution_count"] = None
json.dump(nb, open(out, "w"), indent=1)
print("patched notebook written:", out)
