"""Basic arithmetic tools exposed to the language model."""
import math
from numbers import Real

def _validate_number(value, name):
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"'{name}' must be a real number.")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"'{name}' must be finite.")
    return number

def calculate_sum(a, b):
    """Return the sum of two finite real numbers."""
    result = _validate_number(a, "a") + _validate_number(b, "b")
    if not math.isfinite(result):
        raise ValueError("The sum is outside the supported finite numeric range.")
    return result

def calculate_multiply(a, b):
    """Return the product of two finite real numbers."""
    result = _validate_number(a, "a") * _validate_number(b, "b")
    if not math.isfinite(result):
        raise ValueError("The product is outside the supported finite numeric range.")
    return result
