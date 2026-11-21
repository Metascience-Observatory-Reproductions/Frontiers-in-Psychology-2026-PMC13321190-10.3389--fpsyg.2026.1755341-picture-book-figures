"""Regenerate the plotted dots of Figures 4, 5 and 6 of Sun, Wang & Chen, "Visual guidance patterns and
comprehension mechanisms in children's nonlinear picture book reading: an eye-tracking study",
Frontiers in Psychology 17 (2026), https://doi.org/10.3389/fpsyg.2026.1755341, from MATLAB's random
stream after rng(42) (the Mersenne Twister seeded with 42; rand and randn share its 32-bit words).

Two short programs (see README.md) each start from rng(42):
  Figure 4 / 5 program: age = rand(64,1); x = randn(64,1); e = randn(64,1)
  Figure 6 program:     w = randn(64,1); jitter = rand(64,1)
This script rebuilds those draws in plain NumPy and compares every plotted dot with the generated
value, in axis units, with a tolerance of 0.01 pt of page position.

MATLAB's randn has no public specification, so it is re-implemented below on the raw 32-bit words of
the Mersenne Twister (NumPy's legacy RandomState supplies them): ziggurat with 256 layers, as in
MATLAB.  replay.m uses MATLAB's own rand / randn.

Run:  python replay.py     (NumPy only; exits non-zero unless every claimed cell reproduces)
Writes compare.csv.  Needs the points file written by extract_figure_points.py.
"""
import csv
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
POINTS = HERE / "Frontiers-in-Psychology-2026-PMC13321190-10.3389--fpsyg.2026.1755341-picture-book-figures.csv"
SEED = 42
N = 64                                   # children
# Figure 6B groups: name, n, mean, sd (Table 5 "Total score"), lower and upper bound applied before the final z-scoring
GROUPS = [("image-dominant", 29, 16.2, 3.8, 9.0, np.inf), ("text-dominant", 19, 18.7, 4.2, -np.inf, 27.0),
          ("integrative", 16, 21.8, 3.2, -np.inf, np.inf)]
X_MEAN, X_SD, X_LO, X_HI = 42.8, 12.4, 22.0, 63.0     # Figure 5 x axis: cross-AOI scanning frequency
Y_LO, Y_HI = 11.0, 26.0                               # Figure 5 y axis: comprehension score (bounds)
JITTER = 0.1                                          # Figure 6B: category + 0.1 * (rand - 0.5)
# Figure 5 score: SCORE_A + SCORE_X * x + SCORE_U * max(rand, SCORE_T) + SCORE_E * e, clipped to [11, 26]
# (these five constants are fitted to the plotted dots; checks.py reproduces the fit)
SCORE_A, SCORE_X, SCORE_U, SCORE_E, SCORE_T = 8.5568, 0.166937, 5.7764, 2.99002, 0.1958

# ---------------------------------------------------------------- MATLAB rand / randn on MT19937
R_TAIL = 3.6541528853610088        # start of the ziggurat tail (Marsaglia & Tsang, 256 layers)


def _ziggurat_tables():
    M = 2.0 ** 52
    v = R_TAIL * math.exp(-R_TAIL ** 2 / 2) + math.sqrt(math.pi / 2) * math.erfc(R_TAIL / math.sqrt(2))
    w, k, f = [0.0] * 256, [0.0] * 256, [0.0] * 256
    x1 = R_TAIL
    w[255], f[255] = x1 / M, math.exp(-0.5 * x1 * x1)
    k[0], w[0], f[0] = int(x1 * f[255] / v * M), v / f[255] / M, 1.0
    for i in range(254, 0, -1):
        x = math.sqrt(-2 * math.log(v / x1 + f[i + 1]))
        k[i + 1], w[i], f[i] = int(x / x1 * M), x / M, math.exp(-0.5 * x * x)
        x1 = x
    k[1] = 0.0
    return w, k, f


