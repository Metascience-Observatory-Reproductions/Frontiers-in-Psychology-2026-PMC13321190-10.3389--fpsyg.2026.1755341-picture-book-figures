# Reproducing data in "Visual guidance patterns and comprehension mechanisms in children’s nonlinear picture book reading: an eye-tracking study" with a random number generator

**Summary**
- The plotted dots of Figures 4, 5 and 6 equal the output of MATLAB's default random stream after `rng(42)`: 470 dot positions reproduce (age in Figure 4, cross-AOI scanning frequency and comprehension score in Figure 5, comprehension score and sideways spread in Figure 6B), at 0.01 pt of page position.
- The recipes are short (code below): ages and cross-AOI scanning from `rand` and `randn`, a comprehension score that is a fitted linear function of them, and Figure 6B scores that are z-scored `randn` draws rescaled to Table 5's group means and SDs.
- The paper presents these as the measured data of 64 children: "Sixty-four children (72–95 months) read two Chinese nonlinear narrative picture books while their eye movements were recorded using Tobii Pro Spectrum (1,200 Hz)." (Abstract, Methods). It does not say any value was simulated.
- The Figure 6B group means and SDs equal the Table 5 values (16.2 (3.8), 18.7 (4.2), 21.8 (3.2)) to within the position resolution, about 1e-4 score points.

## Paper

