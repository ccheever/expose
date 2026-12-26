# Expose2-Astra on ARM64

This is the Rust baseline for the [first Laser S milestone](../llp/0170-expose2-astra.decision.md#first-laser-milestone).
A tiny supervisor boots directly in QEMU. An unprivileged task tries
to mute a single conversation. With the optional Exact host, that request
changes the state of a real [Contract view](./exact/app.contract). It has
no effect on any real notifications.

## Run

Use Python 3, Rust with rustup, and `qemu-system-aarch64` with the
`virt-8.2` machine. Ubuntu 24.04 packages the emulator in `qemu-system-arm`.
From the repository root, run

```sh
rustup target add aarch64-unknown-none-softfloat
python3 expose2-astra/check.py
```

This runs the policy unit tests, builds the freestanding release ELF with
Rust's linker, then boots three fresh VMs. The first can only observe. The
second receives a negative acknowledgement after delivery. The third has
a single successful use. The harness checks every serial response, the
EL0 read fault, a [virtual work budget](../llp/0170-expose2-astra.decision.md#performance-evidence)
and clean shutdown. Each process has a ten-second watchdog. No phone,
firmware, network service or Exact checkout is needed for these tests.

The ELF in `expose2-astra/target/aarch64-unknown-none-softfloat/release/virt`
is specific to QEMU. Never flash it to a phone.

## Exercise Exact

With [Exact](https://github.com/expo/exact) checked out at `../exact`
beside this repository, run

```sh
python3 expose2-astra/check.py --exact
```

Use the [tested revision](../docs/current-state.md#expose2-astra). The Exact
checkout selects its own Rust toolchain. The separate [host crate](./exact/)
uses local path dependencies, so its lockfile pins registry crates only.
The optional run builds the host, compiles the Contract, and boots one
more VM. CI runs the self-contained tests.

```text
Exact runner on host                 Expose2-Astra kernel (EL1)  task (EL0)
  publish two press handlers  ─────►  bind view and grant
                                      return IDs and epoch  ───► observe
                                      deny                  ◄─── mute all
                                      deny                  ◄─── wrong epoch
  dispatch press              ◄─────  spend grant           ◄─── mute thread
  verify both labels, ack     ─────►  return success        ───►
                                      deny                  ◄─── replay
                                      check fault           ◄─── read kernel
```

Only the host sees the full Exact tree. The test checks the same runner
generation and incarnation, a newer epoch, **Thread muted** and **Other
alerts on** before acknowledging the call. The test task is scripted.
Exact runs headlessly on the host. There is no AI model, guest display,
trusted consent UI or phone port in this experiment.

## Source map

- [Entry and traps](./src/bin/virt/entry.S), [memory permissions](./src/bin/virt/memory.rs)
  and [linker layout](./virt.ld) define the virtual board.
- [The supervisor](./src/bin/virt/main.rs) binds a [session](./src/lib.rs)
  to the [EL0 task](./src/bin/virt/agent.S). SVC 0 takes an operation in
  x0 (0 observe, 1 invoke), object in x1 and epoch in x2. x0 returns
  0 for success or 1 for denial. Observation returns the two IDs and
  epoch in x1–x3.
- [The test harness](./check.py) sends four little-endian 32-bit words
  over the virtual UART at boot (two IDs, epoch, granted ID or zero).
  Only an invocation receives a one-byte acknowledgement. This trusted
  test protocol is deliberately confined to the virtual board.
