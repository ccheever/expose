# N-CLEAR Durable AIQE Inventory Artifact 152

Time: 2026-05-04T01:13:32Z
Lane: `N-CLEAR`
Agent: Codex N-CLEAR
Attention: build-only, no phone contact
Result: artifact staged, not run

## Goal

Stage the replacement passive RM69260 panel-feature inventory artifact after run `151` proved that ACM/PMSG alone is not a reliable recovery path for the AIQE report on Clear. This build persists the inventory report, AIQE grep, plane props, target selection, and relevant kmsg slices into `/metadata/aconfig` so the next stock-Android evidence pass can recover them even if ACM writes fail again.

## Artifact

- Label: `bootimg-d6-clear-drm-rm69260-aiqe-inventory-durable-acm-152`
- Local image: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-aiqe-inventory-durable-acm-152/boot.img`
- Builder image: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-aiqe-inventory-durable-acm-152/boot.img`
- `boot.img` sha256: `e4a65f3b54a780d4df8e526cc00c09fb983990136faf76541ffa1da936284b90`
- Replacement kernel sha256: `54fca1b76ac95d11be9342c68c6cb450f82d352a6c20dc7d51cfb05988d6bad8`
- Payload tool sha256: `d76297ab67acf4fc9f6b9c2037a4a9b37871b140e3174b13aacbf2e6558b48bd`
- Payload RC sha256: `3b6afd891093d17493b7b3b186505a315a300546558f342d7ed16dea55af5b40`
- Stage0 payload manifest sha256: `3bed767e753c84808cf4de136abb917c6c2ef2f635a184a08a81316c78f3528e`
- Built-in initramfs manifest sha256: `87198beb4cb83fb6e28a2d72c92584307e4ef36572d41fecc563c2790fd75697`
- Source commit: `6eb1abaf196af544a821dfe6c06248b7e6f3ee3e` (`phase0: persist AIQE inventory report`)
- Source tree status at build: `repo_dirty=no`
- Boot cmdline probe tag: `d6-clear-drm-rm69260-aiqe-inventory-durable-acm-152`

## Durable Evidence Paths

The embedded payload RC writes these metadata files after mounting `/metadata` at `/expose-metadata`:

- `/metadata/aconfig/expose-clear-d3-aiqe-inventory-phase.txt`
- `/metadata/aconfig/expose-clear-d3-aiqe-inventory-card0-wait.txt`
- `/metadata/aconfig/expose-clear-d3-aiqe-inventory-panel-feature-drm.txt`
- `/metadata/aconfig/expose-clear-d3-aiqe-inventory-panel-feature-aiqe.txt`
- `/metadata/aconfig/expose-clear-d3-aiqe-inventory-plane-props.txt`
- `/metadata/aconfig/expose-clear-d3-aiqe-inventory-drm-target.txt`
- `/metadata/aconfig/expose-clear-d3-aiqe-inventory-kmsg-panel-feature.txt`
- `/metadata/aconfig/expose-clear-d3-aiqe-inventory-kmsg-aiqe.txt`
- `/metadata/aconfig/expose-clear-d3-aiqe-inventory-kmsg-atomic.txt`
- `/metadata/aconfig/expose-clear-d3-aiqe-inventory-kmsg-payload-done.txt`

## Command Plan

1. Re-read the fleet board, claim `this-mac-usb`, and create `~/.expose/d6-fleet/locks/this-mac-usb.lock`.
2. Confirm Clear serial `00339362A001843` is attached before any `adb` or `fastboot` command.
3. Run:

```sh
CHANNEL=acm \
BOOT_IMAGE=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-aiqe-inventory-durable-acm-152/boot.img \
PROBE_LABEL=d6-clear-drm-rm69260-aiqe-inventory-durable-acm-152-nowrap \
FASTBOOT_SERIAL=00339362A001843 \
ANDROID_SERIAL=00339362A001843 \
HOST_WAIT_SECONDS=180 \
HOST_CAPTURE_SECONDS=180 \
HOST_MONITOR_SECONDS=300 \
FIRST_COMMAND=status \
FINAL_COMMAND=reboot \
FINAL_DELAY_SECONDS=90 \
WAIT_FOR_HANDOFF_SECONDS=8 \
WAIT_FOR_RETURN_SECONDS=300 \
METADATA_ACONFIG_PATTERNS='expose-clear-d3-aiqe-inventory-*' \
scripts/run-nothing-phone-clear-pre-keyboard-status-probe.sh
```

4. If the runner leaves the phone in fastboot, capture post-timeout fastboot state, run `fastboot -s 00339362A001843 reboot`, wait for stock Android, and collect post evidence with the same metadata pattern.
5. Search recovered metadata for `format=drm_panel_feature_report_v1`, `SDE_DSPP_AIQE_AI_SCALER_V1`, `prop_meta`, `blob`, and `blob_chunk` before designing any DRM write candidate.
6. Release the board claim and local lock after documenting the result.

## Recovery

This is a temporary `fastboot boot` artifact. It does not perform a persistent DRM write or metadata rootfs write; it only writes diagnostic text files under `/metadata/aconfig`. Expected recovery is stock Android or fastboot followed by serial-pinned `fastboot reboot`.
