# Runs the measurement's jobs on cores 0, 1, 2 (one process a core, one thread each), in priority order, each when its
# inputs exist; skips a job whose output exists, so it can be restarted after a container restart.
#   nohup python3 queue.py > WORK/queue.log &
import os, subprocess, sys, time
from fvn_common import WORK, OUT, FLAT_SIZES, NEST_SIZES, acc_path

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
CORES = [0, 1, 2]
SEEDS = [0, 1, 2]


def accs(d, s, tags):
    return [acc_path(d, t, s) for t in tags]


jobs = []   # (name, argv, needs, produces)
for d in ("laion", "yahoo", "glove"):
    for s in SEEDS:
        tags = [f"flat_pc{m}" for m in FLAT_SIZES] + [f"nest_pc{m}" for m in NEST_SIZES]
        jobs.append((f"acc {d} {s}", ["acc.py", d, str(s)], [], lambda d=d, s=s, tags=tags: accs(d, s, tags)))
for d in ("laion", "yahoo", "glove"):
    for s in SEEDS:
        for m in (31, 125):
            jobs.append((f"N {d} {s} {m}", ["arm_nest.py", d, str(s), str(m)],
                         lambda d=d, s=s, m=m: accs(d, s, ["flat_pc2000", f"nest_pc{m}"]), lambda d=d, s=s, m=m: [f"{OUT}/N_{d}_s{s}_{m}.csv"]))
        jobs.append((f"F {d} {s}", ["arm_flat.py", d, str(s)],
                     lambda d=d, s=s: accs(d, s, [f"flat_pc{m}" for m in FLAT_SIZES]), lambda d=d, s=s: [f"{OUT}/F_{d}_s{s}.csv"]))


def done(j):
    return all(os.path.exists(p) for p in j[3]())


def ready(j):
    return all(os.path.exists(p) for p in (j[2]() if callable(j[2]) else j[2]))


class Adopted:
    """a job of an earlier queue still running: poll() by pid"""
    def __init__(self, pid):
        self.pid = pid; self.returncode = None

    def poll(self):
        try:
            os.kill(self.pid, 0)
            if open(f"/proc/{self.pid}/stat").read().split()[2] == "Z":
                raise OSError
            return None
        except OSError:
            self.returncode = "?"
            return 0


def heavy(j):
    return j[0].startswith("N ") and j[0].endswith(" 31")


running = {}   # core -> (job, Popen)
started = set()
byname = {j[0]: j for j in jobs}
for pid in os.listdir("/proc"):
    if not pid.isdigit():
        continue
    try:
        cmd = open(f"/proc/{pid}/cmdline").read().split("\0")
    except OSError:
        continue
    scr = [i for i, a in enumerate(cmd) if a in ("arm_nest.py", "arm_flat.py", "acc.py")]
    if not scr:
        continue
    i = scr[0]; a = cmd[i:]
    nm = {"arm_nest.py": "N", "arm_flat.py": "F", "acc.py": "acc"}[a[0]] + " " + " ".join(x for x in a[1:] if x)
    core = min(os.sched_getaffinity(int(pid)))
    if nm in byname:
        running[core] = (byname[nm], Adopted(int(pid))); started.add(nm)
        print(time.strftime("%H:%M:%S"), "adopted", nm, "on core", core, flush=True)
MAX_HEAVY = 2
while True:
    for c, (j, p) in list(running.items()):
        if p.poll() is not None:
            print(time.strftime("%H:%M:%S"), "finished", j[0], "rc", p.returncode, flush=True)
            del running[c]
    pending = [j for j in jobs if j[0] not in started and not done(j)]
    if not pending and not running:
        print(time.strftime("%H:%M:%S"), "all done", flush=True); break
    for c in CORES:
        if c in running:
            continue
        for j in pending:
            if j[0] in started or not ready(j):
                continue
            if heavy(j) and sum(heavy(x) for x, _ in running.values()) >= MAX_HEAVY:
                continue
            started.add(j[0])
            log = open(f"{WORK}/{j[0].replace(' ', '_')}.log", "a")
            p = subprocess.Popen(["taskset", "-c", str(c), sys.executable] + j[1], cwd=HERE, env=ENV, stdout=log, stderr=subprocess.STDOUT)
            running[c] = (j, p)
            print(time.strftime("%H:%M:%S"), "core", c, "started", j[0], flush=True)
            break
    time.sleep(10)