Haoyu Sun, Xi Wang, Huangjia Chen. "Visual guidance patterns and comprehension mechanisms in children’s nonlinear picture book reading: an eye-tracking study". *Frontiers in Psychology* 17, article 1755341 (2026). DOI: [10.3389/fpsyg.2026.1755341](https://doi.org/10.3389/fpsyg.2026.1755341). Europe PMC: [PMC13321190](https://europepmc.org/article/PMC/PMC13321190).

## Important

Findings discussed in this README file are presented for informational purposes only. Nothing shown or expressed is intended to be an accusation of misconduct against any party, nor should be used in place of an independent investigation by responsible authorities. We believe the material included here is accurate; however, this material has not been independently verified, audited, or tested. We cannot and do not guarantee that it is error-free. Everything here is based on publicly available information, which may be incomplete or in error. Additional information, such as raw data or clarification by the authors, could affect the information presented and any concerns expressed. So far as we know, none of the authors involved in the production of this material have any financial conflicts of interest with the research or researchers discussed.

## Dataset

The values are the dots of three vector scatter plots in the article PDF: Figure 4 (A: age against path consistency index; B: age against cross-AOI saccades), Figure 5 (A: cross-AOI scanning frequency against comprehension score; B: the same dots split by age) and Figure 6B (box plots with the children's comprehension scores). Captions: Figure 5 "The predictive role of cross-AOI scanning frequency on comprehension performance. (A) Main effect of cross-AOI scanning. (B) Age moderation effect."; Figure 6 "Individual differences in reading patterns. (A) Reading pattern profiles. (B) Comprehension performance by pattern."

Data availability: "The raw data supporting the conclusions of this article will be made available by the authors, without undue reservation." Methods: "Analyses of eye movement data were made by Tobii Studio 3.4, statistical analyses by SPSS 27.0 or R 4.3, and visualizations by the ggplot2 package in R." The paper names no MATLAB or random-number step.

`extract_figure_points.py` reads every dot (an 8-segment ring in the PDF) and the axis ticks of its panel and writes `Frontiers-in-Psychology-2026-PMC13321190-10.3389--fpsyg.2026.1755341-picture-book-figures.csv`: 64 dots each in Figures 4A, 4B, 5A, 6B and 58 in Figure 5B (45 younger, 13 older), in page points and axis units.

## Finding

Two short programs, each starting from `rng(42)`, generate the plotted values. As MATLAB (it runs as it stands; Octave's own `randn` differs, see Technical notes):

```matlab
% Program 1: Figures 4 and 5 (the same 64 children)
rng(42);
n = 64;
u = rand(n, 1);                                   % age = 72 + 23 u months (Figure 4 x axes)
age = 72 + 23 * u;
x = min(max(42.8 + 12.4 * randn(n, 1), 22), 63);  % Figure 5 x: cross-AOI scanning frequency
e = randn(n, 1);
score = min(max(8.5568 + 0.166937 * x + 5.7764 * max(u, 0.1958) + 2.99002 * e, 11), 26);

% Program 2: Figure 6B
rng(42);
w = randn(n, 1);
sizes = [29 19 16]; means = [16.2 18.7 21.8]; sds = [3.8 4.2 3.2];
lower = [9 -Inf -Inf]; upper = [Inf 27 Inf];
z = @(v) (v - mean(v)) / std(v);
y6 = zeros(n, 1); category = zeros(n, 1); first = 0;
for g = 1:3
  i = first + (1:sizes(g));
  s = means(g) + sds(g) * z(w(i));
  y6(i) = means(g) + sds(g) * z(min(max(s, lower(g)), upper(g)));
  category(i) = g;
  first = first + sizes(g);
end
x6 = category + 0.1 * (rand(n, 1) - 0.5);          % sideways spread of the dots
```

- **Ages (Figure 4 x axes, 128 dots).** `72 + 23 u`; the dots are not drawn in child order, so `replay.py` pairs them with the generated ages by rank.
- **Figure 5, cross-AOI scanning frequency (x).** `42.8 + 12.4 z` with `z = randn(64,1)` read right after the 64 `rand` draws, clipped to 22-63. Drawing order is child order. 58 dots lie between the bounds and reproduce; 6 sit exactly on a bound (4 at 22, 2 at 63) and are listed but not claimed.
- **Figure 5, comprehension score (y).** A linear function of the clipped x, of `max(u, 0.1958)` (an age floor of about 76.5 months) and of the next 64 `randn` draws, clipped to 11-26. **Its five constants are fitted to the dots** (`checks.py`, observation 2); 55 unclipped dots then agree to 0.0001 points, while shuffled draws miss by 4.6 or more. 9 dots sit on a bound and are not claimed.
- **Figure 5B** plots the same children (58 of 64): each dot equals its Figure 5A dot (nearest dot, then the generated values).
- **Figure 6B, scores (y).** Per group, `M + SD * zscore(randn draws)` (n = 29, 19, 16 in order from `randn(64,1)`), a bound applied (lower 9 for the image-dominant group, upper 27 for the text-dominant group; fitted) and the result z-scored and rescaled again, so each group has exactly the mean and SD of Table 5.
- **Figure 6B, sideways spread (x).** `category + 0.1 (u - 0.5)`, with `u = rand(64,1)` read right after the `randn` draws.

Run `python replay.py`; it prints, per panel, the reproduced dots and ends with:

`470 of 470 claimed dot positions reproduced (tolerance 0.01 pt of page position).`

`octave --no-gui --quiet replay.m` prints `470 of 470 claimed dot positions reproduced in MATLAB/Octave.`

## Published vs generated values

Published values are read from the PDF (no printed precision) and converted with the axis ticks. First and last dots of each series; `compare.csv` has all 500 cells.

<table>
<tr><th>Figure, quantity</th><th>dot</th><th>published</th><th>generated</th><th>diff</th></tr>
<tr><td>5A: cross-AOI scanning, times/min (x)</td><td>1</td><td>33.392</td><td>33.391</td><td>8.10e-05</td></tr>
<tr><td>5A: cross-AOI scanning, times/min (x)</td><td>2</td><td>44.015</td><td>44.015</td><td>9.88e-05</td></tr>
<tr><td>5A: cross-AOI scanning, times/min (x)</td><td>3</td><td>32.265</td><td>32.265</td><td>6.34e-05</td></tr>
<tr><td>5A: cross-AOI scanning, times/min (x)</td><td>62</td><td>31.456</td><td>31.456</td><td>7.34e-05</td></tr>
<tr><td>5A: cross-AOI scanning, times/min (x)</td><td>63</td><td>43.226</td><td>43.226</td><td>9.04e-05</td></tr>
<tr><td>5A: cross-AOI scanning, times/min (x)</td><td>64</td><td>39.697</td><td>39.697</td><td>1.59e-04</td></tr>
<tr><td>5A: comprehension score (y)</td><td>1</td><td>13.132</td><td>13.132</td><td>-5.47e-05</td></tr>
<tr><td>5A: comprehension score (y)</td><td>2</td><td>18.821</td><td>18.821</td><td>5.26e-06</td></tr>
<tr><td>5A: comprehension score (y)</td><td>3</td><td>17.114</td><td>17.114</td><td>8.90e-06</td></tr>
<tr><td>5A: comprehension score (y)</td><td>62</td><td>21.186</td><td>21.186</td><td>-5.18e-05</td></tr>
<tr><td>5A: comprehension score (y)</td><td>63</td><td>21.339</td><td>21.339</td><td>-6.80e-06</td></tr>
<tr><td>5A: comprehension score (y)</td><td>64</td><td>16.133</td><td>16.133</td><td>-2.63e-05</td></tr>
<tr><td>6B: comprehension score (y)</td><td>1</td><td>14.197</td><td>14.197</td><td>6.25e-05</td></tr>
<tr><td>6B: comprehension score (y)</td><td>2</td><td>20.139</td><td>20.139</td><td>5.98e-05</td></tr>
<tr><td>6B: comprehension score (y)</td><td>3</td><td>20.599</td><td>20.599</td><td>5.76e-05</td></tr>
<tr><td>6B: comprehension score (y)</td><td>62</td><td>24.515</td><td>24.515</td><td>5.85e-05</td></tr>
<tr><td>6B: comprehension score (y)</td><td>63</td><td>19.757</td><td>19.757</td><td>7.21e-05</td></tr>
<tr><td>6B: comprehension score (y)</td><td>64</td><td>19.986</td><td>19.986</td><td>4.83e-05</td></tr>
<tr><td>6B: sideways spread (category units, x)</td><td>1</td><td>1.004</td><td>1.004</td><td>3.39e-06</td></tr>
<tr><td>6B: sideways spread (category units, x)</td><td>2</td><td>0.964</td><td>0.964</td><td>6.58e-06</td></tr>
<tr><td>6B: sideways spread (category units, x)</td><td>3</td><td>1.030</td><td>1.030</td><td>9.30e-06</td></tr>
<tr><td>6B: sideways spread (category units, x)</td><td>62</td><td>3.032</td><td>3.032</td><td>3.52e-06</td></tr>
<tr><td>6B: sideways spread (category units, x)</td><td>63</td><td>3.036</td><td>3.036</td><td>4.94e-06</td></tr>
<tr><td>6B: sideways spread (category units, x)</td><td>64</td><td>2.951</td><td>2.951</td><td>6.79e-06</td></tr>
<tr><td>4A: age (dots ranked by age) in months (x)</td><td>1</td><td>72.473</td><td>72.473</td><td>-3.74e-05</td></tr>
<tr><td>4A: age (dots ranked by age) in months (x)</td><td>2</td><td>72.791</td><td>72.791</td><td>-2.50e-05</td></tr>
<tr><td>4A: age (dots ranked by age) in months (x)</td><td>3</td><td>73.040</td><td>73.040</td><td>-2.96e-05</td></tr>
<tr><td>4A: age (dots ranked by age) in months (x)</td><td>62</td><td>94.210</td><td>94.210</td><td>1.14e-04</td></tr>
<tr><td>4A: age (dots ranked by age) in months (x)</td><td>63</td><td>94.301</td><td>94.300</td><td>6.16e-05</td></tr>
<tr><td>4A: age (dots ranked by age) in months (x)</td><td>64</td><td>94.308</td><td>94.308</td><td>1.12e-04</td></tr>
</table>

## Figure overlays

Red ring: published point the generator reproduces; black `+`: the generated value; grey ring: not reproduced (a dot held at an axis bound).

![Figure 4: 128 of 128 points reproduced](overlays/figure_4_overlay.png)

Figure 4 of Sun et al. 2026 (CC BY 4.0), with markers added.

![Figure 5: 118 of 122 points reproduced](overlays/figure_5_overlay.png)

Figure 5 of Sun et al. 2026 (CC BY 4.0), with markers added.

![Figure 6: 64 of 64 points reproduced](overlays/figure_6_overlay.png)

Figure 6 of Sun et al. 2026 (CC BY 4.0), with markers added.

## Supporting observations

`python checks.py` prints all numbers under the same numbers.

1. **Controls.** Over start positions 0-598 words of the seed-42 stream, only the true one reproduces the 58 free x dots (the next best reproduces 1). For seeds 0-199 with the same program, 3 seeds reproduce at least one of them (most for any seed other than 42: 2; seed 42: 58).
2. **Score fit.** The fitted line leaves 0.00008 points over 55 dots (their SD is 3.203); with shuffled noise draws 4.60-6.14; without the age floor 0.637.
3. **Figure 5A annotation.** The dots give r = 0.5446 (the figure says "r = 0.54") and p = 3.29e-06; 4 dots at x = 22, 2 at 63, 6 at score 11, 3 at 26.
4. **Table 5 and Figure 6B.** The group means and SDs of the 29, 19 and 16 dots equal the printed values to 6.4e-05 (means) and 8.7e-06 (SDs); a real sample does not usually have a mean and SD exactly equal to two-decimal numbers. The text says "F (2, 61) = 15.84" and "Cohen’s d = 1.32"; the same ANOVA from Table 5's means, SDs and n (and from the dots) gives F = 11.39, η² = 0.272, d = 1.55. That does not depend on the generator.
5. **Figures 5 and 6B do not plot the same scores.** Means 18.076 and 18.342; 3 of 64 values in common within 0.01.
6. **Ages.** Figure 4A dots span 72.47-94.31 months (mean 82.74, SD 6.91); the text gives "an average of 78.24 months (standard deviation: 6.96 months)".
7. **Figure 4 correlations.** The dots give r = 0.670 (A) and 0.608 (B), as the figure labels say (0.67, 0.61). The text gives "a correlation coefficient of r = 0.45, p < 0.001" for Figure 4B, and Table 3 gives 0.48 and 0.45.
8. **Figure 5B groups.** Younger dots (n = 45) have generated ages 72.5-86.1 months, older dots (n = 13) 90.6-94.3; 6 children (87.2-90.1) are not drawn. The legend says "Younger (72-81 mo)" and "Older (86-95 mo)"; the text says 72 ~ 78 and 85 ~ 95 months.
9. **Table 5 x values.** Figure 5A x mean 41.96; Table 5's size-weighted cross-AOI saccade mean 40.42 (possibly another measure).
10. **Figure 4 scores.** Not reproduced; see below.

## Not explained

- **Figure 4 y values (128 dots).** They correlate with age (r = 0.67 and 0.61), but no 64-draw block of `rand` or `randn` in the first 2,400 words matches their residual (largest |correlation| 0.48; observation 10). They may use another draw order or generator, or be measured values.
- **Constants.** The five score constants, the age floor and the two Figure 6B bounds are fitted, not derived; the exact original code is unknown.
- **R versus MATLAB.** The paper names R and ggplot2 for the figures; the matching stream is MATLAB's, and the paper does not mention MATLAB.

## Open checks

- Whether the raw data offered "on request" match Figures 4-6.
- Tables 1-5 were not tested against any generator beyond observations 4 and 9.
- An earlier version of the work (thesis, preprint) was not searched for.

## Technical notes

- MATLAB's `rand` and `randn` read the same 32-bit Mersenne Twister words. `rand(64,1)` uses 128 words, so the `randn` draws start at word 128 (the screen's `matlab:normal` position 63). Program 2's `randn(64,1)` uses 130 words, so its `rand` starts at word 130 (`numpy_legacy:uniform` position 65).
- `replay.py` rebuilds `randn` (256-layer ziggurat) on the raw words of `RandomState(42)`; `replay.m` does so in Octave from `mt19937_seed42_state.txt` and uses MATLAB's own `randn` in MATLAB.
- Tolerance: 0.01 pt of page position per panel (axis ticks fit to 0.0007 pt). The screen's replay kit reports 0 of 152 because it uses a float32 tolerance for PDF dots.

## Status

- Found with `rngdetect` version 0.1.0 (Europe PMC PDF screen, 2026-11-20).
- Reviewer verdict: *pending*.
- The authors and the journal have not been contacted.
- The repository documents a reproducible numerical match and does not establish how or why the values entered the paper.

## About this reproduction

> This repository documents one paper. A short script reproduces values that the paper
> presents as data or results exactly from a standard random-number generator with a
> well-known seed. The scripts are self-contained (NumPy, and MATLAB/GNU Octave or R where the
> authors probably used that language), so you do not need to trust any detection tool: run
> them and compare the output with the published values.
>
> The match was replayed independently and reviewed against the paper's text. The scripts and
> this write-up were prepared with AI assistance (Claude Sonnet 5.5); `replay.py` fails unless every
> cell it reports as reproduced equals the published value, and any published cell that does
> not reproduce is listed under "Not explained".
>
> **Reading it.** A reproduced column shows that the published numbers equal a generator's
> output. It does not show how they got there. There can be innocent explanations, such as a
> placeholder table left in by mistake, a disclosed simulation we missed, or undisclosed
> anonymisation. The sections above state what the paper says about the values and what is
> still unexplained.

<!-- rngdetect-kit:start -->
## Generator details

Every block the `rngdetect` screen matched in this paper, with the call that regenerates it.
`rngdetect_replay_kit/` replays each block in a fresh session and checks it cell by cell against the
published values (`published_values.csv` gives each value's sheet and cell). The kit is
written automatically from the screen's fits and covers only those blocks; the sections above
cover the rest of the reproduction.

| block | where | Python (NumPy) | MATLAB / R | stream positions | values reproduced |
|---|---|---|---|---|---|
| F1B1 | https://pmc-oa-opendata.s3.amazonaws.com/PMC13321190.1/PMC13321190.1.pdf [page 10], x 'p10-fam4' | `matlab:normal`, seed 42, value = `202.17479106327383 + 40.76711590608705 * draw` | — | 73–109 | 0 of 27 |
| F1B2 | https://pmc-oa-opendata.s3.amazonaws.com/PMC13321190.1/PMC13321190.1.pdf [page 10], x 'p10-fam4' | `matlab:normal`, seed 42, value = `202.17457497757871 + 40.76718411366781 * draw` | — | 63–71 | 0 of 8 |
| F1B3 | https://pmc-oa-opendata.s3.amazonaws.com/PMC13321190.1/PMC13321190.1.pdf [page 10], x 'p10-fam5' | `matlab:normal`, seed 42, value = `409.4637501355518 + 40.99480893592905 * draw` | — | 77–86 | 0 of 8 |
| F2B1 | https://pmc-oa-opendata.s3.amazonaws.com/PMC13321190.1/PMC13321190.1.pdf [page 11], x 'p11-fam4' | `np.random.seed(42)`, then `354.70191557192413 + 5.359305900528014 * np.random.random_sample(94)` | `rng(42)`, then `354.70191557192413 + 5.359305900528014 * rand(94, 1)` | 65–93 | 0 of 28 |
| F2B2 | https://pmc-oa-opendata.s3.amazonaws.com/PMC13321190.1/PMC13321190.1.pdf [page 11], x 'p11-fam4' | `np.random.seed(42)`, then `354.70191557192413 + 5.359305900528014 * np.random.random_sample(93)` | `rng(42)`, then `354.70191557192413 + 5.359305900528014 * rand(93, 1)` | 65–92 | 0 of 27 |
| F2B3 | https://pmc-oa-opendata.s3.amazonaws.com/PMC13321190.1/PMC13321190.1.pdf [page 11], x 'p11-fam4' | `np.random.seed(42)`, then `408.29387443227694 + 5.359241562024147 * np.random.random_sample(113)` | `rng(42)`, then `408.29387443227694 + 5.359241562024147 * rand(113, 1)` | 94–112 | 0 of 17 |
| F2B4 | https://pmc-oa-opendata.s3.amazonaws.com/PMC13321190.1/PMC13321190.1.pdf [page 11], x 'p11-fam4' | `np.random.seed(42)`, then `461.8857715100091 + 5.3595354324323505 * np.random.random_sample(129)` | `rng(42)`, then `461.8857715100091 + 5.3595354324323505 * rand(129, 1)` | 113–128 | 0 of 14 |
| F2B5 | https://pmc-oa-opendata.s3.amazonaws.com/PMC13321190.1/PMC13321190.1.pdf [page 11], x 'p11-fam4' | `np.random.seed(42)`, then `408.29387443227694 + 5.359241562024147 * np.random.random_sample(113)` | `rng(42)`, then `408.29387443227694 + 5.359241562024147 * rand(113, 1)` | 99–112 | 0 of 13 |
| F2B6 | https://pmc-oa-opendata.s3.amazonaws.com/PMC13321190.1/PMC13321190.1.pdf [page 11], x 'p11-fam4' | `np.random.seed(42)`, then `461.8858608898006 + 5.3593557676495625 * np.random.random_sample(129)` | `rng(42)`, then `461.8858608898006 + 5.3593557676495625 * rand(129, 1)` | 118–128 | 0 of 10 |

- **Stream positions** are 0-based draws after seeding. A block starting at position *k* takes
  the values that follow the first *k* draws; the code draws through the block's last position
  and keeps the block's slice (see `replay.py`).
- **Consecutive blocks.** Blocks under one seed whose positions follow on from each other are
  consistent with one run of the generator drawing them in order.
- **Normal draws** count standard-normal values (NumPy's legacy polar method, generated in pairs).
- **MATLAB.** `rng(seed); rand` gives the same stream as NumPy's `RandomState(seed).random_sample`;
  `rng('default')` is seed 5489. `replay.m` runs in MATLAB and in GNU Octave (Octave loads the
  MT19937 state file).
<!-- rngdetect-kit:end -->

## Files

| file | contents |
|---|---|
| `README.md` | this write-up |
| `Frontiers-in-Psychology-2026-PMC13321190-10.3389--fpsyg.2026.1755341-picture-book-figures.csv` | dots read from the PDF (page points and axis units) |
| `extract_figure_points.py` | reads the dots and axis ticks from `sources/10.3389--fpsyg.2026.1755341.pdf` |
| `replay.py` | NumPy replay; writes `compare.csv`; exits non-zero on any mismatch |
| `replay.m`, `mt19937_seed42_state.txt` | the same in MATLAB / GNU Octave |
| `compare.csv` | published, generated, diff, tolerance for every compared cell |
| `checks.py` | controls, fits and comparisons with the paper's statistics |
| `make_overlays.py`, `overlays/` | overlay figures |
| `requirements.txt` | Python dependencies |
| `rngdetect_replay_kit/` | the `rngdetect` replay kit: `published_values.csv` (each matched value with its sheet and cell), `replay.py`, `replay.m` (MATLAB/Octave), and the `compare.csv` they write |

## Run

```
pip install -r requirements.txt
python replay.py
python checks.py
octave --no-gui --quiet replay.m
python make_overlays.py
cd rngdetect_replay_kit && python replay.py && octave --no-gui --quiet replay.m
```

**Funding stated** (Funding). "The author(s) declared that financial support was not received for this work and/or its publication."
