#!/home/ccheever/bench/android/tools/venv/bin/python
"""The Android list benchmark's harness (~/bench/android/bin/bench.py), with
Expose's apps registered beside the stacks it already measures. Same driver,
same Perfetto trace, same analysis, same phones and run locks; results land
in ~/bench/android/results/<tag>.

  bench-expose.py install expose-easy <apk> [--device S ...]
  bench-expose.py run expose-easy fling [--device S] [--tag T] [--live]
"""
import os, sys
sys.path.insert(0, os.path.expanduser("~/bench/android/bin"))
import bench  # noqa: E402

bench.APPS["expose-easy"] = ("dev.exact.easybench.expose", "dev.exact.expose.listbench.MainActivity", [])
bench.APPS["expose-heavy"] = ("dev.exact.listbench.expose", "dev.exact.expose.heavybench.MainActivity", [])

if __name__ == "__main__":
    bench.main()
