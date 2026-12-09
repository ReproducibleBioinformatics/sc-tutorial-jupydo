"""compare.py <run A> <run B>: are two runs of the notebook identical?
 - the text output of every cell (timings, dates, warnings and memory addresses left out):
   results/<run>.ipynb
 - the final AnnData saved by the notebook, results/<run>.h5ad: every obs column (cluster
   labels per cell, scores), every obsm (PCA, tSNE, UMAP, ...) and X
Usage (from the repository folder, in one of the authors' images): python scripts/compare.py A B"""
import json, re, sys
import numpy as np, anndata as ad
a, b = sys.argv[1:3]
def texts(run):
    cells = [c for c in json.load(open(f"results/{run}.ipynb"))["cells"] if c["cell_type"] == "code"]
    out = []
    for c in cells:
        t = "\n".join("".join(o.get("text", "")) or "".join(o.get("data", {}).get("text/plain", ""))
                      for o in c.get("outputs", []) if o.get("name") != "stderr")
        t = re.sub(r"\(0:\d\d:\d\d\)|0x[0-9a-f]+|\d{4}-\d\d-\d\d[ T][\d:.]+", "", t)
        out.append(t)
    return out
ta, tb = texts(a), texts(b)
diff = [i for i, (x, y) in enumerate(zip(ta, tb)) if x != y]
print(f"cells: {len(ta)} / {len(tb)}; text outputs different in {len(diff)} cells: {diff}")
for i in diff[:5]:
    print(f"--- cell {i}\nA: {ta[i][:300]}\nB: {tb[i][:300]}")
A, B = ad.read_h5ad(f"results/{a}.h5ad"), ad.read_h5ad(f"results/{b}.h5ad")
print("shape:", A.shape, B.shape, "same cells:", list(A.obs_names) == list(B.obs_names))
for col in A.obs.columns:
    x, y = A.obs[col], B.obs.get(col)
    if y is None: print(f"obs {col}: missing in B"); continue
    if x.dtype.kind in "fi":
        d = np.nanmax(np.abs(x.values.astype(float) - y.values.astype(float)))
        print(f"obs {col}: max difference {d:.3g}")
    else:
        n = int((x.astype(str).values != y.astype(str).values).sum())
        print(f"obs {col}: {n} cells with a different value")
for k in A.obsm.keys():
    print(f"obsm {k}: max difference {np.nanmax(np.abs(np.asarray(A.obsm[k]) - np.asarray(B.obsm[k]))):.3g}")
X = lambda m: m.toarray() if hasattr(m, "toarray") else np.asarray(m)
print(f"X: max difference {np.max(np.abs(X(A.X) - X(B.X))):.3g}")
