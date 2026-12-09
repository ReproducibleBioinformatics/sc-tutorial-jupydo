# Adding JupyDo to an image JupyDo does not build

JupyDo turns most Ubuntu/Debian images into a JupyterLab environment by itself. Some it
refuses: too old a distribution (e.g. Debian 10 or 11), for which it has no offline
package bundle. Such an image can still be used, with JupyDo added once by hand:

1. Copy `docker/` of this repository (`Dockerfile.jupydo`, `install-apt.sh`,
   `old-python-kernels.py`).
2. Build it with your image, pinned by digest:

   ```bash
   cd docker
   docker build -f Dockerfile.jupydo --build-arg BASE_IMAGE=yourname/yourimage@sha256:... -t yourname/yourimage-jupydo .
   ```

   The build stops if the result is not a working JupyDo environment (`jupydo-check`).
3. Push the result to a registry, and in JupyDo's spawn form put it in "Custom Image" and
   tick **"Use the image as it is"**: JupyDo starts it without building it again.

## What the file does to your image

`BASE_IMAGE` is the only setting. The sections below it are JupyDo's, the same steps as
the JupyDo builder's own Dockerfile (its scripts at a pinned commit, its bundles from
Zenodo verified by checksum), except that the system packages come from the distribution
instead of an offline bundle. Each section says in the file what it adds and touches:

| Section | Adds | Touches in your image |
|---|---|---|
| A. Download | (a separate stage) | nothing |
| 0. What the image has | `/opt/jupydo/found.txt` (its Pythons and Rs) | nothing |
| 1. System packages | compilers, libraries, sudo, gosu (the builder's list); on Debian from snapshot.debian.org as it was the day the image was built | packages the new ones need in a newer version are updated (listed in the log and in `/opt/jupydo/apt-upgrades-online.txt`; none removed); `/etc/apt` is not changed |
| 2. JupyDo's Python | `/opt/python4Jup` (JupyterLab, JupyterHub single-user server) | nothing: not on the PATH, not a kernel |
| 3. Kernels | every Python and R of the image as a Jupyter kernel, test-started; ipykernel for Pythons without it, in a folder of its own, after the Python's own packages | a kernel spec of the image that starts a bare `python` gets that Python's full path |
| 4. Runtime | user `jovyan`, the entrypoint (personal account with sudo), `jupydo-check`, `jupydo-selftest` | the image's ENTRYPOINT and CMD |

Differences from JupyDo's automatic build: no optional modules (RStudio, desktop, VS Code,
IGV, Apptainer); an R without IRkernel does not become a kernel; a Python older than 3.8
becomes a kernel if it has its own ipykernel (the automatic build never makes it one).

## Does it change the results?

For the three images of this tutorial: no. The same notebook gives the same results in the
authors' image and in the image with JupyDo (`docs/reproduction-log.md`). With the
packages from the day the image was built, apt did not update any package of the images.
