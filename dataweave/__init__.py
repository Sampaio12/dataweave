"""DataWeave — clean, validate and profile tabular data from the CLI."""

__version__ = "1.0.0"
__author__ = "Marcelo Sampaio"

from .profiler import profile
from .schema import load_schema, validate
from .table import Table
from .transforms import run_pipeline

__all__ = ["Table", "profile", "validate", "load_schema", "run_pipeline",
           "__version__"]
