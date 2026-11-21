% Regenerate the plotted dots of Figures 4, 5 and 6 of Sun, Wang & Chen (Frontiers in Psychology 2026,
% doi 10.3389/fpsyg.2026.1755341) from MATLAB's random stream after rng(42), and compare them with the
% published dot positions listed in compare.csv (written by replay.py).
% Runs in MATLAB (rand / randn after rng(42)) and in GNU Octave (rand and randn rebuilt below from the
% Mersenne Twister state in mt19937_seed42_state.txt, because Octave's own randn is a different algorithm).
1;

function [z, pos] = zig_randn(words, pos, n)
  R = 3.6541528853610088; M = 2^52;
  v = R * exp(-R^2 / 2) + sqrt(pi / 2) * erfc(R / sqrt(2));
  w = zeros(1, 256); k = zeros(1, 256); f = zeros(1, 256);
  x1 = R; w(256) = x1 / M; f(256) = exp(-0.5 * x1 * x1);
  k(1) = floor(x1 * f(256) / v * M); w(1) = v / f(256) / M; f(1) = 1;
  for i = 255:-1:2
    x = sqrt(-2 * log(v / x1 + f(i + 1)));
    k(i + 1) = floor(x / x1 * M); w(i) = x / M; f(i) = exp(-0.5 * x * x);
    x1 = x;
  end
  k(2) = 0;
  z = zeros(n, 1);
  for j = 1:n
    while true
      a = words(pos + 1); b = words(pos + 2); pos = pos + 2;
      layer = mod(floor(b / 2^24) + 1, 256) + 1;
      q = (floor(a / 8) * 2^24 + mod(b, 2^24)) - 2^52;
      x = q * w(layer);
      if abs(q) < k(layer), break; end
      if layer == 1
        while true
          [u1, pos] = u53(words, pos); [u2, pos] = u53(words, pos);
          xx = -log(u1) / R; yy = -log(u2);
          if yy + yy >= xx * xx, break; end
        end
        if q > 0, x = R + xx; else, x = -(R + xx); end
        break
      end
      [u, pos] = u53(words, pos);
      if f(layer) + u * (f(layer - 1) - f(layer)) < exp(-0.5 * x * x), break; end
    end
    z(j) = x;
  end
end

function [u, pos] = u53(words, pos)
  a = floor(words(pos + 1) / 32); b = floor(words(pos + 2) / 64); pos = pos + 2;
  u = (a * 67108864 + b) / 9007199254740992;
end

function [u, pos] = zig_rand(words, pos, n)
  u = zeros(n, 1);
  for j = 1:n, [u(j), pos] = u53(words, pos); end
end

function out = mt_words(mt, nwords)
  N = 624; Mo = 397; MASK = uint64(4294967295);
  out = zeros(nwords, 1); got = 0;
  while got < nwords
    for i = 1:N
      i1 = mod(i, N) + 1; im = mod(i + Mo - 1, N) + 1;
      y = bitor(bitand(mt(i), uint64(2147483648)), bitand(mt(i1), uint64(2147483647)));
      nxt = bitxor(mt(im), bitshift(y, -1));
      if bitand(y, uint64(1)), nxt = bitxor(nxt, uint64(2567483615)); end
      mt(i) = nxt;
    end
    for i = 1:N
      y = mt(i);
      y = bitxor(y, bitshift(y, -11));
      y = bitxor(y, bitand(bitand(bitshift(y, 7), MASK), uint64(2636928640)));
      y = bitxor(y, bitand(bitand(bitshift(y, 15), MASK), uint64(4022730752)));
      y = bitxor(y, bitshift(y, -18));
      got = got + 1;
      if got > nwords, break; end
      out(got) = double(y);
    end
  end
end

function z = zscore1(v)
  z = (v - mean(v)) / std(v);        % sample standard deviation (n - 1)
end

% ---------------------------------------------------------------- the two programs
N = 64;
score_a = 8.5568; score_x = 0.166937; score_u = 5.7764; score_e = 2.99002; score_t = 0.1958;
sizes = [29 19 16]; means = [16.2 18.7 21.8]; sds = [3.8 4.2 3.2]; lower = [9 -Inf -Inf]; upper = [Inf 27 Inf];

if exist('OCTAVE_VERSION', 'builtin')
  st = load('mt19937_seed42_state.txt');
  words = mt_words(uint64(st(1:624)), 3000);
  pos = 0;
  [u, pos] = zig_rand(words, pos, N);                    % Figure 4/5 program: rand, randn, randn
  [x_raw, pos] = zig_randn(words, pos, N);
  [e, pos] = zig_randn(words, pos, N);
  pos = 0;
  [w, pos] = zig_randn(words, pos, N);                   % Figure 6 program: randn, rand
  [jit, pos] = zig_rand(words, pos, N);
else
  rng(42); u = rand(N, 1); x_raw = randn(N, 1); e = randn(N, 1);
  rng(42); w = randn(N, 1); jit = rand(N, 1);
end

x = min(max(42.8 + 12.4 * x_raw, 22), 63);
y = min(max(score_a + score_x * x + score_u * max(u, score_t) + score_e * e, 11), 26);
age = 72 + 23 * u;
y6 = zeros(N, 1); cat6 = zeros(N, 1); lo = 0;
for g = 1:3
  idx = lo + (1:sizes(g));
  seg = means(g) + sds(g) * zscore1(w(idx));
  y6(idx) = means(g) + sds(g) * zscore1(min(max(seg, lower(g)), upper(g)));
  cat6(idx) = g;
  lo = lo + sizes(g);
end
x6 = cat6 + 0.1 * (jit - 0.5);
[~, order] = sort(age);                                  % Figure 4: dots paired with children by rank

% ---------------------------------------------------------------- compare with compare.csv
fid = fopen('compare.csv', 'r'); fgetl(fid);
ok = 0; n = 0; bad = 0;
while true
  ln = fgetl(fid);
  if ~ischar(ln), break; end
  f = strsplit(ln, ',');
  fig = f{1}; q = f{2}; child = str2double(f{4}); pub = str2double(f{5});
  tol = str2double(f{8}); claimed = str2double(f{9}); dot = str2double(f{3});
  if strcmp(fig, 'Figure 6B')
    if ~isempty(strfind(q, 'score')), gen = y6(dot); else, gen = x6(dot); end
  elseif strncmp(fig, 'Figure 4', 8)
    gen = age(child);
  else
    if ~isempty(strfind(q, '(x)')), gen = x(child); else, gen = y(child); end
  end
  hit = abs(pub - gen) <= tol;
  if claimed, n = n + 1; ok = ok + hit; end
  if ~hit, bad = bad + 1; end
end
fclose(fid);
fprintf('\n%d of %d claimed dot positions reproduced in MATLAB/Octave.\n', ok, n);
if bad > 0, exit(1); end
