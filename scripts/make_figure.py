"""make_figure.py: the summary figure (docs/figure.png, docs/figure.pdf).
  a. cluster sizes (louvain_r0.5) in each environment and in the authors' published run
  b. what each cluster is: composition by Haber et al.'s own cell type labels
  c. agreement between environments, cell by cell (adjusted Rand index of louvain_r0.5)
  d. the authors' image vs the same image with JupyDo (scripts/compare.py results)
Inputs: results/<env>.h5ad (env = 2019, 200402, 210114, 211119), the data folder for
Haber's labels, docs/jupydo-comparison.tsv. Run in one of the images (211119 has all
it needs): python scripts/make_figure.py <data folder>"""
import sys, textwrap
import numpy as np, pandas as pd, anndata as ad
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import adjusted_rand_score

ENVS = [("200402", "authors' image\n200402"), ("210114", "authors' image\n210114"),
        ("211119", "authors' image\n211119 (latest)"), ("2019", "reconstructed\n(authors' 2019 versions)")]
AUTHORS = {"TA": 2361, "EP (early)": 2246, "Stem": 2099, "Goblet": 1804, "EP (stress)": 1479,
           "Enterocyte": 1309, "Paneth": 646, "Enteroendocrine": 268, "Tuft": 245}
TYPES = ["Stem", "TA", "EP", "Enterocyte", "Goblet", "Paneth", "Enteroendocrine", "Tuft"]
COLORS = dict(zip(TYPES, ["#4c72b0", "#64b5cd", "#8172b3", "#dd8452", "#55a868", "#c44e52", "#937860", "#da8bc3"]))
data = sys.argv[1] if len(sys.argv) > 1 else "work/data"

# Haber et al.'s labels: barcode_region_mouse_type (GEO's raw Duodenum/Jejunum swapped)
haber = {}
with open(f"{data}/Haber-et-al_mouse-intestinal-epithelium/GSE92332_Regional_UMIcounts.txt") as f:
    for h in f.readline().split():
        bc, reg, mouse, ct = h.split("_", 3)
        haber[(bc, {"Duodenum": "Jej", "Jejunum": "Duo", "Ileum": "Il"}[reg], mouse.upper())] = ct

obs = {}
for env, _ in ENVS:
    a_ = ad.read_h5ad(f"results/{env}.h5ad", backed="r")
    o = a_.obs.copy(); o[["umap1", "umap2"]] = np.asarray(a_.obsm["X_umap"])
    o["haber"] = [haber.get(k) for k in zip(o.index, o["region"].astype(str), o["donor"].astype(str))]
    obs[env] = o
base = TYPES  # color of a cluster = the Haber type its name starts with
def color(name):
    for t in sorted(TYPES, key=len, reverse=True):
        if str(name).startswith(t) or (t == "EP" and str(name).startswith("EP")):
            return COLORS[t]
    return "#999999"

fig = plt.figure(figsize=(17, 15))
gs = fig.add_gridspec(3, 6, height_ratios=[1, 0.8, 1.15], hspace=0.45, wspace=0.35)

# a. cluster sizes
ax = fig.add_subplot(gs[0, :4])
cols = [("authors", "authors' results\n(published, 2019)")] + ENVS
for x, (env, label) in enumerate(cols):
    sizes = pd.Series(AUTHORS) if env == "authors" else obs[env]["louvain_r0.5"].value_counts()
    bottom = 0
    for name, n in sizes.sort_values(ascending=False).items():
        ax.bar(x, n, bottom=bottom, color=color(name), edgecolor="white", width=0.7)
        if n > 450:
            ax.text(x, bottom + n / 2, f"{name}\n{n}", ha="center", va="center", fontsize=6.5, color="white")
        bottom += n
    ax.text(x, bottom + 150, f"{len(sizes)} clusters", ha="center", fontsize=8)
ax.set_xticks(range(len(cols))); ax.set_xticklabels([l for _, l in cols], fontsize=8)
ax.set_ylabel("cells"); ax.set_ylim(0, 13600)
ax.set_title("a. Clusters (Louvain, resolution 0.5): 12457 cells in every run", loc="left", fontsize=10)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=COLORS[t], label=t) for t in TYPES], fontsize=7, ncol=4, loc="upper center",
          bbox_to_anchor=(0.5, -0.13), frameon=False, title="cluster name: given by the notebook (authors, reconstructed) or the most common Haber et al. label (authors' images, fix 6)", title_fontsize=7)

# c. agreement between environments (the authors' per-cell clusters were never published)
ax = fig.add_subplot(gs[0, 4:])
names = ["authors"] + [e for e, _ in ENVS]
n = len(names); m = np.full((n, n), np.nan)
for i, a in enumerate(names):
    for j, b in enumerate(names):
        if "authors" not in (a, b):
            m[i, j] = adjusted_rand_score(obs[a]["louvain_r0.5"].astype(str), obs[b].loc[obs[a].index, "louvain_r0.5"].astype(str))
