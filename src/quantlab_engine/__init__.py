"""Public API for deterministic daily strategy research."""
from .data import Bar, load_bars
from .engine import Settings, rsi, simulate

__version__ = "0.1.0"
__all__ = ["Bar", "load_bars", "Settings", "rsi", "simulate"]
