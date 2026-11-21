"""Read the plotted dots of Figures 4, 5 and 6 from the article PDF.

Every dot of these scatter plots is a vector drawing (a filled ring made of 8 Bezier segments).
The script reads each ring's centre in PDF points, converts it to axis units with the axis tick
marks of the same panel (a straight-line fit through the tick positions), and writes
Frontiers-in-Psychology-2026-PMC13321190-10.3389--fpsyg.2026.1755341-picture-book-figures.csv.

Needs PyMuPDF and NumPy; reads sources/10.3389--fpsyg.2026.1755341.pdf.
Columns: figure, panel, dot (1-based, drawing order), group, page, x_pt, y_pt (page points, y down),
x, y (axis units), x_tol, y_tol (0.01 pt expressed in axis units).
"""
import csv
from pathlib import Path

import fitz
import numpy as np

HERE = Path(__file__).resolve().parent
PDF = HERE / "sources" / "10.3389--fpsyg.2026.1755341.pdf"
OUT = HERE / "Frontiers-in-Psychology-2026-PMC13321190-10.3389--fpsyg.2026.1755341-picture-book-figures.csv"
PT_TOL = 0.01          # the position of a dot is read to about 0.001 pt; 0.01 pt is the tolerance used

# panel: page (1-based), ring fill colour, ring width range, expected dots
PANELS = {
    "4A": dict(page=9, fill=(0.0, 0.0, 0.0), width=(7.5, 7.7), xr=(100, 300), n=64),
    "4B": dict(page=9, fill=(0.0, 0.0, 0.0), width=(7.5, 7.7), xr=(300, 520), n=64),
    "5A": dict(page=10, fill=(0.024, 0.18, 0.396), width=(7.0, 7.3), xr=(100, 300), n=64),
    "5B-younger": dict(page=10, fill=(0.09, 0.314, 0.137), width=(7.0, 7.3), xr=(300, 520), n=45),
    "5B-older": dict(page=10, fill=(0.412, 0.157, 0.243), width=(7.0, 7.3), xr=(300, 520), n=13),
    "6B": dict(page=11, fill=(0.302, 0.302, 0.302), width=(3.8, 4.0), xr=(300, 520), n=64),
}
# axis ticks: (page, region) -> the tick marks are short lines or thin rectangles; values in axis units
TICKS = {
    "4A": dict(x=((100, 300), (249, 256), [70, 75, 80, 85, 90, 95]), y=None),
    "4B": dict(x=((320, 500), (251, 256), [70, 75, 80, 85, 90, 95]),
               y=((326, 333), (85, 256), [80, 70, 60, 50, 40, 30, 20, 10])),
    "5A": dict(x=((118, 290), (259.5, 263), [20, 30, 40, 50, 60]),
               y=((282, 286), (88, 255), [28, 26, 24, 22, 20, 18, 16, 14, 12, 10])),
    "5B": dict(x=((326, 500), (259.5, 263), [20, 30, 40, 50, 60]),
               y=((489, 494), (86, 255), [28, 26, 24, 22, 20, 18, 16, 14, 12, 10])),
    "6B": dict(x=((340, 480), (265.5, 268.5), [1, 2, 3]),
               y=((326, 333), (86, 252), [30, 25, 20, 15, 10])),
}
PANEL_AXES = {"4A": "4A", "4B": "4B", "5A": "5A", "5B-younger": "5B", "5B-older": "5B", "6B": "6B"}


def tick_positions(page, region, horizontal):
    """Positions (pt) of short tick marks inside region = ((x0, x1), (y0, y1)); sorted ascending."""
    (x0, x1), (y0, y1) = region
    found = []
    for d in page.get_drawings():
        for it in d["items"]:
            if it[0] == "l":
                a, b = it[1], it[2]
                if not (x0 <= min(a.x, b.x) and max(a.x, b.x) <= x1 and y0 <= min(a.y, b.y) and max(a.y, b.y) <= y1):
                    continue
                if horizontal and abs(a.y - b.y) < 1e-3 and 1 < abs(a.x - b.x) < 3:
                    found.append(a.y)
                if not horizontal and abs(a.x - b.x) < 1e-3 and 1 < abs(a.y - b.y) < 3:
                    found.append(a.x)
            elif it[0] == "re" and d["fill"] is not None:
                r = it[1]
                if x0 <= r.x0 and r.x1 <= x1 and y0 <= r.y0 and r.y1 <= y1:
                    if horizontal and r.height < 1.5 and 1 < r.width < 3.5:
                        found.append((r.y0 + r.y1) / 2)
                    if not horizontal and r.width < 1.5 and 1 < r.height < 3.5:
                        found.append((r.x0 + r.x1) / 2)
    found = sorted(found)
    clusters = []              # marks closer than 1.3 pt (the two edges of a thin rectangle) are one tick
    for v in found:
        if clusters and v - clusters[-1][-1] < 1.3:
            clusters[-1].append(v)
        else:
            clusters.append([v])
    return [float(np.mean(c)) if len(c) > 1 else c[0] for c in clusters]


