"""Validation for the field capture sheet.

A capture sheet that is missing a column, or that records a range outside the
sensor's useful envelope, produces data that looks like data and cannot support the
covariates of Chapter 4. The checks here run before a visit is signed off, not after
the files are copied off the vehicle, because that is the only moment the missing
chart can still be photographed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Mapping, Sequence

REQUIRED_COLUMNS: Sequence[str] = (
    "capture_id",
    "structure_id",
    "visit",
    "sensor_id",
    "modality",
    "range_m",
    "turbidity_proxy",
    "ambient_light",
    "chart_in_frame",
    "scale_bar_in_frame",
)

MODALITIES = ("rgb", "sonar")
LIGHTING = ("day", "artificial", "mixed")
YES_NO = ("yes", "no")
MAX_RANGE_M = 12.0


@dataclass
class Report:
    """Outcome of checking one capture sheet."""

    rows: int = 0
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def summary(self) -> str:
        lines = [f"{self.rows} rows checked"]
        lines += [f"error: {e}" for e in self.errors]
        lines += [f"warning: {w}" for w in self.warnings]
        if not self.errors and not self.warnings:
            lines.append("sheet is valid")
        return "\n".join(lines)


def check_rows(rows: Sequence[Mapping[str, str]]) -> Report:
    """Validate capture-sheet rows already parsed from CSV."""
    report = Report(rows=len(rows))
    if not rows:
        report.errors.append("sheet has no rows")
        return report

    missing = [c for c in REQUIRED_COLUMNS if c not in rows[0]]
    if missing:
        report.errors.append(f"missing columns: {sorted(missing)}")
        return report

    seen: Dict[str, int] = {}
    chart_structures = set()
    scale_structures = set()
    structures = set()

    for i, row in enumerate(rows, start=2):
        cid = (row.get("capture_id") or "").strip()
        if not cid:
            report.errors.append(f"line {i}: empty capture_id")
            continue
        if cid in seen:
            report.errors.append(f"line {i}: duplicate capture_id {cid} (first at line {seen[cid]})")
        else:
            seen[cid] = i

        structure = (row.get("structure_id") or "").strip()
        if not structure:
            report.errors.append(f"line {i}: empty structure_id")
        else:
            structures.add(structure)

        modality = (row.get("modality") or "").strip().lower()
        if modality not in MODALITIES:
            report.errors.append(f"line {i}: modality must be one of {MODALITIES}")

        try:
            rng = float(row.get("range_m") or "")
        except ValueError:
            report.errors.append(f"line {i}: range_m is not a number")
        else:
            if not 0.0 < rng <= MAX_RANGE_M:
                report.errors.append(f"line {i}: range_m {rng} outside (0, {MAX_RANGE_M}]")

        try:
            turb = float(row.get("turbidity_proxy") or "")
        except ValueError:
            report.errors.append(f"line {i}: turbidity_proxy is not a number")
        else:
            if not 0.0 <= turb <= 1.0:
                report.errors.append(f"line {i}: turbidity_proxy {turb} outside [0, 1]")

        light = (row.get("ambient_light") or "").strip().lower()
        if light not in LIGHTING:
            report.errors.append(f"line {i}: ambient_light must be one of {LIGHTING}")

        chart = (row.get("chart_in_frame") or "").strip().lower()
        bar = (row.get("scale_bar_in_frame") or "").strip().lower()
        if chart not in YES_NO:
            report.errors.append(f"line {i}: chart_in_frame must be yes or no")
        elif chart == "yes" and structure:
            chart_structures.add(structure)
        if bar not in YES_NO:
            report.errors.append(f"line {i}: scale_bar_in_frame must be yes or no")
        elif bar == "yes" and structure:
            scale_structures.add(structure)

        if modality == "sonar" and not (row.get("gain_db") or "").strip():
            report.errors.append(f"line {i}: sonar capture without gain_db")

    for structure in sorted(structures):
        if structure not in chart_structures:
            report.errors.append(
                f"structure {structure}: no capture with the colour chart in frame,"
                " so the optical covariate cannot be calibrated"
            )
        if structure not in scale_structures:
            report.errors.append(
                f"structure {structure}: no capture with the scale bar in frame,"
                " so defect extent cannot be measured"
            )

    return report
