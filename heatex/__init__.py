"""Amer Karim Heat Exchanger - LMTD and effectiveness-NTU methods.

MIT License, Copyright (c) 2026 Amer Karim.
"""
from .core import (ExchangerError, Flow, effectiveness, heat_capacity_rate, lmtd,
                   ntu_from_effectiveness, solve_lmtd, solve_ntu)

__all__ = ["ExchangerError", "Flow", "lmtd", "effectiveness", "ntu_from_effectiveness",
           "solve_lmtd", "solve_ntu", "heat_capacity_rate"]
__version__ = "1.0.0"
