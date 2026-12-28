#!/usr/bin/env python3
"""
Swiss 12x8 Editorial Grid Engine (grid_engine.py)

Provides exact raster-grid positioning, 8pt baseline snapping, gutter midpoint
calculation for hairline dividers, bounding-box collision checks, grid-snap
auditing, and negative-space ratio estimation for 16:9 academic presentations.

Zero external dependencies beyond Python 3.9+ stdlib.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Sequence, Tuple

EMU_PER_INCH = 914400
PT_PER_INCH = 72.0


def inches_to_emu(inches: float) -> int:
    return int(round(inches * EMU_PER_INCH))


def pt_to_inches(pt: float) -> float:
    return pt / PT_PER_INCH


def inches_to_pt(inches: float) -> float:
    return inches * PT_PER_INCH


@dataclass(frozen=True)
class Rect:
    """Axis-aligned rectangle in inches on a 16:9 slide canvas."""

    left: float
    top: float
    width: float
    height: float
    label: str = ""

    @property
    def right(self) -> float:
        return self.left + self.width

    @property
    def bottom(self) -> float:
        return self.top + self.height

    @property
    def area(self) -> float:
        return max(0.0, self.width) * max(0.0, self.height)

    def inset(self, dx: float = 0.0, dy: float = 0.0) -> "Rect":
        return Rect(
            left=self.left + dx,
            top=self.top + dy,
            width=max(0.01, self.width - 2.0 * dx),
            height=max(0.01, self.height - 2.0 * dy),
            label=self.label,
        )

    def sub_vertical(self, start_frac: float, end_frac: float, label: str = "") -> "Rect":
        top = self.top + self.height * start_frac
        height = self.height * (end_frac - start_frac)
        return Rect(self.left, top, self.width, max(0.01, height), label=label or self.label)

    def to_emu(self) -> Tuple[int, int, int, int]:
        return (
            inches_to_emu(self.left),
            inches_to_emu(self.top),
            inches_to_emu(self.width),
            inches_to_emu(self.height),
        )

    def intersection_area(self, other: "Rect", tolerance: float = 0.01) -> float:
        x_overlap = min(self.right, other.right) - max(self.left, other.left) - tolerance
        y_overlap = min(self.bottom, other.bottom) - max(self.top, other.top) - tolerance
        if x_overlap > 0.0 and y_overlap > 0.0:
            return x_overlap * y_overlap
        return 0.0


@dataclass(frozen=True)
class GridSpec:
    """Master parameters for the 12-column x 8-row Swiss Editorial Grid."""

    slide_width: float = 13.333333  # 960 pt
    slide_height: float = 7.500000  # 540 pt
    margin_x: float = 0.666667      # 48 pt
    folio_top: float = 0.305556     # 22 pt
    folio_height: float = 0.250000  # 18 pt
    header_rule_y: float = 0.611111 # 44 pt
    content_top: float = 0.833333   # 60 pt
    content_bottom: float = 6.833333 # 492 pt
    footer_top: float = 7.027778    # 506 pt
    footer_height: float = 0.277778 # 20 pt
    cols: int = 12
    rows: int = 8
    col_gutter: float = 0.200000    # 14.4 pt
    row_gutter: float = 0.150000    # 10.8 pt
    baseline_pt: float = 8.0


class EditorialGrid:
    """Deterministic coordinate solver and layout geometry analyzer."""

    def __init__(self, spec: GridSpec | None = None) -> None:
        self.spec = spec or GridSpec()
        self.grid_width = self.spec.slide_width - 2.0 * self.spec.margin_x
        self.grid_height = self.spec.content_bottom - self.spec.content_top
        self.col_width = (
            self.grid_width - (self.spec.cols - 1) * self.spec.col_gutter
        ) / self.spec.cols
        self.row_height = (
            self.grid_height - (self.spec.rows - 1) * self.spec.row_gutter
        ) / self.spec.rows
        self.baseline_in = self.spec.baseline_pt / PT_PER_INCH

    # --- Column & Row Rail Coordinates (1-indexed inclusive) ---

    def col_left(self, col: int) -> float:
        self._validate_col(col, 1)
        return self.spec.margin_x + (col - 1) * (self.col_width + self.spec.col_gutter)

    def col_right(self, col: int) -> float:
        self._validate_col(col, 1)
        return self.col_left(col) + self.col_width

    def span_width(self, col_span: int) -> float:
        if col_span < 1 or col_span > self.spec.cols:
            raise ValueError(f"col_span must be in [1, {self.spec.cols}], got {col_span}")
        return col_span * self.col_width + (col_span - 1) * self.spec.col_gutter

    def gutter_x(self, after_col: int) -> float:
        """Exact horizontal center of the gutter between after_col and after_col + 1."""
        if after_col < 1 or after_col >= self.spec.cols:
            raise ValueError(f"after_col must be in [1, {self.spec.cols - 1}], got {after_col}")
        return self.col_right(after_col) + self.spec.col_gutter / 2.0

    def row_top(self, row: int) -> float:
        self._validate_row(row, 1)
        return self.spec.content_top + (row - 1) * (self.row_height + self.spec.row_gutter)

    def row_bottom(self, row: int) -> float:
        self._validate_row(row, 1)
        return self.row_top(row) + self.row_height

    def row_mid(self, row: int) -> float:
        """Exact 50% vertical midpoint of row (e.g., R2 50% editorial content-start rail)."""
        self._validate_row(row, 1)
        return self.row_top(row) + self.row_height * 0.50

    def span_height(self, row_span: int) -> float:
        if row_span < 1 or row_span > self.spec.rows:
            raise ValueError(f"row_span must be in [1, {self.spec.rows}], got {row_span}")
        return row_span * self.row_height + (row_span - 1) * self.spec.row_gutter

    def gutter_y(self, after_row: int) -> float:
        """Exact vertical center of the gutter between after_row and after_row + 1."""
        if after_row < 1 or after_row >= self.spec.rows:
            raise ValueError(f"after_row must be in [1, {self.spec.rows - 1}], got {after_row}")
        return self.row_bottom(after_row) + self.spec.row_gutter / 2.0

    def snap_baseline(self, y_in: float) -> float:
        """Snap a vertical coordinate in inches to the nearest 8pt baseline."""
        return round(y_in / self.baseline_in) * self.baseline_in

    # --- Primary Layout Rect Builders ---

    def cell(
        self,
        col_start: int,
        col_span: int,
        row_start: int,
        row_span: int,
        label: str = "",
    ) -> Rect:
        """Return exact Rect spanning [col_start .. col_start+col_span-1] x [row_start .. row_start+row_span-1]."""
        self._validate_col(col_start, col_span)
        self._validate_row(row_start, row_span)
        return Rect(
            left=self.col_left(col_start),
            top=self.row_top(row_start),
            width=self.span_width(col_span),
            height=self.span_height(row_span),
            label=label,
        )

    def cols_band(
        self,
        col_start: int,
        col_span: int,
        top_in: float,
        height_in: float,
        snap: bool = True,
        label: str = "",
    ) -> Rect:
        """Return Rect locked to column rails horizontally with custom baseline-snapped vertical span."""
        self._validate_col(col_start, col_span)
        y = self.snap_baseline(top_in) if snap else top_in
        return Rect(
            left=self.col_left(col_start),
            top=y,
            width=self.span_width(col_span),
            height=max(0.05, height_in),
            label=label,
        )

    def folio_left_rect(self) -> Rect:
        return Rect(
            left=self.col_left(1),
            top=self.spec.folio_top,
            width=self.span_width(8),
            height=self.spec.folio_height,
            label="folio_left",
        )

    def folio_right_rect(self) -> Rect:
        return Rect(
            left=self.col_left(10),
            top=self.spec.folio_top,
            width=self.span_width(3),
            height=self.spec.folio_height,
            label="folio_right",
        )

    def footer_left_rect(self) -> Rect:
        return Rect(
            left=self.col_left(1),
            top=self.spec.footer_top,
            width=self.span_width(8),
            height=self.spec.footer_height,
            label="footer_left",
        )

    def footer_right_rect(self) -> Rect:
        return Rect(
            left=self.col_left(9),
            top=self.spec.footer_top,
            width=self.span_width(4),
            height=self.spec.footer_height,
            label="footer_right",
        )

    # --- Validation & Spatial Analytics ---

    def valid_left_rails(self) -> List[float]:
        rails = [self.col_left(c) for c in range(1, self.spec.cols + 1)]
        # Also permit exact gutter centers (for vertical hairlines & matrix axes)
        rails.extend(self.gutter_x(c) for c in range(1, self.spec.cols))
        return rails

    def valid_right_rails(self) -> List[float]:
        return [self.col_right(c) for c in range(1, self.spec.cols + 1)]

    def valid_top_rails(self) -> List[float]:
        rails = [self.row_top(r) for r in range(1, self.spec.rows + 1)]
        # Sanctioned 50% half-row editorial start rails (R2.5, R3.5, R4.5, R5.5, R6.5)
        rails.extend(self.row_mid(r) for r in (2, 3, 4, 5, 6))
        return rails

    def valid_bottom_rails(self) -> List[float]:
        return [self.row_bottom(r) for r in range(1, self.spec.rows + 1)]

    # --- Classical Compass-and-Straightedge 16:9 Page Geometric Constructions ---

    def golden_construction(self) -> Dict[str, Any]:
        """
        Exact Euclidean compass-and-straightedge Golden Section construction on the
        12.00" x 6.00" (exact 2:1) printable Swiss grid frame:
          - Circle C1 at B(right, top) with radius R1 = H_p (6.00") cuts diagonal AB at K.
          - Circle C2 at A(left, bottom) through K (R2 = |AK| = 6*(sqrt(5)-1) = 7.4164")
            swings to bottom edge at exact Golden Point G_phi (x = 8.0831", inside C8),
            which snaps cleanly to the C8(-1g) | 2g | C9 split channel.
        """
        import math
        ax, ay = self.spec.margin_x, self.spec.content_bottom          # A: bottom-left (0.6667, 6.8333)
        bx, by = self.spec.slide_width - self.spec.margin_x, self.spec.content_top  # B: top-right (12.6667, 0.8333)
        dx, dy = bx - ax, by - ay                                      # (+12.0, -6.0)
        diag_len = math.hypot(dx, dy)                                  # 6*sqrt(5) = 13.416408
        r1 = self.grid_height                                          # 6.0000
        ux, uy = -dx / diag_len, -dy / diag_len                        # unit vector B -> A
        kx, ky = bx + r1 * ux, by + r1 * uy                            # K intersection on AB
        r2 = diag_len - r1                                             # 7.416408 = 12 * 0.618034
        phi_x = ax + r2                                                # 8.083075
        return {
            "A": (round(ax, 4), round(ay, 4)),
            "B": (round(bx, 4), round(by, 4)),
            "C": (round(bx, 4), round(ay, 4)),
            "D": (round(ax, 4), round(by, 4)),
            "K": (round(kx, 4), round(ky, 4)),
            "G_phi": (round(phi_x, 4), round(ay, 4)),
            "R1": round(r1, 4),
            "R2": round(r2, 4),
            "phi_ratio": round(r2 / self.grid_width, 6),
            "snapped_split_left_edge": round(self.col_right(8) - self.spec.col_gutter, 4),
            "snapped_split_right_edge": round(self.col_left(9), 4),
        }

    def harmonic_eye_points(self) -> Dict[str, Tuple[float, float]]:
        """
        Exact Baroque / Swiss reciprocal-diagonal eye points (perpendiculars dropped
        from corners onto the main 2:1 printable diagonals). Notice NW (3.07, 2.03)
        and NE (10.27, 2.03) sit directly on the R2.5 (1.91") content start rail!
        """
        w, h = self.grid_width, self.grid_height
        x0, y0 = self.spec.margin_x, self.spec.content_top
        # Projection parameter t = h^2 / (w^2 + h^2) = 36 / 180 = 0.20 exactly!
        t = (h * h) / (w * w + h * h)
        return {
            "NW": (round(x0 + w * t, 4), round(y0 + h * t, 4)),               # (3.0667, 2.0333) -> C3 x R2.5
            "NE": (round(x0 + w * (1.0 - t), 4), round(y0 + h * t, 4)),       # (10.2667, 2.0333) -> C10 x R2.5
            "SW": (round(x0 + w * t, 4), round(y0 + h * (1.0 - t), 4)),       # (3.0667, 5.6333) -> C3 x R7
            "SE": (round(x0 + w * (1.0 - t), 4), round(y0 + h * (1.0 - t), 4)), # (10.2667, 5.6333) -> C10 x R7
        }

    def villard_divisions(self, n: int) -> Tuple[List[float], List[float]]:
        """Villard de Honnecourt harmonic 1/n divisions across printable width & height."""
        if n < 2:
            raise ValueError("n must be >= 2")
        xs = [round(self.spec.margin_x + self.grid_width * (k / n), 4) for k in range(1, n)]
        ys = [round(self.spec.content_top + self.grid_height * (k / n), 4) for k in range(1, n)]
        return xs, ys

    def is_grid_aligned(self, rect: Rect, tol_in: float = 0.06) -> Tuple[bool, float]:
        """Check whether rect.left aligns to any column rail (or gutter midpoint) within tolerance."""
        rails = self.valid_left_rails()
        best = min(abs(rect.left - r) for r in rails)
        return (best <= tol_in, best)

    def is_2d_grid_aligned(self, rect: Rect, tol_in: float = 0.08) -> Tuple[bool, bool, float, float]:
        """
        True 2D Swiss raster check (Horizontal X columns AND Vertical Y rows):
        Returns (x_ok, y_ok, x_err_in, y_err_in) checking rect.left against C1..C12
        AND rect.top against R1..R8.
        """
        x_err = min(abs(rect.left - r) for r in self.valid_left_rails())
        y_err = min(abs(rect.top - r) for r in self.valid_top_rails())
        return (x_err <= tol_in, y_err <= tol_in, x_err, y_err)

    def find_overlaps(
        self, rects: Sequence[Rect], min_overlap_sq_in: float = 0.03
    ) -> List[Tuple[str, str, float]]:
        """Detect pairwise bounding-box overlaps among content rectangles."""
        collisions: List[Tuple[str, str, float]] = []
        n = len(rects)
        for i in range(n):
            for j in range(i + 1, n):
                area = rects[i].intersection_area(rects[j], tolerance=0.015)
                if area >= min_overlap_sq_in:
                    collisions.append(
                        (
                            rects[i].label or f"rect_{i}",
                            rects[j].label or f"rect_{j}",
                            round(area, 4),
                        )
                    )
        return collisions

    def negative_space_ratio(self, rects: Iterable[Rect], resolution: int = 160) -> float:
        """
        Compute exact negative space ratio (1 - union_area / slide_area) via
        fine-grained raster sampling so overlapping boxes are never double-counted.
        """
        rect_list = [r for r in rects if r.width > 0.03 and r.height > 0.03]
        if not rect_list:
            return 1.0
        nx = resolution
        ny = int(round(resolution * self.spec.slide_height / self.spec.slide_width))
        dx = self.spec.slide_width / nx
        dy = self.spec.slide_height / ny
        occupied = 0
        for ix in range(nx):
            cx = (ix + 0.5) * dx
            # Filter candidate rects covering cx first
            x_hits = [r for r in rect_list if r.left <= cx <= r.right]
            if not x_hits:
                continue
            for iy in range(ny):
                cy = (iy + 0.5) * dy
                if any(r.top <= cy <= r.bottom for r in x_hits):
                    occupied += 1
        total = nx * ny
        return max(0.0, min(1.0, 1.0 - occupied / total))

    def _validate_col(self, col_start: int, col_span: int) -> None:
        if col_start < 1 or col_start > self.spec.cols:
            raise ValueError(f"col_start must be in [1, {self.spec.cols}], got {col_start}")
        if col_span < 1 or (col_start + col_span - 1) > self.spec.cols:
            raise ValueError(
                f"Column span [{col_start}..{col_start + col_span - 1}] exceeds {self.spec.cols} columns"
            )

    def _validate_row(self, row_start: int, row_span: int) -> None:
        if row_start < 1 or row_start > self.spec.rows:
            raise ValueError(f"row_start must be in [1, {self.spec.rows}], got {row_start}")
        if row_span < 1 or (row_start + row_span - 1) > self.spec.rows:
            raise ValueError(
                f"Row span [{row_start}..{row_start + row_span - 1}] exceeds {self.spec.rows} rows"
            )


if __name__ == "__main__":
    g = EditorialGrid()
    print(
        f"Swiss Editorial Grid 12x8 | Canvas={g.spec.slide_width:.3f}x{g.spec.slide_height:.3f} in | "
        f"ColW={g.col_width:.4f} in | RowH={g.row_height:.4f} in | Baseline={g.spec.baseline_pt:.1f} pt"
    )
    for split_name, c1, s1, c2, s2 in [
        ("Asymmetric 4:8", 1, 4, 5, 8),
        ("Asymmetric 5:7", 1, 5, 6, 7),
        ("Visual 8:4", 1, 8, 9, 4),
        ("Index 3:9", 1, 3, 4, 9),
    ]:
        r1 = g.cell(c1, s1, 1, 8)
        r2 = g.cell(c2, s2, 1, 8)
        print(
            f"  {split_name:16s}: Left({r1.left:.2f}, w={r1.width:.2f}) | "
            f"Right({r2.left:.2f}, w={r2.width:.2f})"
        )
