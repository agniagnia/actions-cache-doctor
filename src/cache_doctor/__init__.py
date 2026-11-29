"""Cache Doctor: GitHub Actions cache analysis."""
__version__ = "0.1.0"

from .models import Finding
from .rules import analyze_workflow, scan_path

__all__ = ["Finding", "analyze_workflow", "scan_path", "__version__"]
