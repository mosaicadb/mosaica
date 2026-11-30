# The registry of systems: name -> adapter class (see base.py for the interface). To add a system, write a class in
# this package and add it here; then name it in a suite's `systems` (suites.py) under the types it supports.
from .base import System, Unavailable  # noqa: F401
from .liminal import Liminal, LiminalNoTable, LiminalAnchors
from .faiss_sys import FaissFlat, FaissPanorama, FaissHNSW, FaissFlatMmap, FaissIVFDisk, FaissIVFPanorama, FaissIVFPQfs
from .ann_libs import HnswLib, Glass, PyNNDescent
from .diskann import DiskANN
from .nemoann import NemoANN
from .qdrant import Qdrant
from .pdx import PdxBond
from .acorn import Acorn
from .pgvector import PgVector

REGISTRY = {c.name: c for c in (Liminal, LiminalNoTable, LiminalAnchors, FaissFlat, FaissPanorama, FaissHNSW, FaissFlatMmap, FaissIVFDisk, DiskANN,
                                NemoANN, Qdrant, PdxBond, Acorn, PgVector, FaissIVFPanorama, FaissIVFPQfs, HnswLib,
                                Glass, PyNNDescent)}
