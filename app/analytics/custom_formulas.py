"""Restricted custom formula evaluation."""

from math import cos, log, sin, sqrt, tan

from simpleeval import SimpleEval


ALLOWED_NAMES = {"sqrt": sqrt, "sin": sin, "cos": cos, "tan": tan, "log": log}


def evaluate_formula(formula: str, variables: dict[str, float]) -> float:
    evaluator = SimpleEval(names={**ALLOWED_NAMES, **variables})
    result = evaluator.eval(formula)
    if isinstance(result, bool) or not isinstance(result, (int, float)):
        raise ValueError("formula must evaluate to a number")
    return float(result)