def calibrate(doc, axes):
    """Return {axes: (ax, bx, ay, by)}: value = a * pt + b for x and y, plus the largest tick residual (pt)."""
    cal = {}
    for name, spec in TICKS.items():
        page = doc[PANELS["5A" if name == "5A" else {"5B": "5B-younger"}.get(name, name)]["page"] - 1]
        xr, yr, vals = spec["x"][0], spec["x"][1], spec["x"][2]
        px = tick_positions(page, (xr, yr), horizontal=False)
        assert len(px) == len(vals), (name, "x ticks", px)
        ax_, bx_ = np.polyfit(px, vals, 1)
        rx = np.abs(np.polyval([ax_, bx_], px) - vals).max() / abs(ax_)
        if spec["y"] is None:
            cal[name] = (ax_, bx_, None, None, rx, None)
            continue
        yr2, yy, yvals = spec["y"]
        py = tick_positions(page, (yr2, yy), horizontal=True)
        assert len(py) == len(yvals), (name, "y ticks", py)
        ay_, by_ = np.polyfit(py, yvals, 1)
        ry = np.abs(np.polyval([ay_, by_], py) - yvals).max() / abs(ay_)
        cal[name] = (ax_, bx_, ay_, by_, rx, ry)
    return cal


def rings(page, fill, width, xr):
    """Centres of the 8-segment filled rings with the given fill colour, in drawing order."""
    pts = []
    for d in page.get_drawings():
        if d["type"] != "f" or len(d["items"]) != 8 or not d["fill"]:
            continue
        if tuple(round(c, 3) for c in d["fill"]) != fill:
            continue
        r = d["rect"]
        if width[0] <= r.width <= width[1] and xr[0] <= r.x0 and r.x1 <= xr[1]:
            pts.append(((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2))
    return pts


def main():
    doc = fitz.open(PDF)
    cal = calibrate(doc, TICKS)
    for k, v in cal.items():
        print(f"axes {k}: x {v[0]:.6f} units/pt, largest x tick residual {v[4]:.5f} pt" +
              (f"; y {v[2]:.6f} units/pt, largest y tick residual {v[5]:.5f} pt" if v[2] is not None else ""))
    rows = []
    for panel, spec in PANELS.items():
        fig = "Figure " + panel[0]
        page = doc[spec["page"] - 1]
        pts = rings(page, spec["fill"], spec["width"], spec["xr"])
        assert len(pts) == spec["n"], (panel, len(pts))
        ax_, bx_, ay_, by_, _, _ = cal[PANEL_AXES[panel]]
        for i, (x, y) in enumerate(pts, 1):
            row = dict(figure=fig, panel=panel, dot=i, group="", page=spec["page"], x_pt=x, y_pt=y,
                       x=ax_ * x + bx_, x_tol=PT_TOL * abs(ax_))
            if ay_ is not None:
                row.update(y=ay_ * y + by_, y_tol=PT_TOL * abs(ay_))
            else:
                row.update(y="", y_tol="")
            rows.append(row)
    for r in rows:   # 6B: category (1, 2, 3) of each dot = group of the box it sits on
        if r["panel"] == "6B":
            r["group"] = {1: "image-dominant", 2: "text-dominant", 3: "integrative"}[int(round(r["x"]))]
        elif r["panel"].startswith("5B"):
            r["group"] = r["panel"].split("-")[1]
    cols = ["figure", "panel", "dot", "group", "page", "x_pt", "y_pt", "x", "y", "x_tol", "y_tol"]
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6f}" if isinstance(v, float) else v) for k, v in r.items()})
    print(f"wrote {OUT.name}: {len(rows)} dots")


if __name__ == "__main__":
    main()
