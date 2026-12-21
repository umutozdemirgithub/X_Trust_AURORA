"""Clean S001 navigation contract; no scientific execution is exposed."""
from enum import Enum

class Mode(str, Enum):
    AUTOMATIC = "Automatic"
    GUIDED = "Smart Guided"
    EXPERT = "Expert"

GROUPS = (
    ("OVERVIEW", ("Overview",)),
    ("DATA", ("Data Hub", "Data Analysis", "Preprocessing")),
    ("MODELLING", ("Model Selection", "Hyperparameter Optimization", "AutoML", "Training Studio", "Model Arena")),
    ("TRUST & RESEARCH", ("Explainable AI", "Robustness Lab", "Fairness Lab", "Uncertainty Lab")),
    ("EXPERIMENTS", ("Experiments", "Reports")),
    ("SYSTEM", ("Settings & Diagnostics",)),
)
MODULES = tuple(module for _, modules in GROUPS for module in modules)

def validate_module(name: str) -> str:
    if name not in MODULES:
        raise ValueError("Unknown module")
    return name
