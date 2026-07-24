# Stock-KMI kernel-module qualification fixtures

<!-- @ref LLP 0137#stock-kmi-kernel-module-contract — qualification must cover real autoload and preserved MODULE_SIG_PROTECT behavior -->

These fixtures exercise two kernel-side qualification boundaries: the Stage0
construction-time autoload seal against a real `request_module()` path, and the
preserved Android GKI protected-export policy with unsigned positive and
negative controls.

- `expose_stock_kmi_autoload_trigger.ko` synchronously requests
  `expose_stock_kmi_autoload_target` from its `module_init` function and exposes
  the request return code through the read-only `request_result` parameter.
- `expose_stock_kmi_autoload_target.ko` sets the read-only `init_marker`
  parameter to `324508639` only when its init function actually runs.
- `expose_stock_kmi_unsigned_control.ko` is the positive control: an unsigned
  module with no exports or explicit kernel-API calls. A successful insertion,
  live `/proc/modules` entry, and `module_load` trace prove that its init
  function returned successfully. It intentionally exports no novel symbol
  because the generated Android GKI export policy, rather than module
  initialization, could reject such a symbol.
- `expose_stock_kmi_protected_export.ko` intentionally exports
  `rfkill_alloc`, the protected export whose denial is already evidenced in
  LLP 0114. A qualifying `CONFIG_MODULE_SIG_PROTECT=y` kernel with
  `CONFIG_RFKILL=m` and `rfkill_alloc` in its generated protected-export list
  must reject it.

## Host-static check

Run:

```sh
scripts/test-stock-kmi-request-module-fixture.sh
scripts/test-stock-kmi-signature-policy-fixture.sh
```

This is the default test used by host verification. It only reads the fixture
sources and checks the contract-bearing source structure. It does not compile
or load a kernel module, invoke QEMU, use `adb`/`fastboot`, or access a device.

A host-static pass proves that the real-path fixtures are present and
reviewable. It does not prove kernel behavior.

## Optional build-only check

With a configured Linux kernel build tree:

```sh
EXPOSE_STOCK_KMI_KERNEL_BUILD=/path/to/kernel/build \
  scripts/test-stock-kmi-request-module-fixture.sh --build

EXPOSE_STOCK_KMI_KERNEL_BUILD=/path/to/kernel/build \
  scripts/test-stock-kmi-signature-policy-fixture.sh --build
```

The script copies the sources into a temporary directory and runs the kernel's
external-module build there. The shared Kbuild selects only the two autoload
fixtures by default and selects only the two Android-GKI signature fixtures
when the signature-policy script opts in. This avoids a built-in `rfkill`
configuration on an unrelated host kernel turning the autoload build check into
a duplicate-export check. No module is loaded on the host.

## Optional QEMU qualification

The QEMU mode requires:

- an x86_64 kernel image and the exact configured build tree that produced it;
- `CONFIG_MODULES=y`, userspace module-helper support, procfs, sysfs, devtmpfs,
  tmpfs, tracefs plus the `module:module_request` event, a `ttyS0` console,
  and script execution;
- `CONFIG_STATIC_USERMODEHELPER=n`, because the fixture specifically exercises
  the `kernel.modprobe` path;
- `CONFIG_MODULE_SIG_FORCE=n`, unless the operator extends the temporary build
  step to sign both fixture modules with a key trusted by the guest;
- a statically linked BusyBox with `sh`, `mount`, `insmod`, and `poweroff`;
- `qemu-system-x86_64`, `cpio`, `gzip`, `make`, and `timeout`.

Run:

```sh
EXPOSE_STOCK_KMI_KERNEL_BUILD=/path/to/kernel/build \
EXPOSE_STOCK_KMI_KERNEL_IMAGE=/path/to/kernel/build/arch/x86/boot/bzImage \
EXPOSE_STOCK_KMI_BUSYBOX=/path/to/static/busybox \
EXPOSE_STOCK_KMI_QEMU_BIN=qemu-system-x86_64 \
  scripts/test-stock-kmi-request-module-fixture.sh --qemu
```

The script builds the modules and a disposable initramfs in a temporary
directory, then performs two fresh TCG-only guest boots:

1. **Negative control:** `kernel.modprobe` is set and read back as
   `/sbin/modprobe`. Loading the trigger must invoke the guest helper and load
   the target while the trigger's init function is in progress.
2. **Sealed control:** `kernel.modprobe` is emptied and read back before the
   trigger is inserted. Loading the trigger must not invoke the helper or load
   the target, while the dedicated tracefs instance must still contain the
   attempted `module_request`. This is the real event source consumed by the
   production backend.

The helper and `insmod` commands exist only inside the generated guest
initramfs. The host script never calls host `insmod`, `modprobe`, `sudo`,
`adb`, or `fastboot`.

The signature-policy script has a separate `--qemu` mode. It requires an
x86_64 Android GKI qualification kernel built with
`CONFIG_MODULE_SIG_PROTECT=y`, `CONFIG_MODULE_SIG=y`,
`CONFIG_MODULE_SIG_FORCE=n`, `CONFIG_RFKILL=m`, a nonempty generated
unprotected-symbol policy, `rfkill_alloc` in the exact generated
protected-export list, and the repository-pinned `module_load` `sig_ok` trace
extension. Keeping rfkill modular and omitting `rfkill.ko` from the disposable
guest ensures the negative case is not an ordinary duplicate-symbol rejection.

Run it with the same four environment variables shown above:

```sh
EXPOSE_STOCK_KMI_KERNEL_BUILD=/path/to/android-gki/build \
EXPOSE_STOCK_KMI_KERNEL_IMAGE=/path/to/android-gki/build/arch/x86/boot/bzImage \
EXPOSE_STOCK_KMI_BUSYBOX=/path/to/static/busybox \
EXPOSE_STOCK_KMI_QEMU_BIN=qemu-system-x86_64 \
  scripts/test-stock-kmi-signature-policy-fixture.sh --qemu
```

The guest must:

1. start with no loaded `rfkill` module;
2. load the no-export positive control, observe it live in `/proc/modules`, and
   attest its `sig_ok=0` trace record;
3. reject the unsigned `rfkill_alloc` exporter with the Android GKI
   `exports protected symbol rfkill_alloc` diagnostic;
4. observe neither a successful negative-module load event nor a
   `exports duplicate symbol rfkill_alloc` diagnostic.

The standard protected-export diagnostic is emitted only from the
`!mod->sig_ok && gki_is_module_protected_export(...)` branch, so these checks
distinguish the intended policy denial from a duplicate export. This optional
guest run has not been substituted for the attended exact-Nothing-kernel
qualification.

## Qualification boundary

The QEMU result is a generic Linux proof of the fixture, seal mechanism, and
tracepoint observability. The portable loader suite separately proves that a
nonzero observation stops insertion, attempts both evidence writes, and enters
recovery. This is still not LLP 0137's end-to-end final qualification: the
attended temporary-boot run must repeat the production backend path on the
exact admitted Nothing kernel/config and prove recovery plus both independent
pre-insertion durable evidence sinks. No QEMU or host-static result may be
recorded as a creditable D6 run.