class Stream:
    """MATLAB's default generator after rng(seed): rand(n) and randn(n) read the same 32-bit words in turn."""

    def __init__(self, seed=SEED, n_words=4000):
        self.words = [int(v) for v in np.random.RandomState(seed).randint(0, 2 ** 32, size=n_words, dtype=np.uint32)]
        self.pos = 0
        self.tables = _ziggurat_tables()

    def _next(self):
        self.pos += 1
        return self.words[self.pos - 1]

    def _u53(self):
        a, b = self._next() >> 5, self._next() >> 6
        return (a * 67108864.0 + b) / 9007199254740992.0

    def rand(self, n):
        return np.array([self._u53() for _ in range(n)])

    def randn(self, n):
        w, k, f = self.tables
        out = np.empty(n)
        for j in range(n):
            while True:
                a, b = self._next(), self._next()
                layer = ((b >> 24) + 1) & 255
                q = (((a >> 3) << 24) | (b & 0xFFFFFF)) - 2 ** 52
                x = q * w[layer]
                if abs(q) < k[layer]:
                    break
                if layer == 0:                                   # tail
                    while True:
                        xx, yy = -math.log(self._u53()) / R_TAIL, -math.log(self._u53())
                        if yy + yy >= xx * xx:
                            break
                    x = (R_TAIL + xx) if q > 0 else -(R_TAIL + xx)
                    break
                if f[layer] + self._u53() * (f[layer - 1] - f[layer]) < math.exp(-0.5 * x * x):
                    break
            out[j] = x
        return out


def zscore(v):
    return (v - v.mean()) / v.std(ddof=1)


def figure_4_5():
    s = Stream()
    u = s.rand(N)                                                       # age = 72 + 23 * u months
    x_raw = X_MEAN + X_SD * s.randn(N)
    e = s.randn(N)
    x = np.clip(x_raw, X_LO, X_HI)
    y_raw = SCORE_A + SCORE_X * x + SCORE_U * np.maximum(u, SCORE_T) + SCORE_E * e
    return dict(age=72 + 23 * u, x=x, x_raw=x_raw, y=np.clip(y_raw, Y_LO, Y_HI), y_raw=y_raw)


def figure_6():
    s = Stream()
    w = s.randn(N)
    y, lo = np.empty(N), 0
    for _, n, mean, sd, lower, upper in GROUPS:
        seg = mean + sd * zscore(w[lo:lo + n])
        y[lo:lo + n] = mean + sd * zscore(np.clip(seg, lower, upper))
        lo += n
    cat = np.repeat([1, 2, 3], [g[1] for g in GROUPS])
    return dict(y=y, x=cat + JITTER * (s.rand(N) - 0.5), cat=cat)


def read_points():
    rows = {}
    for r in csv.DictReader(open(POINTS)):
        rows.setdefault(r["panel"], []).append({k: (float(v) if k in ("x", "y", "x_pt", "y_pt", "x_tol", "y_tol") and v != "" else v)
                                                for k, v in r.items()})
    return rows


