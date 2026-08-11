#!/bin/bash
# Expose OS - N-SILVER stage 7a S1b persistence session (LLP 0162, Accepted 7a).
#
# @ref LLP 0162#64-stage-7a--ordered-steps — this runner is that section as
# executable steps: dry run (read-only) is a separate subcommand from the
# attended write/reboot/power-cycle sequence, and the twelve §8.5 abort
# criteria are hard stops, not warnings.
# @ref LLP 0162#72-marker-protocol-per-llp-0107-evidence-discipline — the
# run-unique token is generated here, recorded before boot, delivered over ACM
# (pinned images cannot carry it and the bootloader ignores --cmdline), and
# must round-trip through the on-panel render and the owner's report.
#
# Usage:
#   run-n-silver-s1b-7a-attended.sh --dry-run    # unattended-eligible, no write
#   run-n-silver-s1b-7a-attended.sh --execute    # attended; requires a passed dry run

set -euo pipefail

SERIAL="00339362A000940"
EXPECTED_PRODUCT="FroggerPro"
EXPECTED_BUILD="2601281407"
EXPECTED_SLOT="_a"
RUN_ROOT="${RUN_ROOT:-/home/ccheever/n-silver-s1b-7a}"
LOCK_PATH="${N_SILVER_LOCK_PATH:-/home/ccheever/n-silver-phone.lock}"
BUNDLE_ROOT="${BUNDLE_ROOT:-/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-bundles}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

# Re-pinned 2026-08-11 from the hash-only-inventory triplet, built from canonical
# HEAD (repo commit 74f2c31, gate c4b4621d): the reduced snapshot is now a
# hash-only manifest so inventory-complete fits the ACM window deterministically
# regardless of aconfig file-count drift — the intermittent A4/A5 miss. Built
# from HEAD after main's rung-5 DirectScroll product crates merged, so the gate
# (and thus these images) reproduce from HEAD; the interim stale-tree gate
# 4efddd56 did not. Mount path (mount-block-ro → remount-path-rw) and Exact
# 24c65ab5 unchanged from the 2026-08-08 mount-fixed triplet. See
# issues/20260811-inventory-hash-only-reduced-snapshot.md. Refuses any other bytes.
DRY_IMAGE_SHA256="5fb2fc19d229f59f8f3e70f735923c0e0d5440145932d9ee390b9d85c73c0c0d"
MARK_IMAGE_SHA256="2376fab50b697395f0b0c1a148607cc7bb732198f0382dbca269f6834133022d"
READMARK_IMAGE_SHA256="3a8039a7ea6c598123994c95de25e8693b07f8a5d571fa278cee49f25dd010ff"

DRY_IMAGE="$RUN_ROOT/189-dry/boot.img"
MARK_IMAGE="$RUN_ROOT/190-mark/boot.img"
READMARK_IMAGE="$RUN_ROOT/191-readmark/boot.img"

ACM_PID=""
# Set to 1 once an image has been temp-booted, so cleanup knows the phone may
# be off in fastboot and must be recovered. Cleared after a clean stock return.
SESSION_ACTIVE=0

die() {
    echo "ERROR: $*" >&2
    exit 1
}

# Bounded, ACM-INDEPENDENT recovery: never depends on the serial console, never
# loops unbounded. If the phone is in fastboot, reboot it; then wait a bounded
# time for stock. Used by cleanup so a mid-session failure cannot strand the
# phone in fastboot or spin.
recover_phone_bounded() {
    for _ in $(seq 1 20); do
        [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] && return 0
        if serialpinned_fastboot_present; then
            fastboot -s "$SERIAL" reboot >/dev/null 2>&1 || true
        fi
        sleep 3
    done
    return 0
}

cleanup() {
    stop_acm_capture
    if [ "$SESSION_ACTIVE" = "1" ]; then
        echo "cleanup: session was active — attempting bounded phone recovery" >&2
        recover_phone_bounded
    fi
    # Releasing fd 9 (the flock) happens automatically when this process exits;
    # the ACM capture child does not inherit it (see start_acm_capture), so no
    # background process is left holding the lock.
}
trap cleanup EXIT

require_pinned() {
    case "$2" in
        @PIN_*) die "$1 image SHA-256 is not pinned yet — run the build/pin step first" ;;
    esac
}

