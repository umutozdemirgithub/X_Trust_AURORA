"""Shared validators for V3-A scientific methods. Not a method module (never registered)."""
from __future__ import annotations

import importlib
import math

import numpy as np

from .research_errors import InputContractError, NumericalError, UnsupportedConditionError


class DependencyUnavailableError(ImportError):
    """Optional scientific dependency missing; the method must not be reported complete."""


def require_module(name: str, purpose: str):
    try:
        return importlib.import_module(name)
    except ImportError as exc:
        raise DependencyUnavailableError(f"{purpose} requires optional dependency '{name}'") from exc


def real(value, name='value', *, positive=False, minimum=None, maximum=None, open_interval=False):
    if isinstance(value, bool) or not isinstance(value, (int, float, np.integer, np.floating)) or not math.isfinite(float(value)):
        raise InputContractError(f'{name} must be a finite real number')
    v = float(value)
    if positive and v <= 0:
        raise InputContractError(f'{name} must be positive')
    lo = minimum is not None and (v <= minimum if open_interval else v < minimum)
    hi = maximum is not None and (v >= maximum if open_interval else v > maximum)
    if lo or hi:
        raise InputContractError(f'{name} outside permitted range')
    return v


def integer(value, name='value', *, minimum=None, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise InputContractError(f'{name} must be an integer')
    v = int(value)
    if (minimum is not None and v < minimum) or (maximum is not None and v > maximum):
        raise InputContractError(f'{name} outside permitted range')
    return v


def probability(value, name='probability'):
    return real(value, name, minimum=0.0, maximum=1.0, open_interval=True)


def confidence(value=0.95):
    return probability(value, 'confidence')


def alpha(value=0.05):
    return probability(value, 'alpha')


def seed(value=0):
    return integer(value, 'seed', minimum=0, maximum=2**32 - 1)


def vector(values, minimum=2, name='values', maximum=1_000_000):
    try:
        x = np.asarray(values, dtype=float)
    except (TypeError, ValueError) as exc:
        raise InputContractError(f'{name} must be numeric') from exc
    if x.ndim != 1 or x.size < minimum or x.size > maximum or not np.isfinite(x).all():
        raise InputContractError(f'{name} must be a finite one-dimensional sample of at least {minimum} observations')
    return x


def matrix(values, min_rows=2, min_cols=1, name='rows', max_cols=64, max_rows=1_000_000):
    try:
        x = np.asarray(values, dtype=float)
    except (TypeError, ValueError) as exc:
        raise InputContractError(f'{name} must be numeric') from exc
    if x.ndim != 2 or x.shape[0] < min_rows or not min_cols <= x.shape[1] <= max_cols or x.shape[0] > max_rows or not np.isfinite(x).all():
        raise InputContractError(f'{name} must be a finite two-dimensional array')
    return x


def labels(values, name='labels', minimum_groups=2, maximum_groups=64):
    """Return (codes, ordered_labels). Labels are compared as strings, never as magnitudes."""
    if not isinstance(values, (list, tuple, np.ndarray)) or len(values) == 0:
        raise InputContractError(f'{name} must be a nonempty sequence')
    text = [v if isinstance(v, str) else str(v) for v in values]
    ordered = sorted(set(text))
    try:
        ordered = sorted(ordered, key=float)
    except ValueError:
        pass
    if not minimum_groups <= len(ordered) <= maximum_groups:
        raise InputContractError(f'{name} must contain {minimum_groups}-{maximum_groups} distinct labels')
    index = {v: i for i, v in enumerate(ordered)}
    return np.array([index[v] for v in text], dtype=int), ordered


def same_length(*arrays, name='inputs'):
    if len({len(a) for a in arrays}) != 1:
        raise InputContractError(f'{name} must have equal lengths')


def positive_spread(x, name='values'):
    if float(np.ptp(x)) == 0.0:
        raise NumericalError(f'{name} has zero variance; statistic is undefined')


def condition_ok(a, limit=1e10, name='design'):
    rank = np.linalg.matrix_rank(a)
    if rank < a.shape[1]:
        raise NumericalError(f'{name} is rank deficient')
    if np.linalg.cond(a) > limit:
        raise NumericalError(f'{name} is ill-conditioned')


def unsupported(message):
    raise UnsupportedConditionError(message)
