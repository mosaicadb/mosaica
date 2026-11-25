# /usr/bin/time -v stand-in (not installed here): runs a command, then prints its wall time and peak RSS to stderr.
# usage: python3 timev.py CMD [ARGS...]
import resource, subprocess, sys, time
t = time.time()
r = subprocess.run(sys.argv[1:])
ru = resource.getrusage(resource.RUSAGE_CHILDREN)
print(f"Elapsed (wall clock) {time.time() - t:.1f} s; Maximum resident set size {ru.ru_maxrss / 1024 / 1024:.2f} GiB; "
      f"user {ru.ru_utime:.0f} s sys {ru.ru_stime:.0f} s", file=sys.stderr)
sys.exit(r.returncode)
