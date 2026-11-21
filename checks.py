"""Consistency checks on the plotted dots of Figures 4-6 (see README.md, "Supporting observations").
Needs the points file (extract_figure_points.py) and replay.py; scipy for the tests.  Run: python checks.py"""
import csv

import numpy as np
from scipy import stats

import replay as R

P = R.read_points()
A = R.figure_4_5()
B = R.figure_6()
xs = lambda panel, key: np.array([r[key] for r in P[panel]])


def head(n, text):
    print(f"\n{n}. {text}")


head(1, "Control: other stream positions and seeds do not reproduce Figure 5A's x values")
tol = np.array([r["x_tol"] for r in P["5A"]])
pub_x = xs("5A", "x")
unclipped = (A["x_raw"] > R.X_LO) & (A["x_raw"] < R.X_HI)
free = (pub_x > R.X_LO + 0.01) & (pub_x < R.X_HI - 0.01)       # dots not held at a bound
print(f"   {int(free.sum())} of 64 dots lie strictly between the bounds 22 and 63 and are the ones counted below")
hits = {}
for start in range(0, 600, 2):                       # start of randn(64), in 32-bit words
    s = R.Stream()
    s.pos = start
    g = np.clip(R.X_MEAN + R.X_SD * s.randn(64), R.X_LO, R.X_HI)
    hits[start] = int(np.sum((np.abs(g - pub_x) <= tol) & free))
best = sorted(hits.items(), key=lambda kv: -kv[1])
print(f"   word offsets 0-598 (step 2), seed 42: best offset {best[0][0]} reproduces {best[0][1]} of {int(free.sum())} dots; "
      f"the next best offset reproduces {best[1][1]}")
hits = []
for seed in range(0, 200):
    s = R.Stream(seed)
    s.rand(64)
    g = np.clip(R.X_MEAN + R.X_SD * s.randn(64), R.X_LO, R.X_HI)
    hits.append(int(np.sum((np.abs(g - pub_x) <= tol) & free)))
print(f"   seeds 0-199 with the same program: {sum(h >= 1 for h in hits)} seeds reproduce at least one of them "
      f"(seed 42: {hits[42]}; most of any other seed: {max(h for i, h in enumerate(hits) if i != 42)})")

head(2, "Figure 5A score (y): five constants fitted to the dots, checked against 55 unclipped dots")
y = xs("5A", "y")
m = (y > R.Y_LO + 5e-4) & (y < R.Y_HI - 5e-4)
s = R.Stream(); u = s.rand(64); s.randn(64); e = s.randn(64)
X = np.c_[np.ones(64), A["x"], np.maximum(u, R.SCORE_T), e]
co = np.linalg.lstsq(X[m], y[m], rcond=None)[0]
print(f"   refit of the four linear constants: {np.round(co, 5).tolist()} "
      f"(replay.py uses {[R.SCORE_A, R.SCORE_X, R.SCORE_U, R.SCORE_E]}), age floor u = {R.SCORE_T} "
      f"(= {72 + 23 * R.SCORE_T:.2f} months)")
print(f"   largest |dot - fit| over {int(m.sum())} dots: {np.abs(y[m] - X[m] @ co).max():.5f} score points; "
      f"standard deviation of the dots themselves: {y[m].std():.3f}")
rng = np.random.RandomState(0)
shuf = [np.abs(y[m] - (lambda Z: Z @ np.linalg.lstsq(Z[m], y[m], rcond=None)[0])(
    np.c_[np.ones(64), A["x"], np.maximum(u, R.SCORE_T), rng.permutation(e)])[m]).max() for _ in range(20)]
print(f"   same fit with the noise draws shuffled: largest residual {min(shuf):.2f} to {max(shuf):.2f} (20 shuffles)")
print(f"   without the age floor (linear age term): largest residual "
      f"{np.abs(y[m] - np.c_[np.ones(64), A['x'], u, e][m] @ np.linalg.lstsq(np.c_[np.ones(64), A['x'], u, e][m], y[m], rcond=None)[0]).max():.3f}")

head(3, "Figure 5A against its own annotation (beta = 0.45***, r = 0.54, p < 0.001)")
r, p = stats.pearsonr(pub_x, y)
lr = stats.linregress(pub_x, y)
print(f"   dots: r = {r:.4f}, p = {p:.2e}, slope {lr.slope:.4f} score points per time/min, intercept {lr.intercept:.3f}; "
      f"mean x {pub_x.mean():.2f}, sd {pub_x.std(ddof=1):.2f}; mean score {y.mean():.2f}, sd {y.std(ddof=1):.2f}")