def build_rows(P):
    """Every compared cell: figure, quantity, dot, child, published, generated, tolerance, claimed, note."""
    a, b = figure_4_5(), figure_6()
    out = []

    def add(fig, quantity, dot, child, pub, gen, tol, bound=None, note=""):
        out.append(dict(figure=fig, quantity=quantity, dot=dot, child=child, published=pub, generated=gen,
                        tolerance=tol, claimed=0 if bound else 1, note=bound or note))

    # Figure 5A: dot i is child i (drawing order = data order); x and score
    for r in P["5A"]:
        i = int(r["dot"]) - 1
        add("Figure 5A", "cross-AOI scanning frequency (x)", r["dot"], i + 1, r["x"], a["x"][i], r["x_tol"],
            bound="held at the bound 22 or 63" if a["x_raw"][i] <= X_LO or a["x_raw"][i] >= X_HI else None)
        add("Figure 5A", "comprehension score (y)", r["dot"], i + 1, r["y"], a["y"][i], r["y_tol"],
            bound="held at the bound 11 or 26" if a["y_raw"][i] <= Y_LO or a["y_raw"][i] >= Y_HI else None)
    # Figure 5B: the same children; each dot is paired with the nearest Figure 5A dot (axis units)
    xa = np.array([r["x"] for r in P["5A"]])
    ya = np.array([r["y"] for r in P["5A"]])
    for r in P["5B-younger"] + P["5B-older"]:
        i = int(np.argmin(np.hypot(xa - r["x"], ya - r["y"])))
        grp = r["group"]
        add("Figure 5B", f"cross-AOI scanning frequency (x); {grp}", r["dot"], i + 1, r["x"], a["x"][i], r["x_tol"],
            bound="held at the bound 22 or 63" if a["x_raw"][i] <= X_LO or a["x_raw"][i] >= X_HI else None,
            note="paired with the nearest Figure 5A dot")
        add("Figure 5B", f"comprehension score (y); {grp}", r["dot"], i + 1, r["y"], a["y"][i], r["y_tol"],
            bound="held at the bound 11 or 26" if a["y_raw"][i] <= Y_LO or a["y_raw"][i] >= Y_HI else None,
            note="paired with the nearest Figure 5A dot")
    # Figure 4: x = age in months; the dots are not drawn in child order, so pair them by rank
    for panel in ("4A", "4B"):
        pts = sorted(P[panel], key=lambda r: r["x"])
        order = np.argsort(a["age"])
        for r, i in zip(pts, order):
            add(f"Figure {panel}", "age in months (x)", r["dot"], int(i) + 1, r["x"], a["age"][i], r["x_tol"],
                note="paired by rank (both sorted)")
    # Figure 6B: score (y) and the sideways spread (x) of dot i, drawn in group order
    for r in P["6B"]:
        i = int(r["dot"]) - 1
        add("Figure 6B", "comprehension score (y)", r["dot"], i + 1, r["y"], b["y"][i], r["y_tol"])
        add("Figure 6B", "sideways spread (x)", r["dot"], i + 1, r["x"], b["x"][i], r["x_tol"])
    return out


def main():
    P = read_points()
    rows = build_rows(P)
    for r in rows:
        d = r["published"] - r["generated"]
        r["diff"] = "0" if d == 0 else f"{d:.2e}"
        r["ok"] = abs(d) <= r["tolerance"]
    cols = ["figure", "quantity", "dot", "child", "published", "generated", "diff", "tolerance", "claimed", "note"]
    with open(HERE / "compare.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({**r, "published": f"{r['published']:.6f}", "generated": repr(float(r["generated"])),
                        "tolerance": f"{r['tolerance']:.2e}"})
    ok_all = n_all = 0
    groups = {}
    for r in rows:
        groups.setdefault((r["figure"], r["quantity"].split(";")[0]), []).append(r)
    for (fig, q), rs in groups.items():
        claimed = [r for r in rs if r["claimed"]]
        bound = [r for r in rs if not r["claimed"]]
        k = sum(r["ok"] for r in claimed)
        extra = f"; {sum(r['ok'] for r in bound)} of {len(bound)} held at a bound equal the bound" if bound else ""
        print(f"{fig:10s} {q:36s} {k:3d} of {len(claimed):3d} claimed dots reproduced "
              f"(largest |diff| {max(abs(r['published'] - r['generated']) for r in claimed):.5f}){extra}")
        ok_all += k
        n_all += len(claimed)
    print(f"\n{ok_all} of {n_all} claimed dot positions reproduced (tolerance 0.01 pt of page position).")
    sys.exit(0 if ok_all == n_all and all(r["ok"] for r in rows if not r["claimed"]) else 1)


if __name__ == "__main__":
    main()
