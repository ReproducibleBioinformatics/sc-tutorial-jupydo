"""A Python older than 3.8 is never a kernel in JupyDo's automatic build ("too old").
Here it becomes one IF it has its own ipykernel: the same kernel spec and the same
start test as the builder's register-kernels.py (whose functions are used), and its
entry in /opt/jupydo/kernels.json is updated. JupyDo's additions inside the kernel
(e.g. the cell log) may not work on such an old Python; the kernel itself does.
Usage: old-python-kernels.py <register-kernels.py>"""
import importlib.util, json, subprocess, sys
spec = importlib.util.spec_from_file_location("register_kernels", sys.argv[1])
rk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rk)
results = json.load(open(rk.RESULT))
for r in results:
    if r["ok"] or r["language"] != "python" or "is too old" not in (r["error"] or ""):
        continue
    path = r["interpreter"]
    if subprocess.run([path, "-c", "import ipykernel"], capture_output=True).returncode != 0:
        print("[old Python] {}: no ipykernel of its own, not a kernel".format(r["display_name"]))
        continue
    name = "py-" + rk.slug(path)
    rk.write_spec(name, {"argv": [path, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
                         "display_name": r["display_name"], "language": "python",
                         "metadata": {"jupydo": {"interpreter": path, "how": "its own ipykernel (Python < 3.8)"}}})
    error = rk.test_kernel(name, "python")
    if error:
        rk.shutil.rmtree(rk.os.path.join(rk.KERNELS_DIR, name), ignore_errors=True)
        print("[old Python] {}: NOT a kernel: {}".format(r["display_name"], error))
        continue
    r.update(kernel=name, ok=True, error=None)
    print("[old Python] {} -> kernel (its own ipykernel)".format(r["display_name"]))
# as the builder does after registering: a kernel spec the image already had for one of
# these Pythons is a duplicate and is removed (the others get the full path of their Python)
rk.fix_image_kernels(results)
json.dump(results, open(rk.RESULT, "w"), indent=1)
