"""Toy check of the 'temperature law' (proposal 03): train a two-tower model with the symmetric InfoNCE loss at a
fixed temperature T, then look at the scores q.x of class prompts over a corpus of fresh images:
  (a) is the free energy L_q = T ln mean_x exp(q.x/T) the same for every query?   (calibration => constant)
  (b) is the top of the tail bounded by L_q + T ln(N/n_y), and what is the hazard there in units of 1/T?
Image tower: linear map of 40 synthetic features (class latent + nuisance + noise), unit-normalised.
Text tower: one free vector per class, unit-normalised.  numpy only, Adam, manual gradients.
"""
import sys
import numpy as np

T = float(sys.argv[1]) if len(sys.argv) > 1 else 0.05
rng = np.random.default_rng(0)
C, FAM, dlat, dfeat, n = 1000, 50, 16, 40, 24
fam = rng.standard_normal((FAM, dlat))
lat = fam[np.arange(C) % FAM] + 0.7 * rng.standard_normal((C, dlat))
WITHIN = 0.55


def images(lab):
    m = lab.size
    f = np.zeros((m, dfeat))
    f[:, :dlat] = lat[lab] + WITHIN * rng.standard_normal((m, dlat))
    f[:, dlat:dlat + 8] = rng.standard_normal((m, 8))            # nuisance, unrelated to the class
    f[:, dlat + 8:] = 0.5 * rng.standard_normal((m, dfeat - dlat - 8))
    return f


def unit(a):
    nr = np.linalg.norm(a, axis=1, keepdims=True)
    return a / nr, nr


W = rng.standard_normal((n, dfeat)) * 0.1
E = rng.standard_normal((C, n)) * 0.1
params = [W, E]; mom = [np.zeros_like(p) for p in params]; var = [np.zeros_like(p) for p in params]
B, steps, lr = 500, 5000, 0.01
for step in range(1, steps + 1):
    lab = rng.choice(C, B, replace=False)
    f = images(lab)
    zi, ni = unit(f @ W.T); zt, nt = unit(E[lab])
    L = zi @ zt.T / T
    P1 = np.exp(L - L.max(1, keepdims=True)); P1 /= P1.sum(1, keepdims=True)
    P2 = np.exp(L - L.max(0, keepdims=True)); P2 /= P2.sum(0, keepdims=True)
    G = (P1 + P2 - 2 * np.eye(B)) / (2 * B)
    dzi = G @ zt / T; dzt = G.T @ zi / T
    dui = (dzi - zi * (zi * dzi).sum(1, keepdims=True)) / ni
    dut = (dzt - zt * (zt * dzt).sum(1, keepdims=True)) / nt
    gW = dui.T @ f; gE = np.zeros_like(E); gE[lab] = dut
    for p, g, m_, v_ in zip(params, (gW, gE), mom, var):
        m_ *= 0.9; m_ += 0.1 * g; v_ *= 0.999; v_ += 0.001 * g * g
        p -= lr * (m_ / (1 - 0.9 ** step)) / (np.sqrt(v_ / (1 - 0.999 ** step)) + 1e-8)

# ---- evaluation on a fresh corpus --------------------------------------------------------------------------------
per = 100
clab = np.repeat(np.arange(C), per); N = clab.size
X, _ = unit(images(clab) @ W.T)
Q, _ = unit(E)
S = Q @ X.T                                                       # (C, N)
acc = (np.argmax(S, axis=0) == clab).mean()
Lq = T * (np.log(np.exp((S - S.max(1, keepdims=True)) / T).mean(1)) + S.max(1) / T)
srt = -np.sort(-S, axis=1)[:, :1001]
med = np.median(S, axis=1)
print(f"T={T}: zero-shot accuracy={acc:.3f}; score sd over the corpus (mean over queries)={S.std(1).mean():.4f} = {S.std(1).mean()/T:.2f} T")
print(f" (a) free energy L_q: sd over queries = {Lq.std():.4f} = {Lq.std()/T:.2f} T   "
      f"[for scale: sd over queries of the median score = {med.std()/T:.2f} T, of the 10th best = {srt[:, 9].std()/T:.2f} T,"
      f" of the best = {srt[:, 0].std()/T:.2f} T]")
print(f" (b) (best - L_q)/T: mean={((srt[:, 0] - Lq)/T).mean():.2f}  max={((srt[:, 0] - Lq)/T).max():.2f}   bound ln(N/n_y)=ln C={np.log(C):.2f};"
      f"  (score at rank n_y - L_q)/T: mean={((srt[:, per - 1] - Lq)/T).mean():.2f}")
h1 = np.log(10) / (srt[:, 0] - srt[:, 9]); h2 = np.log(10) / (srt[:, 9] - srt[:, 99]); h3 = np.log(10) / (srt[:, 99] - srt[:, 999])
print(f"     hazard x T (median over queries): ranks 1-10: {np.median(h1)*T:.2f}   10-100: {np.median(h2)*T:.2f}   100-1000: {np.median(h3)*T:.2f}")
# count of rows above L_q + T z against the Markov envelope N exp(-z)
for z in (2.0, 4.0, 6.0):
    cnt = (S >= (Lq[:, None] + T * z)).sum(1)
    print(f"     rows with score >= L_q + {z:.0f}T: mean={cnt.mean():.1f}  max={cnt.max()}   envelope N e^-z = {N*np.exp(-z):.1f}")
