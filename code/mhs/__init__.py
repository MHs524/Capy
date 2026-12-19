"""Research code for the thesis.

Nothing here trains a network yet. What exists is the decision layer of Paper 2,
because that is the part whose correctness can be established on a CPU in
seconds, and because a wrong risk bound invalidates every experiment built on
top of it.
"""

__all__ = ["decisions", "metrics"]
