"""Overlay the generated values on Figures 4, 5 and 6 of the article PDF.

For each figure: left, the figure as published; right, the same crop with
  - a red ring around every dot that replay.py reproduces (at least one coordinate; the coordinates that are
    held at an axis bound are not claimed),
  - a black + at the generated value, drawn at the dot's own position on the other axis,
  - a grey ring around every dot with nothing reproduced,
  - a label on each reproduced group with the draws and constants.

Writes overlays/figure_4_overlay.png, figure_5_overlay.png and figure_6_overlay.png.
Needs PyMuPDF, NumPy and matplotlib; run replay.py first (it writes compare.csv).
"""
import csv
from pathlib import Path

import fitz
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
PDF = HERE / "sources" / "10.3389--fpsyg.2026.1755341.pdf"
POINTS = HERE / "Frontiers-in-Psychology-2026-PMC13321190-10.3389--fpsyg.2026.1755341-picture-book-figures.csv"
OUT = HERE / "overlays"
ZOOM = 6          # render scale (pixels per pt)

# figure -> (page, crop rectangle in pt, panels drawn, title text, labels)
FIGURES = {
    "Figure 4": dict(page=9, crop=(48, 68, 540, 287), panels=["4A", "4B"],
                     ring_pt=8.6, what="age (x axes)", gen="MATLAB rng(42); rand(64,1)",
                     labels={"4A and 4B": ("age = 72 + 23 u", "u = rand(64,1), draws 1-64")}),
    "Figure 5": dict(page=10, crop=(48, 70, 548, 294), panels=["5A", "5B-younger", "5B-older"],
                     ring_pt=8.2, what="x and score", gen="MATLAB rng(42); rand, randn, randn",
                     labels={"5A and 5B": ("x = 42.8 + 12.4 z, bounds 22-63", "z = randn draws 1-64 after rand(64,1)"),
                             "score": ("8.557 + 0.1669 x + 5.776 max(u, 0.196) + 2.990 z2, bounds 11-26",
                                       "z2 = randn draws 65-128")}),
    "Figure 6": dict(page=11, crop=(296, 70, 548, 312), panels=["6B"],
                     ring_pt=6.0, what="scores and sideways spread", gen="MATLAB rng(42); randn(64,1); rand(64,1)",
                     labels={"score": ("M + SD z-score of randn(64,1), by group", "draws 1-29, 30-48, 49-64"),
                             "spread": ("category + 0.1 (u - 0.5)", "u = rand(64,1) after the randn draws")}),
}


def render(page, clip):
    pix = page.get_pixmap(matrix=fitz.Matrix(ZOOM, ZOOM), clip=clip)
    return np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, pix.n)[..., :3]


