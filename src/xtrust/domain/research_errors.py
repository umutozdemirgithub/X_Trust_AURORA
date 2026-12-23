"""Scientific failure taxonomy. Classification never exposes observations."""
from __future__ import annotations


class ResearchError(Exception):
    code = 'INTERNAL'


class InputContractError(ResearchError, ValueError):
    code = 'INPUT_CONTRACT'


class AuthorizationError(ResearchError, PermissionError):
    code = 'AUTHORIZATION'


class IntegrityError(ResearchError, ValueError):
    code = 'INTEGRITY'


class NumericalError(ResearchError, ValueError):
    code = 'NUMERICAL'


class UnsupportedConditionError(ResearchError, ValueError):
    code = 'UNSUPPORTED_CONDITION'


CODES = ('INPUT_CONTRACT', 'AUTHORIZATION', 'INTEGRITY', 'NUMERICAL', 'RESOURCE',
         'UNSUPPORTED_CONDITION', 'DEPENDENCY', 'INTERNAL')

_INTEGRITY_MARKERS = ('integrity', 'binding failure', 'mismatch', 'tamper')
_NUMERICAL_MARKERS = ('singular', 'rank deficient', 'ill-conditioned', 'did not converge',
                      'nonconver', 'separation', 'degenerate', 'zero variance',
                      'numerically', 'not estimable', 'undefined')


def classify(exc: BaseException) -> str:
    """Map an exception to a stable class code using type and fixed message markers."""
    if isinstance(exc, ResearchError):
        return exc.code
    if isinstance(exc, PermissionError):
        return 'AUTHORIZATION'
    if isinstance(exc, (MemoryError, TimeoutError, RecursionError)):
        return 'RESOURCE'
    if isinstance(exc, ImportError):
        return 'DEPENDENCY'
    if isinstance(exc, (ArithmeticError, FloatingPointError)) or type(exc).__name__ == 'LinAlgError':
        return 'NUMERICAL'
    if isinstance(exc, NotImplementedError):
        return 'UNSUPPORTED_CONDITION'
    if isinstance(exc, (ValueError, TypeError, KeyError)):
        text = str(exc).lower()
        if any(m in text for m in _INTEGRITY_MARKERS):
            return 'INTEGRITY'
        if any(m in text for m in _NUMERICAL_MARKERS):
            return 'NUMERICAL'
        return 'INPUT_CONTRACT'
    return 'INTERNAL'
