# Ubuntu Exact R4 console-direct acquisition v1

This directory is the first host/static implementation candidate for the
console-direct R4 read-only acquisition described by LLP 0152.

It is intentionally **not executable**:

- `EXECUTION_BUILD_DISABLED` is a literal `True`;
- every commissioning value is an explicit sentinel;
- the runner's first operation is the fail-closed execution guard;
- the embedded loader has its own literal hard stop before networking;
- the systemd-v255 direct-D-Bus wire transport is not implemented; and
- the only command supplied here runs local/static fixtures with
  `remote_contact=false`.

The code models the separate sealed config/source memfds, three one-use
channels, durable evidence lifecycle, direct `GetUnit` interface, mandatory
no-atime fd traversal, P/S1/S2 relation, terminal validator, and privacy
projection. It contains no SSH, transient-service, package-manager, phone,
USB, `adb`, or `fastboot` execution path.

Run the local fixture gate:

```sh
./run-host-static-fixtures.sh
```

The gate writes only under an operating-system temporary directory and does
not open a network socket.

<!-- @ref LLP 0151#routine-successor-transaction-binding — Fresh profile and evidence are one-use. -->
<!-- @ref LLP 0152#hard-disable-and-activation-boundary — Activation requires new reviewed bytes. -->