print(f"   dots at the x bounds: {int(np.sum(np.isclose(pub_x, 22, atol=2e-3)))} at 22, "
      f"{int(np.sum(np.isclose(pub_x, 63, atol=2e-3)))} at 63; at the y bounds: "
      f"{int(np.sum(np.isclose(y, 11, atol=2e-3)))} at 11, {int(np.sum(np.isclose(y, 26, atol=2e-3)))} at 26 "
      f"(x outside 22-63 would be {int(np.sum(~unclipped))} of 64 dots before clipping)")

head(4, "Figure 6B group means and SDs against Table 5 'Total score' (16.2 (3.8), 18.7 (4.2), 21.8 (3.2))")
yy = xs("6B", "y")
lo = 0
groups = []
for name, n, mean, sd, _, _ in R.GROUPS:
    seg = yy[lo:lo + n]
    groups.append(seg)
    lo += n
    print(f"   {name:15s} n = {n}: mean {seg.mean():.5f}, sd {seg.std(ddof=1):.5f}  "
          f"(Table 5: {mean} ({sd}); differences {seg.mean() - mean:+.1e}, {seg.std(ddof=1) - sd:+.1e})")
F, pF = stats.f_oneway(*groups)
ss_b = sum(len(g) * (g.mean() - yy.mean()) ** 2 for g in groups)
d = (groups[2].mean() - groups[0].mean()) / np.sqrt(((len(groups[0]) - 1) * groups[0].var(ddof=1) +
                                                    (len(groups[2]) - 1) * groups[2].var(ddof=1)) /
                                                   (len(groups[0]) + len(groups[2]) - 2))
print(f"   one-way ANOVA on the dots: F(2, 61) = {F:.2f}, p = {pF:.1e}, eta^2 = {ss_b / ((yy - yy.mean()) ** 2).sum():.3f}, "
      f"Cohen's d (integrative vs image-dominant) = {d:.2f}   (paper: F = 15.84, eta^2 = 0.34, d = 1.32)")
t5s = [(n, m_, sd_) for _, n, m_, sd_, _, _ in R.GROUPS]
gm = sum(n * m_ for n, m_, _ in t5s) / 64
ssb = sum(n * (m_ - gm) ** 2 for n, m_, _ in t5s)
ssw = sum((n - 1) * sd_ ** 2 for n, _, sd_ in t5s)
sp = np.sqrt(((29 - 1) * 3.8 ** 2 + (16 - 1) * 3.2 ** 2) / (29 + 16 - 2))
print(f"   the same ANOVA from the printed Table 5 means, SDs and n: F(2, 61) = {(ssb / 2) / (ssw / 61):.2f}, "
      f"eta^2 = {ssb / (ssb + ssw):.3f}, Cohen's d = {(21.8 - 16.2) / sp:.2f}")
resid = [abs(g.mean() - m_) for g, (_, _, m_, _, _, _) in zip(groups, R.GROUPS)]
print(f"   largest |sample mean - printed mean| = {max(resid):.1e} score points (dot position resolution about 1e-4)")

head(5, "Figure 5 and Figure 6B do not plot the same 64 scores")
a_sorted, b_sorted = np.sort(y), np.sort(yy)
print(f"   Figure 5A scores: mean {y.mean():.3f}, sd {y.std(ddof=1):.3f}, range {y.min():.0f}-{y.max():.0f}; "
      f"Figure 6B scores: mean {yy.mean():.3f}, sd {yy.std(ddof=1):.3f}, range {yy.min():.2f}-{yy.max():.2f}; "
      f"median |sorted difference| {np.median(np.abs(a_sorted - b_sorted)):.2f}, "
      f"values common to both (within 0.01): {sum(np.min(np.abs(b_sorted - v)) < 0.01 for v in a_sorted)} of 64")

head(6, "Ages (Figure 4 x axes) against the text (range 72-95 months, mean 78.24, SD 6.96)")
age = np.concatenate([xs("4A", "x")])
print(f"   Figure 4A: min {age.min():.2f}, max {age.max():.2f}, mean {age.mean():.2f}, sd {age.std(ddof=1):.2f}; "
      f"Figure 4B identical to 4A within {np.abs(np.sort(xs('4B', 'x')) - np.sort(age)).max():.1e} months")
