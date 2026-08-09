# N-SILVER stage 7a attended session — owner checklist

One page for Charlie. The runner enforces every machine gate and abort
criterion (LLP 0162 §8.5 A0–A11); this page is only what the owner does and
decides. The session also bundles the N-CLEAR display discriminator (owner
decision Q6).

## One-time host setup (do this once on the Minisforum, then it's done forever)

The attended MARK run must WRITE a token to the stage0 `/dev/ttyACM*` console.
Ubuntu 25.10 grants that device only to the physically-logged-in seat user via
a `uaccess` ACL, so a seatless SSH session cannot write it. Install the
repo-tracked udev rule that makes the Expose console world-writable (MODE 0666,
no uaccess), then this is permanent:

```
sudo cp scripts/60-expose-stage0-usb.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger
```

(The rule file is also staged next to the runner on the bench for convenience.)
The runner's preflight **checks this before booting anything** and fails early
with this exact command if the rule is missing or stale — it will never strand
a session on the token handshake again.

## Gates before this window can be scheduled

Two items the arm-only dry run surfaced (LLP 0162 §12) must clear first:

- [ ] **FBE-key preservation fix landed and images rebuilt.** The reduced
      snapshot base64-copies `/expose-metadata/vold/` key material into the
      evidence log; the mark image writes the same way pre-write. Fix per
      `issues/20260808-s1b-inventory-preserves-fbe-key-material.md`, rebuild
      the 189/190/191 triplet, re-pin the runner SHAs.
- [ ] **A fresh dry pass on a rested USB.** The phone's ttyACM enumeration got
      flaky after ~10 boot cycles in an hour. Re-run `--dry-run` after a USB
      cooldown and confirm `dry-result.txt` = PASS before `--execute`.

## Before anything runs

- [ ] **Final Q5/P7 confirmation (owner speaks it):** "Nothing I care about
      depends on the current contents of N-SILVER's `/expose-metadata/`
      surviving." The repo record shows the `aconfig` writers belong to the
      N-CLEAR/Pixel lanes and nothing live targets N-SILVER's metadata, but
      the plan requires this said by the owner at the session, not inferred.
- [ ] The runner has already passed: pinned image SHA checks, serial pinning
      (`00339362A000940`), slot `_a`, verified-boot `orange`/`enforcing`
      (aborts otherwise), and the read-only dry run (panel lit, metadata
      mounted ro, inventory captured). If any of that failed, there is no
      session today.

## Part 1 — MARK (the write run)

1. Phone temp-boots the mark image. The terminal shows the run token
   (`NSILVER-S1B-<timestamp>-<hex>`); the same token must appear on the phone
   later — you never type it.
2. When the counter surface appears, **tap the button once.** That one
   accepted tap performs the only write of the session
   (`/expose-metadata/d6/marker.txt`).
3. The phone renders the token it read back from disk on the strip under the
   counter. **Read it aloud / compare with the terminal token.** They must
   match exactly (abort A9 if not — say so).
4. Tap DONE (orange, host-owned).

## Part 2 — READMARK after reboot

5. Phone temp-boots the readmark image. Tap the button once; the strip shows
   the token read from disk. Confirm it is the same token. Tap DONE.

## Part 3 — READMARK after physical power cycle

6. **You power the phone fully off** — hold power, confirm the screen is dark
   and the device is really off. Wait a few seconds. Power on; it boots
   **stock Android** (expected — 7a keeps the tether; that is what stage 7b
   would remove and it is not authorized today).
7. The runner re-enters the Expose boot path; tap the button once; confirm
   the same token one last time. Tap DONE.

That's it: three boots, three single taps, three token confirmations, one
physical power-off. Rows 1–13 of LLP 0162 §9.2 then close S1b and rung 7
stage 7a.

## Bundled: N-CLEAR display discriminator (5 minutes, no writes)

- [ ] **Plug N-CLEAR (`00339362A001843`) into the Minisforum** and accept the
      ADB prompt — it is currently not attached to any host.
- [ ] Run: `~/n-clear-sgm-force-060c-repeat/run-attended.sh --execute`
- [ ] **Watch the panel, not the terminal**, from the moment the Nothing logo
      clears until the device returns (up to ~10 min). Report exactly what
      you saw: lit / flash / text / completely dark. "Dark the whole time" is
      a decisive answer too — it finally judges image 060c with the right
      oracle instead of the broken `num_bl_frames` counter.

## What is NOT happening today

No flash of any partition. No `fastboot erase`. No stage 7b (`boot_a`)
anything. If anything surprising happens, the runner stops and we report —
nothing escalates in-session (LLP 0162 §8.5 A10/A11).