verify_image() {
    [ -f "$1" ] || die "missing image: $1"
    [ "$(sha256sum "$1" | awk '{ print $1 }')" = "$2" ] ||
        die "image SHA-256 mismatch for $1"
}

serialpinned_fastboot_present() {
    fastboot devices | awk -v serial="$SERIAL" '$1 == serial { found = 1 } END { exit !found }'
}

# Preflight (before booting the MARK image): the token must be WRITTEN to the
# stage0 /dev/ttyACM* console. On Ubuntu 25.10 the default uaccess ACL grants
# that device only to the physically-logged-in seat user, so a seatless SSH
# session cannot write it (it can still read — which is why the ACM CAPTURE
# works while the token write fails). The repo-tracked udev rule sets MODE=0666
# with NO uaccess, making the console writable from SSH. Verify it is installed
# and current, and FAIL EARLY with the exact remedy rather than stranding a
# session 90 s into the token handshake.
# @ref scripts/60-expose-stage0-usb.rules — the rule this checks for.
STAGE0_USB_RULE="/etc/udev/rules.d/60-expose-stage0-usb.rules"
STAGE0_USB_RULE_REMEDY="install it once: sudo cp scripts/60-expose-stage0-usb.rules /etc/udev/rules.d/ && sudo udevadm control --reload-rules && sudo udevadm trigger"
require_token_write_channel() {
    [ -f "$STAGE0_USB_RULE" ] ||
        die "stage0 USB udev rule missing ($STAGE0_USB_RULE) — the token write to /dev/ttyACM* will be denied on this uaccess host. $STAGE0_USB_RULE_REMEDY"
    grep -E 'KERNEL=="ttyACM\[0-9\]\*"' "$STAGE0_USB_RULE" | grep -q 'MODE="0666"' ||
        die "stage0 USB udev rule does not set MODE=0666 on the ttyACM console — token write will be denied. Reinstall the current rule: $STAGE0_USB_RULE_REMEDY"
    if grep -E 'KERNEL=="ttyACM\[0-9\]\*"' "$STAGE0_USB_RULE" | grep -q 'uaccess'; then
        die "stage0 USB udev rule still tags uaccess on the ttyACM console (seat-only; SSH writes stay denied). Reinstall the current rule: $STAGE0_USB_RULE_REMEDY"
    fi
}

enter_fastboot() {
    # From here on the phone may be off in the bootloader, so a failure must
    # trigger bounded recovery in cleanup.
    SESSION_ACTIVE=1
    adb -s "$SERIAL" reboot bootloader
    for _ in $(seq 1 30); do
        serialpinned_fastboot_present && return 0
        sleep 2
    done
    die "N-SILVER did not enter fastboot"
}

# A1/A2/A3 plus P1 capture. $1 = evidence dir.
fastboot_baseline_checks() {
    fastboot -s "$SERIAL" getvar all >"$1/getvar-all.txt" 2>&1
    grep -Eq "partition-size:metadata_(a|b)" "$1/getvar-all.txt" &&
        die "A1: slot-suffixed metadata exists — target-decision premise wrong for this unit"
    grep -q "partition-size:metadata" "$1/getvar-all.txt" ||
        die "A1: no metadata partition reported"
    # The Nothing bootloader reports the fastboot slot without the leading
    # underscore ("current-slot: a"), unlike getprop ro.boot.slot_suffix ("_a").
    grep -Eq "current-slot: *_?${EXPECTED_SLOT#_}\$" "$1/getvar-all.txt" ||
        die "A2: current slot is not ${EXPECTED_SLOT} — unit state drifted"
    if grep -q "green\|yellow\|red" <(grep -i "verified" "$1/getvar-all.txt") 2>/dev/null; then
        grep -qi "orange" "$1/getvar-all.txt" ||
            die "A3: verified-boot state is not orange"
    fi
}