print(f"   share of the 64 children aged 72-84 months: {int(np.sum(age < 85))}; aged 85-95: {int(np.sum(age >= 85))} "
      f"(text, Results 3.3: path consistency 'for children aged 72-84 months' versus '85-95 months')")

head(7, "Figure 4 correlations against the captions drawn in the figure and the text")
for panel, label in (("4A", "path consistency index (figure: r = 0.67; text and Table 3: r = 0.48)"),
                     ("4B", "cross-AOI saccades (figure: r = 0.61; text and Table 3: r = 0.45)")):
    rr, pp = stats.pearsonr(xs(panel, "x"), -xs(panel, "y_pt"))      # page y runs downwards
    print(f"   {panel} {label}: dots give r = {rr:.3f}, p = {pp:.1e}")

head(8, "Figure 5B: the same dots, split by age (legend: Younger 72-81, Older 86-95 months)")
cmp_rows = list(csv.DictReader(open(R.HERE / "compare.csv")))
child_of = {}
for row in cmp_rows:
    if row["figure"] == "Figure 5B" and row["quantity"].startswith("cross"):
        child_of[(row["quantity"].split("; ")[1], row["dot"])] = int(row["child"])
for grp in ("younger", "older"):
    kids = [child_of[(grp, r["dot"])] for r in P["5B-" + grp]]
    ages = A["age"][np.array(kids) - 1]
    px = np.array([r["x"] for r in P["5B-" + grp]])
    py = np.array([r["y"] for r in P["5B-" + grp]])
    rr = stats.pearsonr(px, py)[0]
    print(f"   {grp:8s} n = {len(kids)}: generated ages {ages.min():.1f}-{ages.max():.1f} months; "
          f"r(x, score) = {rr:.2f}; slope {np.polyfit(px, py, 1)[0]:.3f}")
shown = sorted(child_of.values())
missing = [i for i in range(1, 65) if i not in shown]
print(f"   {len(shown)} of 64 children are drawn in Figure 5B; the {len(missing)} not drawn have generated ages "
      f"{np.round(np.sort(A['age'][np.array(missing) - 1]), 1).tolist()}")
print(f"   text (Results 3.4): 'younger children (72 ~ 78 months)' and 'older children (85 ~ 95 months)'; "
      f"simple slopes beta = 0.32 and 0.58")

head(9, "Figure 5A x values (cross-AOI scanning, times/min) against Table 5 'Cross-AOI saccades (per min)'")
t5 = [(29, 32.5, 8.6), (19, 42.1, 10.2), (16, 52.8, 9.8)]
wm = sum(n * m_ for n, m_, _ in t5) / 64
print(f"   Table 5 weighted mean {wm:.2f}; Figure 5A dots mean {pub_x.mean():.2f} (generator: 42.8 + 12.4 z before clipping; "
      f"mean of the 64 raw draws {A['x_raw'].mean():.2f}, sd {A['x_raw'].std(ddof=1):.2f})")

head(10, "Figure 4 y values (not reproduced): best match of the scores, after removing the age trend, to rand / randn draws")
order = np.argsort(A["age"])
for panel in ("4A", "4B"):
    pts = sorted(P[panel], key=lambda r: r["x"])
    yv = np.empty(64)
    for rank, i in enumerate(order):
        yv[i] = -pts[rank]["y_pt"]                                   # child i's score, in (flipped) page points
    keep = yv > yv.min() + 0.05                                       # drop dots held at the lower bound
    Xl = np.c_[np.ones(64), A["age"]]
    res = (yv - Xl @ np.linalg.lstsq(Xl[keep], yv[keep], rcond=None)[0])[keep]
    best = {}
    for kind in ("rand", "randn"):
        top = (0, 0)
        for start in range(0, 2400, 2):                              # start of a 64-draw block, in 32-bit words
            s = R.Stream()
            s.pos = start
            v = s.rand(64) if kind == "rand" else s.randn(64)
            c = abs(np.corrcoef(res, v[keep])[0, 1])
            top = max(top, (c, start))
        best[kind] = top
    print(f"   {panel}: {int(keep.sum())} dots above the bound, correlation with age {np.corrcoef(yv[keep], A['age'][keep])[0, 1]:.2f}; "
          f"largest |correlation| of the residual with any 64-draw block: rand {best['rand'][0]:.2f} (word {best['rand'][1]}), "
          f"randn {best['randn'][0]:.2f} (word {best['randn'][1]}); a reproduced block would give about 1.00")
