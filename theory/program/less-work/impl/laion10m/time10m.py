#!/usr/bin/env python3
# Interleaved timing of arms whose indexes do not all fit in the page cache (LAION ~10M: 12.9 GB an index, 15 GB of RAM).
# lw.py time's protocol (impl/bench/README.md, gates/harness/TIMING.md: one worker per interpreter, slots of nq queries,
# arm order rotated each pass, calibration before and after each pass) with two changes:
#   - no page-in of whole indexes (lw.py reads every encoded file first: 26 GB for two 10M arms, which only evicts);
#   - every timed slot is preceded by an untimed run of the SAME slot on the same arm (same queries, kind and psi), so the
#     slot is timed on the pages it needs, whatever the other arm's slot evicted; the worker's major page faults are
#     counted for each warm-up and each timed slot (/proc/PID/stat), and the encoded files' residency is recorded after
#     each pass (resident.py). A timed slot with major faults read from disk: its time is not the CPU's alone.
# The output is lw.py's (bench/timings/NAME.json, _perq.npz, _summary.md via lw.summary), plus the fault counts.
#
#   python3 -I time10m.py time ARM [ARM ...] --out NAME [--passes 5] [--kinds text,image] [--psis auto|all|4,4.5]
#                              [--nq 1000] [--tol 0.05] [--max-redo 4] [--fault-max 100]
# A pass is kept when the calibration moved <= tol and no timed slot had more than --fault-max major faults.
# Takes TIME.lock and BUILD.lock (exclusive) itself, like lw.py time: never run it under `heavy`.
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bench"))
sys.path.insert(0, HERE)
import lw  # noqa: E402
from resident import report  # noqa: E402


def majflt(pid):
    with open(f"/proc/{pid}/stat") as f:
        s = f.read()
    return int(s[s.rindex(")") + 2:].split()[9])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["time"])
    ap.add_argument("arms", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--passes", type=int, default=5)
    ap.add_argument("--kinds", default=None)
    ap.add_argument("--psis", default="auto")
    ap.add_argument("--nq", type=int, default=1000)
    ap.add_argument("--tol", type=float, default=0.05)
    ap.add_argument("--max-redo", type=int, default=4)
    ap.add_argument("--fault-max", type=int, default=100)
    a = ap.parse_args()
    lw.pin_and_lock()  # re-executes under TIME.lock, BUILD.lock exclusive, core 3, one thread
    import numpy as np
    arms = [lw.Arm(s) for s in a.arms]
    data = lw.setup(arms)
    kinds = a.kinds.split(",") if a.kinds else lw.kinds_of(data)
    cnt = {(arm.label, k): lw.counts_of(arm, k) for arm in arms for k in kinds}
    psis = {}
    for k in kinds:
        if a.psis == "auto":
            s = set()
            for arm in arms:
                s |= lw.bracket(cnt[(arm.label, k)]["rows"], lw.TARGETS)
        elif a.psis == "all":
            s = set.intersection(*[{r["psi"] for r in cnt[(arm.label, k)]["rows"]} for arm in arms])
        else:
            s = {float(x) for x in a.psis.split(",")}
        psis[k] = sorted(s)
        lw.log(f"{k}: timing psi {psis[k]}")
    labels = [arm.label for arm in arms]
    by = {arm.label: arm for arm in arms}
    pid = {arm.label: arm.w.hello["pid"] for arm in arms}
    cal = lw.Calib()
    cal.run()
    ref = cal.run()
    store, kept, disc = {}, [], []
    done = tries = 0
    while done < a.passes and tries < a.passes + a.max_redo:
        tries += 1
        order = labels[done % len(labels):] + labels[:done % len(labels)]
        c0 = cal.run()
        t0 = time.time()
        res, probes, faults = {}, [], []
        for k in kinds:
            for p in psis[k]:
                for lb in order:
                    arm = by[lb]
                    kw = dict(path=arm.path, mask=arm.mask, data=arm.data, kind=k, mode="approx", psi=p)
                    f0 = majflt(pid[lb])
                    arm.w("warm", n=a.nq, **kw)
                    f1 = majflt(pid[lb])
                    res[(lb, k, p)] = np.array(arm.w("slot", nq=a.nq, **kw)["ns"], np.int64)
                    f2 = majflt(pid[lb])
                    faults.append(dict(arm=lb, kind=k, psi=p, warm=f1 - f0, slot=f2 - f1))
                probes.append(cal.probe())
        c1 = cal.run()
        mv, drift = lw.moved(c0, c1), lw.moved(ref, c1)
        worst = max(f["slot"] for f in faults)
        pas = dict(order=order, calib_before=c0, calib_after=c1, moved=mv, from_ref=drift, s=time.time() - t0,
                   probe_spread=max(probes) / min(probes) - 1, load1=os.getloadavg()[0], faults=faults,
                   worst_slot_faults=worst, resident={lb: report(by[lb].path) for lb in labels},
                   ok=mv <= a.tol and worst <= a.fault_max)
        lw.log(f"pass {done + 1} (try {tries}): {pas['s']:.0f}s, calibration moved {mv * 100:.1f}% ({drift * 100:.1f}% from the "
               f"reference); worst timed slot {worst} major faults; resident {pas['resident']}" + ("" if pas["ok"] else ": DISCARDED"))
        if pas["ok"]:
            done += 1
            kept.append(pas)
            for key, v in res.items():
                store.setdefault(key, []).append(v)
        else:
            disc.append(pas)
    rec = dict(name=a.out, cmd="time", argv=sys.argv, arms=[arm.desc() | dict(fingerprint=arm.fp) for arm in arms], data=data,
               kinds=kinds, psis=psis, nq=a.nq, passes=kept, discarded=disc, calib_ref=ref, tol=a.tol, fault_max=a.fault_max,
               complete=len(kept) >= a.passes,
               counts={f"{arm.label}|{k}": cnt[(arm.label, k)]["rows"] for arm in arms for k in kinds},
               design="slot-interleaved with a warm-up of each slot just before it is timed (time10m.py): per kind and psi, "
                      "for every arm in a rotated order, the slot's nq queries untimed then timed; major faults counted per slot",
               note="absolute times: this machine (shared 4-core VM), one thread pinned to core 3")
    for w in lw.WORKERS.values():
        w.close()
    if not kept:
        lw.save(a.out, rec, store)
        sys.exit("no pass kept (calibration or major faults): see the .json")
    lw.save(a.out, rec, store)
    print(lw.summary(a.out))
    print("\nmajor faults in timed slots (max over kept passes):")
    for k in kinds:
        for p in psis[k]:
            print(f"  {k} psi {p:g}: " + ", ".join(
                f"{lb} {max(f['slot'] for ps in kept for f in ps['faults'] if f['arm'] == lb and f['kind'] == k and f['psi'] == p)}"
                for lb in labels))


if __name__ == "__main__":
    main()