ax.imshow(np.zeros((n, n)), cmap="Greys", vmin=0, vmax=10)
im = ax.imshow(np.ma.masked_invalid(m), vmin=0, vmax=1, cmap="viridis")
for i in range(n):
    for j in range(n):
        if np.isnan(m[i, j]):
            ax.text(j, i, "not\npublished", ha="center", va="center", color="#777777", fontsize=6.5)
        else:
            ax.text(j, i, f"{m[i, j]:.2f}", ha="center", va="center", color="white" if m[i, j] < 0.7 else "black", fontsize=9)
short = {"authors": "authors", "200402": "200402", "210114": "210114", "211119": "211119", "2019": "reconstructed"}
ax.set_xticks(range(n)); ax.set_yticks(range(n))
ax.set_xticklabels([short[e] for e in names], fontsize=8); ax.set_yticklabels([short[e] for e in names], fontsize=8)
fig.colorbar(im, ax=ax, fraction=0.046)
ax.set_title("d. Same clusters, cell by cell? (adjusted Rand index)", loc="left", fontsize=10)

# b. composition by Haber's labels (the authors' per-cell clusters were never published)
bax = []
ax = fig.add_subplot(gs[2, 0]); bax.append(ax)
ax.set_facecolor("#eeeeee"); ax.set_xticks([]); ax.set_yticks([])
ax.text(0.5, 0.5, "per-cell clusters\nnot published", ha="center", va="center", color="#777777", fontsize=8, transform=ax.transAxes)
ax.set_title("authors' results (published, 2019)", fontsize=8)
ax.text(-0.3, 1.13, "c. What each cluster is: fraction of its cells per Haber et al. label",
        transform=ax.transAxes, fontsize=10)
for k, (env, label) in enumerate(ENVS, start=1):
    ax = fig.add_subplot(gs[2, k]); bax.append(ax)
    o = obs[env].dropna(subset=["haber"])
    t = pd.crosstab(o["louvain_r0.5"], o["haber"], normalize="index").reindex(columns=TYPES, fill_value=0)
    ax.imshow(t.values, vmin=0, vmax=1, cmap="Greys", aspect="auto")
    ax.set_xticks(range(len(TYPES))); ax.set_xticklabels(TYPES, rotation=90, fontsize=7)
    ax.set_yticks(range(len(t))); ax.set_yticklabels(t.index, fontsize=7)
    ax.set_title(label.replace("\n", " "), fontsize=8)

# b. UMAP of each run; the authors' one is their own figure, from their notebook (cell 49)
ax = fig.add_subplot(gs[1, 0]); ax.axis("off")
ax.imshow(plt.imread("docs/authors_umap_1906.png")[30:465, 15:475], aspect="auto")
ax.set_title("authors' results (published, 2019)\n(their own figure, notebook cell 49)", fontsize=8)
ax.text(-0.05, 1.2, "b. UMAP, cells coloured by cluster", transform=ax.transAxes, fontsize=10)
for k, (env, label) in enumerate(ENVS, start=1):
    ax = fig.add_subplot(gs[1, k])
    o = obs[env]
    ax.scatter(o["umap1"], o["umap2"], s=0.3, c=[color(v) for v in o["louvain_r0.5"].astype(str)], rasterized=True)
    for name, g in o.groupby("louvain_r0.5"):
        ax.text(g["umap1"].median(), g["umap2"].median(), str(name), fontsize=6.5, ha="center", weight="bold")
    ax.set_xticks([]); ax.set_yticks([]); ax.set_title(label.replace("\n", " "), fontsize=8)

# d. JupyDo vs original
fig.canvas.draw()
pos = [a.get_position() for a in bax]
ax = fig.add_axes([pos[0].x0, pos[0].y0 - 0.17, pos[-1].x1 - pos[0].x0, 0.1]); ax.axis("off")
xs = [(p_.x0 - pos[0].x0) / (pos[-1].x1 - pos[0].x0) for p_ in pos]
d = pd.read_csv("docs/jupydo-comparison.tsv", sep="\t", dtype=str)
ax.text(-0.02, 1.0, "e. Each image without vs with JupyDo (same notebook, same machine)", fontsize=10, va="bottom", transform=ax.transAxes)
ax.text(xs[0], 0.85, "authors' results", fontsize=9, weight="bold", transform=ax.transAxes)
ax.text(xs[0], 0.72, "no image", fontsize=7.5, va="top", transform=ax.transAxes, color="#777777")
for k, (_, r) in enumerate(d.iterrows(), start=1):
    x = xs[k]
    ax.text(x, 0.85, short[r["env"]] if r["env"] in short else r["env"], fontsize=9, weight="bold", transform=ax.transAxes)
    ax.text(x, 0.72, textwrap.fill(r["result"], 30), fontsize=7.5, va="top", transform=ax.transAxes)
fig.savefig("docs/figure.png", dpi=200, bbox_inches="tight")
fig.savefig("docs/figure.pdf", bbox_inches="tight")
print("docs/figure.png, docs/figure.pdf")
