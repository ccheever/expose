#!/home/ccheever/bench/android/tools/venv/bin/python
"""The comparison series for Expose's apps, with the Android list benchmark's
harness (~/bench/android/bin/bench.py): rounds of every scenario over every
app on one phone, the app order reversed each round (as its series.py), and
cold starts (as its cold.py, with a log pattern that takes hyphenated names).

  series-expose.py runs <device> <tag> [--rounds 3] [--apps a,b] [--scenarios fling,ladder]
  series-expose.py cold <device> <tag> [--n 10] [--apps a,b]
Results: ~/bench/android/results/<tag>/r<round>/<app>-<scenario>-1/ and <tag>/cold-<device>.json.
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util
spec = importlib.util.spec_from_file_location("bench_expose", os.path.join(os.path.dirname(os.path.abspath(__file__)), "bench-expose.py"))
be = importlib.util.module_from_spec(spec); spec.loader.exec_module(be)
bench = be.bench

ap = argparse.ArgumentParser()
ap.add_argument("what", choices=["runs", "cold"])
ap.add_argument("device"); ap.add_argument("tag")
ap.add_argument("--rounds", type=int, default=3)
ap.add_argument("--n", type=int, default=10)
ap.add_argument("--apps", default="easy-views,easy-compose,easy-exactcanvas,expose-easy")
ap.add_argument("--scenarios", default="fling")
a = ap.parse_args()
apps = a.apps.split(",")
if a.what == "runs":
    for r in range(1, a.rounds + 1):
        order = apps if r % 2 else list(reversed(apps))
        for sc in a.scenarios.split(","):
            scen, live = sc.split("+")[0], sc.endswith("+live")
            for app in order:
                t0 = time.time()
                try:
                    bench.run(app, scen, live, a.device, f"{a.tag}/r{r}")
                except Exception as e:
                    print(f"!! {app} {sc} r{r}: {e}")
                print(f"-- {a.device} r{r} {app} {sc} {time.time() - t0:.0f}s", flush=True)
else:
    out = {x: [] for x in apps}
    for r in range(a.n):
        for app in (apps if r % 2 == 0 else apps[::-1]):
            pkg, act, _ = bench.APPS[app]
            line = bench.ssh(f"~/bench-android/expose-cold.sh {a.device} {pkg} {act}", host=bench.host_of(a.device)).split()
            v = dict(zip(line[0::2], [int(x) if x.isdigit() else None for x in line[1::2]]))
            out[app].append(v); print(r, app, v, flush=True)
    os.makedirs(os.path.join(bench.HOME, "results", a.tag), exist_ok=True)
    json.dump(out, open(os.path.join(bench.HOME, "results", a.tag, f"cold-{a.device}.json"), "w"), indent=1)
