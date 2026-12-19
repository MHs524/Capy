"""Emit LaTeX tables from result artefacts.

Tables are generated rather than typed so that a number in the thesis cannot
drift from the number in the artefact. The escaping is deliberately aggressive: an
underscore in a caption has broken more than one build.
"""

from __future__ import annotations

from typing import Sequence

_SPECIAL = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def escape(text: str) -> str:
    out = []
    for ch in str(text):
        out.append(_SPECIAL.get(ch, ch))
    return "".join(out)


def latex_table(
    header: Sequence[str],
    rows: Sequence[Sequence[str]],
    caption: str,
    label: str,
    colspec: str | None = None,
    float_spec: str = "htbp",
) -> str:
    """Return a booktabs table environment as a string.

    Cells are escaped; write any LaTeX you want to keep raw in the caption after
    calling this, or post-process. The function refuses ragged rows rather than
    producing a table that misaligns silently.
    """
    width = len(header)
    for row in rows:
        if len(row) != width:
            raise ValueError("row width does not match the header")
    spec = colspec or ("l" * width)

    lines = [
        r"\begin{table}[" + float_spec + "]",
        r"\centering",
        r"\caption{" + escape(caption) + "}",
        r"\label{tab:" + str(label).replace("_", "-") + "}",
        r"\begin{tabular}{" + spec + "}",
        r"\toprule",
        " & ".join(r"\textbf{" + escape(h) + "}" for h in header) + r" \\",
        r"\midrule",
    ]
    for row in rows:
        lines.append(" & ".join(escape(cell) for cell in row) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    return "\n".join(lines)
