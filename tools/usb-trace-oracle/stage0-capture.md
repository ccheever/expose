# Stage0 Capture Backend For LLP 0132

Stage0 cannot run the stock Android USB HAL, `dumpsys`, `logcat`, or binder
service discovery. For stock-vs-stage0 diffs, instrument the replay path to
emit a small tab-separated event stream instead of trying to reuse the Android
capture script.

## File

The replay writes:

```text
stage0/stage0-events.tsv
```

The decoder converts it with:

```sh
tools/usb-trace-oracle/decode.py --stage0 <bundle>/stage0/
```

Output:

```text
stage0/stage0-actions.txt
```

## Schema

Each non-comment line is tab-separated:

```text
<relative_ms> <class> <kind> <path> <value> <result> [detail]
```

Fields:

- `relative_ms`: milliseconds from the replay scenario start marker.
- `class`: one of `R`, `O`, `K`, `A`.
- `kind`: action kind, such as `sysfs.read`, `sysfs.write`, `ioctl`,
  `sleep`, `path.wait`, or `kernel.func`.
- `path`: sysfs path, device node, or kernel function name.
- `value`: value read/written, ioctl name, sleep duration, or placeholder.
- `result`: syscall result, observed state, or empty string.
- `detail`: optional free-form scrubbed detail.

Stage0 should emit only what it directly attempts or observes. `[A]` entries are
copied from `expected_divergences.txt` only when a stock dependency is known and
intentionally not replayed.

## Example

```text
0.000	R	sysfs.read	/sys/class/typec/port0/data_role	device	ok
4.000	R	sysfs.write	/sys/class/typec/port0/preferred_role	source	ok
8.000	O	path.wait	/sys/class/input/event0	present	ok
```

## Integration Points

For RC payloads, use the existing `expose-tool` metadata path or a small shell
helper to append events before and after each bounded read/write/wait. The event
stream is diagnostic only; failure to write it must not change the behavior of
the replayed USB sequence.
