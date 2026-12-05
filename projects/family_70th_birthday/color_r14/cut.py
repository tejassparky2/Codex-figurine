"""Family colouring compatibility entry point for the shared conforming cut."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.conforming_cut import split
