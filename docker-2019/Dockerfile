# The environment that produced the tutorial's published results (June 2019), rebuilt as
# far as it can be known today. The authors' notebook of commit 033b01b (2019-06-25)
# prints its Python versions: scanpy==1.4.3+80.g740c557 (a development version, from a
# git checkout) anndata==0.6.22rc1 umap==0.3.9 numpy==1.16.2 scipy==1.3.0 pandas==0.24.1
# scikit-learn==0.20.2 statsmodels==0.10.0rc2 python-igraph==0.7.1 louvain==0.6.1, on
# Python 3.6 (a conda environment). Everything else was never recorded:
#   - other Python packages: the newest on PyPI on 2019-06-25 (requirements-2019.lock,
#     made by make-lock-2019.sh)
#   - R and its packages: R 3.6.0 and Bioconductor 3.9, the current ones in June 2019.
#     Bioconductor serves only the LAST version of each package of a release (3.9 ended on
#     2019-10-29; between June and October a release only gets bug fixes), and those need
#     CRAN packages of that time: CRAN as of 2019-10-29 (Posit Package Manager's snapshot)
#   - system: Debian 9 (python:3.6.8-stretch, 2019); its packages from archive.debian.org,
#     whose signing keys have expired (hence [trusted=yes])
FROM python:3.6.8-stretch@sha256:c1b1294103262879af89ee2da9bbfbc1ded3bf6dae7dca499aaf16637916cb62
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
ENV DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8 LANG=C.UTF-8

# ---- system packages (Debian 9, from its archive)
RUN rm -f /etc/apt/sources.list.d/* \
 && echo "deb [trusted=yes] http://archive.debian.org/debian stretch main" > /etc/apt/sources.list \
 && apt-get -o Acquire::Check-Valid-Until=false update \
 && apt-get install -y --no-install-recommends build-essential gfortran cmake pkg-config \
      libigraph0-dev libreadline-dev libx11-dev libxt-dev libpng-dev libjpeg-dev libtiff5-dev \
      libcairo2-dev libbz2-dev liblzma-dev libpcre3-dev libcurl4-openssl-dev zlib1g-dev \
      libssl-dev libxml2-dev libicu-dev libhdf5-dev libgsl-dev libzmq3-dev libgl1-mesa-dev libglu1-mesa-dev \
 && rm -rf /var/lib/apt/lists/*

# ---- R 3.6.0 from source (its own BLAS/LAPACK, as R's default)
RUN cd /tmp && curl -fsSLO https://cran.r-project.org/src/base/R-3/R-3.6.0.tar.gz \
 && tar xzf R-3.6.0.tar.gz && cd R-3.6.0 \
 && ./configure --prefix=/opt/R --enable-R-shlib --with-cairo --with-x=no > /dev/null \
 && make -j"$(nproc)" > /dev/null && make install > /dev/null \
 && cd / && rm -rf /tmp/R-3.6.0*
ENV PATH=/opt/R/bin:$PATH LD_LIBRARY_PATH=/opt/R/lib/R/lib

# ---- R packages: Bioconductor 3.9, CRAN as of its last day (2019-10-29)
RUN echo 'options(repos = c(CRAN = "https://packagemanager.posit.co/cran/2019-10-29"), Ncpus = parallel::detectCores())' \
      > /opt/R/lib/R/etc/Rprofile.site \
 && Rscript -e 'install.packages(c("BiocManager", "gam", "RColorBrewer", "ggplot2", "plyr", "IRkernel"))' \
 && Rscript -e 'BiocManager::install(version = "3.9", ask = FALSE, update = FALSE)' \
 && Rscript -e 'BiocManager::install(c("scran", "MAST", "monocle", "slingshot", "clusterExperiment", "SingleCellExperiment", "limma"), version = "3.9", ask = FALSE, update = FALSE)' \
 && Rscript -e 'for (p in c("scran", "MAST", "monocle", "slingshot", "clusterExperiment", "gam", "RColorBrewer", "ggplot2", "plyr", "IRkernel")) library(p, character.only = TRUE)' \
 && Rscript -e 'ip <- installed.packages()[, c("Package", "Version")]; write.table(ip, "/opt/R/r-packages.txt", quote = FALSE, row.names = FALSE)'

# ---- Python packages: the exact versions of the lock file; then rpy2 and anndata2ri as
# of June 2019 (they need R, hence after it)
COPY requirements-2019.lock /tmp/
RUN pip install --no-cache-dir --no-deps -r /tmp/requirements-2019.lock \
 && pip install --no-cache-dir --no-deps rpy2==3.0.4 cffi==1.12.3 pycparser==2.19 simplegeneric==0.8.1 \
      tzlocal==1.5.1 get_version==2.0.6 future-fstrings==1.0.0 flit==1.3 docutils==0.14 pytoml==0.1.20 \
 && pip install --no-cache-dir --no-deps --no-build-isolation \
      git+https://github.com/theislab/anndata2ri.git@3fe0c7dbd24474dc7fa7ebd9c24ba04509b3615e \
 && python -c "import scanpy, anndata, anndata2ri, rpy2, louvain, igraph, MulticoreTSNE; print('scanpy', scanpy.__version__, 'anndata', anndata.__version__)" \
 && pip freeze > /opt/python-packages.txt
# R was built without X11: its plots (rpy2's %%R cells) are drawn with cairo
RUN echo 'options(bitmapType = "cairo")' >> /opt/R/lib/R/etc/Rprofile.site \
 && Rscript -e 'png(tempfile()); plot(1); invisible(dev.off())'
WORKDIR /root
CMD ["bash"]