def main():
    OUT.mkdir(exist_ok=True)
    pts = {}
    for r in csv.DictReader(open(POINTS)):
        pts.setdefault(r["panel"], []).append(r)
    cal = {}                                  # axis units -> pt, per axes (the 5B panels share their axes)
    axes_of = lambda p: "5B" if p.startswith("5B") else p
    for p, rows in pts.items():
        a = axes_of(p)
        cal.setdefault(a, [[], [], [], []])
        cal[a][0] += [float(r["x"]) for r in rows]
        cal[a][1] += [float(r["x_pt"]) for r in rows]
        if rows[0]["y"] != "":
            cal[a][2] += [float(r["y"]) for r in rows]
            cal[a][3] += [float(r["y_pt"]) for r in rows]
    fit = {a: (np.polyfit(v[0], v[1], 1), np.polyfit(v[2], v[3], 1) if v[2] else None) for a, v in cal.items()}

    # compare.csv: key (figure panel, group, dot) -> {"x": (generated, ok, claimed), "y": ...}
    gen, diff_pt = {}, {}
    for r in csv.DictReader(open(HERE / "compare.csv")):
        panel = r["figure"].split()[1]                                   # 4A, 5A, 5B, 6B
        group = r["quantity"].split("; ")[1] if "; " in r["quantity"] else ""
        axis = "x" if "(x)" in r["quantity"] else "y"
        pub, g, tol = float(r["published"]), float(r["generated"]), float(r["tolerance"])
        key = (panel + ("-" + group if group else ""), int(r["dot"]))
        gen.setdefault(key, {})[axis] = (g, abs(pub - g) <= tol, r["claimed"] == "1")
        pt_per_unit = abs(fit[panel][0][0] if axis == "x" else fit[panel][1][0])
        if r["claimed"] == "1":
            diff_pt.setdefault(r["figure"].split()[1][0], []).append(abs(pub - g) * pt_per_unit)

    doc = fitz.open(PDF)
    for fig, spec in FIGURES.items():
        page = doc[spec["page"] - 1]
        clip = fitz.Rect(*spec["crop"])
        img = render(page, clip)
        red, grey, plus = [], [], []
        for panel in spec["panels"]:
            ax_fit, ay_fit = fit[axes_of(panel)]
            for r in pts[panel]:
                x_pt, y_pt = float(r["x_pt"]), float(r["y_pt"])
                g = gen.get((panel, int(r["dot"])), {})
                gx, gy = g.get("x"), g.get("y")
                hit = [c for c in (gx, gy) if c and c[2] and c[1]]
                (red if hit else grey).append((x_pt, y_pt))
                px = ax_fit[0] * gx[0] + ax_fit[1] if gx and gx[2] else x_pt
                py = ay_fit[0] * gy[0] + ay_fit[1] if gy and gy[2] and ay_fit is not None else y_pt
                if hit:
                    plus.append((px, py))
        maxdiff = max(diff_pt[fig[-1]])
        n_all = len(red) + len(grey)

        w_in = 9.0
        h_in = w_in * clip.height / clip.width + 1.5
        k = w_in * 72 / clip.width                        # display points per pt of page
        fig_, axs = plt.subplots(1, 2, figsize=(2 * w_in, h_in), dpi=120)
        for ax in axs:
            ax.imshow(img, extent=[clip.x0, clip.x1, clip.y1, clip.y0], interpolation="lanczos")
            ax.set_xlim(clip.x0, clip.x1)
            ax.set_ylim(clip.y1, clip.y0)
            ax.axis("off")
        axs[0].set_title(f"{fig} as published", fontsize=12)
        axs[1].set_title(f"{fig}: {len(red)} of {n_all} dots reproduced ({spec['what']}) by {spec['gen']}", fontsize=10)
        ax = axs[1]
        ring = (k * spec["ring_pt"]) ** 2
        if grey:
            ax.scatter(*zip(*grey), s=ring, facecolors="none", edgecolors="0.4", linewidths=1.3)
        ax.scatter(*zip(*red), s=ring, facecolors="none", edgecolors="#d62728", linewidths=1.3)
        ax.scatter(*zip(*plus), s=(k * spec["ring_pt"] * 0.8) ** 2, marker="+", color="black", linewidths=1.1)
        notes = [f"{panel}: {label[0]} ({label[1]})" for panel, label in spec["labels"].items() if label]
        handles = [Line2D([], [], ls="", marker="o", mfc="none", mec="#d62728", label="published dot, reproduced"),
                   Line2D([], [], ls="", marker="+", color="black", label="generated value"),
                   Line2D([], [], ls="", marker="o", mfc="none", mec="0.4",
                          label="published dot, not reproduced (held at an axis bound)")]
        fig_.legend(handles=handles, loc="lower center", ncol=3, fontsize=10, frameon=False, bbox_to_anchor=(0.5, 0.0))
        fig_.text(0.5, 0.115, "   |   ".join(notes), ha="center", fontsize=8.5, color="#a01010")
        fig_.text(0.5, 0.075, f"largest |published - generated| in this figure: {maxdiff:.4f} pt of page position "
                  f"(tolerance 0.01 pt)", ha="center", fontsize=8.5, color="0.3")
        fig_.subplots_adjust(left=0.005, right=0.995, top=0.93, bottom=0.2, wspace=0.02)
        fig_.savefig(OUT / f"{fig.lower().replace(' ', '_')}_overlay.png")
        plt.close(fig_)
    print("wrote", sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