# Resolve the FRESHLY-enumerated Expose stage0 console, never a stale ttyACM.
# @ref issues/20260809-s1b-token-write-uaccess.md — start_acm_capture runs
# before `fastboot boot`, so a lingering ttyACM from a prior boot cycle (common
# after many cycles) would be latched by /dev/ttyACM0-first scanning; the token
# write then targeted the stale node and failed. This targets the console by its
# stable by-id symlink (unique to serial expose-stage0-clear), then a node that
# appeared AFTER the pre-boot snapshot, and only then any ttyACM as last resort.
# Echoes the resolved REAL device path, or nothing if none is present yet.
# $1 = space-separated pre-boot ttyACM nodes to treat as stale.
resolve_stage0_console() {
    local preexisting="$1" byid dev
    for byid in /dev/serial/by-id/*[Ss]tage0*[Cc]onsole* /dev/serial/by-id/*expose-stage0-clear*; do
        [ -e "$byid" ] || continue
        dev="$(readlink -f "$byid" 2>/dev/null)"
        [ -n "$dev" ] && [ -e "$dev" ] && { echo "$dev"; return 0; }
    done
    # No by-id link — prefer a ttyACM that was NOT present before boot.
    for dev in /dev/ttyACM0 /dev/ttyACM1 /dev/ttyACM2 /dev/ttyACM3; do
        [ -e "$dev" ] || continue
        case " $preexisting " in *" $dev "*) continue ;; esac
        echo "$dev"
        return 0
    done
    # Last resort: any ttyACM (may be stale; the write path still probes all).
    for dev in /dev/ttyACM0 /dev/ttyACM1 /dev/ttyACM2 /dev/ttyACM3; do
        [ -e "$dev" ] && { echo "$dev"; return 0; }
    done
    return 0
}

# ACM capture is BEST-EFFORT evidence only; recovery never depends on it.
# Hardening:
#  - `exec 9>&-` closes the flock fd in the child, so a lingering capture can
#    never hold N-SILVER's lock after the main runner exits.
#  - writes straight to acm.log (no `tee` process substitution).
#  - snapshots the pre-boot ttyACM nodes at entry (this runs before the MARK
#    gadget enumerates) and targets the FRESH console via resolve_stage0_console,
#    so acm-device.txt names the real console, not a stale node.
#  - bounded consecutive-failure give-up under USB flakiness.
start_acm_capture() {
    local evdir="$1"
    (
        exec 9>&-
        # NB: an `x="$(pipeline)"` assignment whose pipeline exits non-zero (it
        # does when the last-checked node is absent) triggers `set -e` and would
        # KILL this subshell before it writes a single line — the empty-acm.log
        # regression. Use an explicit if-loop, which set -e exempts.
        preexisting=""
        for n in /dev/ttyACM0 /dev/ttyACM1 /dev/ttyACM2 /dev/ttyACM3; do
            if [ -e "$n" ]; then
                preexisting="$preexisting $n"
            fi
        done
        echo "event=acm_preexisting_nodes nodes=${preexisting:-none}"
        deadline=$((SECONDS + 620))
        consecutive_fail=0
        while [ "$SECONDS" -lt "$deadline" ]; do
            device="$(resolve_stage0_console "$preexisting")"
            if [ -z "$device" ] || [ ! -e "$device" ]; then
                consecutive_fail=$((consecutive_fail + 1))
                if [ "$consecutive_fail" -ge 30 ]; then
                    echo "event=acm_giving_up reason=no-fresh-console consecutive_fail=$consecutive_fail"
                    break
                fi
                sleep 1
                continue
            fi
            echo "$device" >"$evdir/acm-device.txt"
            echo "event=acm_open device=$device fresh=1"
            started=$SECONDS
            # A live port blocks here until the phone reboots/closes it; a dead
            # or permission-denied port returns almost instantly.
            timeout 600 stdbuf -o0 cat "$device" 2>/dev/null || true
            if [ $((SECONDS - started)) -ge 3 ]; then
                consecutive_fail=0
            else
                consecutive_fail=$((consecutive_fail + 1))
                if [ "$consecutive_fail" -ge 30 ]; then
                    echo "event=acm_giving_up reason=port-unreadable consecutive_fail=$consecutive_fail"
                    break
                fi
            fi
            sleep 1
        done
    ) >"$evdir/acm.log" 2>&1 &
    ACM_PID="$!"
}

stop_acm_capture() {
    [ -n "$ACM_PID" ] || return 0
    kill "$ACM_PID" 2>/dev/null || true
    # Give it a moment, then hard-kill the subshell and any transient `cat`.
    for _ in 1 2 3; do
        kill -0 "$ACM_PID" 2>/dev/null || break
        sleep 1
    done
    kill -9 "$ACM_PID" 2>/dev/null || true
    pkill -9 -P "$ACM_PID" 2>/dev/null || true
    wait "$ACM_PID" 2>/dev/null || true
    ACM_PID=""
}

# Proven image-185 pattern: the temporary OS is running now, so fastboot must
# first go ABSENT (phone booted away from the bootloader) before a reappearance
# counts as a return. Otherwise the still-present post-`fastboot boot` device is
# misread as an instant return and the ACM capture is killed before boot.
wait_session_return() {
    local fastboot_was_absent=0
    for _ in $(seq 1 600); do
        if [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ] &&
            [ "$(adb -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r')" = "$EXPECTED_BUILD" ]; then
            echo adb
            return 0
        fi
        if serialpinned_fastboot_present; then
            if [ "$fastboot_was_absent" -eq 1 ]; then
                echo fastboot
                return 0
            fi
            sleep 1
            continue
        fi
        fastboot_was_absent=1
        sleep 1
    done
    echo none
}

# Called after wait_session_return consumed the return event. The stage0 image
# exits to the BOOTLOADER, so a reboot must be issued — but the phone may still
# be transitioning into fastboot when this runs. Poll for fastboot (or an early
# stock return) before deciding, then confirm stock. Uses direct presence
# checks, not wait_session_return, whose absent-first logic would hang here.
back_to_stock() {
    for _ in $(seq 1 60); do
        if [ "$(adb -s "$SERIAL" get-state 2>/dev/null || true)" = "device" ]; then
            break
        fi
        if serialpinned_fastboot_present; then
            fastboot -s "$SERIAL" reboot >/dev/null 2>&1 || true
            break
        fi
        sleep 2
    done
    for _ in $(seq 1 60); do
        state="$(adb -s "$SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
        [ "$state" = "1" ] && break
        sleep 5
    done
    build="$(adb -s "$SERIAL" shell getprop ro.build.version.incremental 2>/dev/null | tr -d '\r' || true)"
    [ "$build" = "$EXPECTED_BUILD" ] ||
        die "A10: stock Android did not return cleanly (build='$build') — stop and report"
    # Phone is confirmed back on stock; cleanup no longer needs to recover it.
    SESSION_ACTIVE=0
}

adb_baseline() {
    {
        echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
        echo "serial=$SERIAL"
        echo "product=$(adb -s "$SERIAL" shell getprop ro.product.device | tr -d '\r')"
        echo "build=$(adb -s "$SERIAL" shell getprop ro.build.version.incremental | tr -d '\r')"
        echo "fingerprint=$(adb -s "$SERIAL" shell getprop ro.build.fingerprint | tr -d '\r')"
        echo "boot_completed=$(adb -s "$SERIAL" shell getprop sys.boot_completed | tr -d '\r')"
        echo "slot=$(adb -s "$SERIAL" shell getprop ro.boot.slot_suffix | tr -d '\r')"
    } >"$1"
    grep -q "product=$EXPECTED_PRODUCT" "$1" || die "unexpected product"
    grep -q "build=$EXPECTED_BUILD" "$1" || die "unexpected installed build"
}

mode="${1:-}"
command -v adb >/dev/null 2>&1 || die "adb is unavailable"
command -v fastboot >/dev/null 2>&1 || die "fastboot is unavailable"
command -v flock >/dev/null 2>&1 || die "flock is unavailable"

exec 9>"$LOCK_PATH"
flock -n 9 || die "another session owns N-SILVER"

case "$mode" in
--dry-run)
    require_pinned dry "$DRY_IMAGE_SHA256"
    verify_image "$DRY_IMAGE" "$DRY_IMAGE_SHA256"
    EV="$RUN_ROOT/runs/$STAMP-dry"
    mkdir -p "$EV"
    adb_baseline "$EV/prewrite-getprop.txt"
    enter_fastboot
    fastboot_baseline_checks "$EV"
    start_acm_capture "$EV"
    fastboot -s "$SERIAL" boot "$DRY_IMAGE" >"$EV/fastboot-boot.txt" 2>&1
    echo "dry run booted — no input required; waiting for session end..."
    ret="$(wait_session_return)"
    echo "returned_via=$ret" >"$EV/session-return.txt"
    stop_acm_capture
    # The verdict is the captured evidence, not the return bookkeeping. Judge the
    # acm.log markers first and record the result, THEN return to stock — a
    # fragile return should not erase a validation the evidence already proves.
    grep -Fq "marker=inventory-complete" "$EV/acm.log" ||
        die "dry run did not complete the metadata inventory (A4/A5 — investigate before any write)"
    grep -Fq "marker=budget" "$EV/acm.log" ||
        die "dry run did not report the budget check"
    grep -Fq "text=rasterizer-selected" "$EV/acm.log" ||
        die "A6 signal missing: rasterizer marker absent — panel path suspect"
    grep -Fq "execution=stage0-noncredit result=passed" "$EV/acm.log" ||
        die "dry run did not reach a clean stage0 exit"
    echo "PASS" >"$EV/dry-result.txt"
    echo "dry run PASSED. P1/P2/P3 evidence: $EV"
    back_to_stock
    echo "N-SILVER returned to stock."
    ;;
--execute)
    require_pinned mark "$MARK_IMAGE_SHA256"
    require_pinned readmark "$READMARK_IMAGE_SHA256"
    verify_image "$MARK_IMAGE" "$MARK_IMAGE_SHA256"
    verify_image "$READMARK_IMAGE" "$READMARK_IMAGE_SHA256"
    # Fail EARLY on the token-write channel, before booting anything.
    require_token_write_channel
    last_dry="$(ls -d "$RUN_ROOT"/runs/*-dry 2>/dev/null | tail -1 || true)"
    [ -n "$last_dry" ] && [ -f "$last_dry/dry-result.txt" ] ||
        die "no passed dry run on record — run --dry-run first (LLP 0162 §6.4 step 2)"

    BUNDLE="$BUNDLE_ROOT/$STAMP-n-silver-s1b"
    mkdir -p "$BUNDLE"/{00-plan,01-prewrite,02-image,04-write,05-reboot,06-powercycle,07-postwrite,08-result}
    cp -r "$last_dry" "$BUNDLE/03-dryrun"

    TOKEN="NSILVER-S1B-$(date -u +%Y%m%dT%H%M%SZ)-$(od -An -N4 -tx4 /dev/urandom | tr -d ' \n')"
    {
        echo "token=$TOKEN"
        echo "llp_0162_commit=$(git -C "$(dirname "$0")/.." rev-parse HEAD 2>/dev/null || echo unavailable)"
        echo "mark_image_sha256=$MARK_IMAGE_SHA256"
        echo "readmark_image_sha256=$READMARK_IMAGE_SHA256"
        echo "recovery_route=delete-d6-from-stage0; fallback fastboot erase metadata (UNEXERCISED, P4); service tool per LLP 0113 with Flash Userdata unchecked; EDL is stop-and-report only"
    } >"$BUNDLE/00-plan/run-capsule.txt"
    echo "run token (also shown on the phone after your tap): $TOKEN"

    adb_baseline "$BUNDLE/01-prewrite/getprop.txt"
    enter_fastboot
    fastboot_baseline_checks "$BUNDLE/01-prewrite"

    # ---- MARK boot (the only write of the session) ----
    start_acm_capture "$BUNDLE/04-write"
    fastboot -s "$SERIAL" boot "$MARK_IMAGE" >"$BUNDLE/04-write/fastboot-boot.txt" 2>&1
    echo "waiting for ACM, then delivering the token..."
    # Instrumented token delivery. The write is the REAL probe: each iteration
    # we attempt the O_WRONLY open and CAPTURE its errno (no longer swallowed),
    # and dump the full channel state (all ttyACM nodes, mode/owner, ACL, test-w)
    # timestamped to the evidence dir — so a failure is decidable evidence, not a
    # blind EACCES. The token is not counted delivered until a real write opens
    # successfully AND the device acknowledges it; if the node never opens for
    # write in the window, we abort with the accumulated dump.
    # @ref issues/20260809-s1b-token-write-uaccess.md — the mechanism under test.
    delivered=""
    wrote_ok=""
    probe_log="$BUNDLE/04-write/token-channel-probe.log"
    write_err="$BUNDLE/04-write/.token-write-stderr"
    have_getfacl=""
    command -v getfacl >/dev/null 2>&1 && have_getfacl=1
    {
        echo "token=$TOKEN"
        echo "runner_id=$(id)"
        echo "capture_started_before_fastboot_boot=yes"
    } >"$probe_log"
    for iter in $(seq 1 60); do
        acm_dev=""
        if [ -f "$BUNDLE/04-write/acm-device.txt" ]; then
            acm_dev="$(cat "$BUNDLE/04-write/acm-device.txt" 2>/dev/null || true)"
        fi
        # The whole dump is wrapped `|| true` (group as LHS of ||) which SUSPENDS
        # set -e inside it — no diagnostic command (ls on a non-matching glob,
        # getfacl, fuser, stat) can abort the run mid-delivery. This is the same
        # class of set -e kill as the empty-acm.log capture bug; here it was
        # `ls -l /dev/ttyACM*` failing at iter=1 (console not up until ~40s).
        # Node listing also enumerates explicitly so a missing glob never errors.
        {
            printf -- '--- iter=%d ts=%s acm_dev=%s ---\n' \
                "$iter" "$(date -u +%Y%m%dT%H%M%S.%NZ)" "${acm_dev:-none}"
            node_seen=0
            for n in /dev/ttyACM0 /dev/ttyACM1 /dev/ttyACM2 /dev/ttyACM3; do
                if [ -e "$n" ]; then
                    node_seen=1
                    printf '  node: %s\n' "$(ls -l "$n" 2>&1)"
                fi
            done
            if [ "$node_seen" = 0 ]; then
                echo "  node: (no ttyACM present yet)"
            fi
            if [ -n "$acm_dev" ] && [ -e "$acm_dev" ]; then
                printf '  stat: %s\n' "$(stat -c '%A %U:%G' "$acm_dev" 2>&1)"
                printf '  test_w: %s\n' "$([ -w "$acm_dev" ] && echo yes || echo no)"
                if [ -n "$have_getfacl" ]; then
                    printf '  acl: %s\n' "$(getfacl -pn "$acm_dev" 2>&1 | tr '\n' ' ')"
                fi
                # Who holds the node open (the capture's cat? ModemManager?).
                if command -v fuser >/dev/null 2>&1; then
                    printf '  holders: %s\n' "$(fuser -v "$acm_dev" 2>&1 | tr '\n' ' ')"
                elif command -v lsof >/dev/null 2>&1; then
                    printf '  holders: %s\n' "$(lsof "$acm_dev" 2>&1 | tr '\n' ' ')"
                fi
            fi
        } >>"$probe_log" 2>&1 || true
        if [ -z "$wrote_ok" ]; then
            # Deterministic target first (the by-id console, resolved fresh),
            # then the capture's node, then EVERY ttyACM node. Each is a real
            # O_WRONLY open in a subshell; a failed redirect exits the subshell
            # non-zero and prints the errno to $write_err. Trying all nodes
            # self-heals a stale-node latch and logs which node accepts the write.
            byid_console="$(resolve_stage0_console "")"
            for cand in "$byid_console" "$acm_dev" /dev/ttyACM0 /dev/ttyACM1 /dev/ttyACM2 /dev/ttyACM3; do
                [ -n "$cand" ] && [ -e "$cand" ] || continue
                if ( printf 'TOKEN %s\n' "$TOKEN" >"$cand" ) 2>"$write_err"; then
                    wrote_ok=1
                    printf '  write: SUCCESS node=%s (O_WRONLY open ok, token sent)\n' \
                        "$cand" >>"$probe_log"
                    echo "$cand" >"$BUNDLE/04-write/token-write-node.txt"
                    break
                fi
                printf '  write: FAIL node=%s open_errno=%s\n' \
                    "$cand" "$(tr -d '\n' <"$write_err")" >>"$probe_log"
            done
        fi
        if grep -Fq "marker=token-received token=$TOKEN" "$BUNDLE/04-write/acm.log" 2>/dev/null; then
            delivered=1
            break
        fi
        sleep 2
    done
    rm -f "$write_err"
    if [ -z "$delivered" ]; then
        echo "=== token-channel-probe.log (tail) ===" >&2
        tail -30 "$probe_log" >&2 2>/dev/null || true
        if [ -z "$wrote_ok" ]; then
            die "token write never opened the console for O_WRONLY in the window — this is the EACCES under investigation. Full per-iteration ls -l/stat/getfacl/test-w/open-errno dump: $probe_log. No write occurred; no UI armed."
        fi
        die "token write opened successfully but the device never acknowledged (marker=token-received absent) — see $probe_log and acm.log. No UI armed."
    fi
    echo ""
    echo ">>> OWNER: tap the button ONCE. The phone will render the token it"
    echo ">>> read back from disk. Compare it to: $TOKEN"
    echo ">>> Then tap DONE."
    ret="$(wait_session_return)"
    echo "returned_via=$ret" >"$BUNDLE/04-write/session-return.txt"
    stop_acm_capture
    grep -Fq "marker=written token=$TOKEN" "$BUNDLE/04-write/acm.log" ||
        die "A8: no verified write marker in the session record — capture evidence, report; do not proceed to reboot"
    back_to_stock
    adb_baseline "$BUNDLE/04-write/postboot-getprop.txt"

    # ---- READMARK after reboot ----
    enter_fastboot
    start_acm_capture "$BUNDLE/05-reboot"
    fastboot -s "$SERIAL" boot "$READMARK_IMAGE" >"$BUNDLE/05-reboot/fastboot-boot.txt" 2>&1
    echo ""
    echo ">>> OWNER: tap once; confirm the phone shows the SAME token; tap DONE."
    ret="$(wait_session_return)"
    echo "returned_via=$ret" >"$BUNDLE/05-reboot/session-return.txt"
    stop_acm_capture
    grep -Fq "marker=readmark token=$TOKEN" "$BUNDLE/05-reboot/acm.log" ||
        die "reboot readback did not return the run token — stop and report"
    back_to_stock

    # ---- Physical power cycle ----
    echo ""
    echo ">>> OWNER: power the phone FULLY OFF now (hold power; confirm dark,"
    echo ">>> truly off). Wait a few seconds. Then power it back on; it will"
    echo ">>> boot stock Android. Press Enter here once stock is back up."
    read -r
    date -u +%Y%m%dT%H%M%SZ >"$BUNDLE/06-powercycle/owner-confirmed-off-on.txt"
    for _ in $(seq 1 60); do
        state="$(adb -s "$SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
        [ "$state" = "1" ] && break
        sleep 5
    done
    enter_fastboot
    start_acm_capture "$BUNDLE/06-powercycle"
    fastboot -s "$SERIAL" boot "$READMARK_IMAGE" >"$BUNDLE/06-powercycle/fastboot-boot.txt" 2>&1
    echo ""
    echo ">>> OWNER: final confirmation — tap once; same token; tap DONE."
    ret="$(wait_session_return)"
    echo "returned_via=$ret" >"$BUNDLE/06-powercycle/session-return.txt"
    stop_acm_capture
    grep -Fq "marker=readmark token=$TOKEN" "$BUNDLE/06-powercycle/acm.log" ||
        die "post-power-cycle readback did not return the run token — stop and report"
    back_to_stock

    # ---- Post-write evidence ----
    adb_baseline "$BUNDLE/07-postwrite/getprop.txt"
    enter_fastboot
    fastboot_baseline_checks "$BUNDLE/07-postwrite"
    fastboot -s "$SERIAL" reboot >/dev/null 2>&1 || true
    back_to_stock
    {
        echo "token=$TOKEN"
        echo "acceptance_rows_1_to_11=see acm logs + owner report; row 12/13 recorded in run-capsule"
        echo "claim_ceiling=stage0-noncredit; no LLP 0151 credit; no LLP 0137 item 12; tether retained (7b unauthorized)"
    } >"$BUNDLE/08-result/summary.txt"
    echo ""
    echo "SESSION COMPLETE. Bundle: $BUNDLE"
    echo "Report the owner's three token confirmations verbatim to the run record."
    ;;
*)
    die "usage: $0 --dry-run | --execute"
    ;;
esac
