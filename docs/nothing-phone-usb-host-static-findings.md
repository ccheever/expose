# Nothing Phone USB Host Static Findings

Date: 2026-05-03

Scope: LLP 0128 Nothing lane, with Clear as the active local phone. This note records clean stock-vs-stage0 USB host findings for Nothing Phone (4a) Pro. It does not include stock blob contents, decompiler output, or proprietary pseudocode.

## Sources

- Clear stock Android hub oracle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-hub-state/20260501T083558Z-clear-android-hub`
  - `summary.txt`: `753d18039d802f6cce7fd54511b8ee424f10e4d1f8cacb38372cc51560f56d31`
  - `dumpsys-usb.txt`: `bdfb16beb9d8c904eec5a75e5e546925d32e53bd97c57b16cc69070261b7e490`
  - `usb-hid-input-tree.txt`: `7fb47e0bc6bea6ed72b37ba50686bbf04de894721e101c42abcf066695bc55f3`
  - `logcat-kernel.txt`: `fca746f3c6132f36c2e3e11a23f76b17b3b64c5f53fe5a034d437f6d937d8e67`
  - `proc-modules.txt`: `83a1890b318ac0adc366a28e83602573f359e8eb2cd069a442c0a94b762236a2`
- Clear stock Android PMIC GLINK oracle: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-pmic-glink-state/20260501T131350Z-clear-android-pmic-glink`
  - `summary.txt`: `cc0e4a51b8119a01218f0406253a80f20bf4a18a29683f938f680f42fd4090d8`
  - `sysfs-pmic-glink-tree.txt`: `157152ef10c4a125c6883a226e215114db5803fad4b38d06efc64589b75441f5`
  - `sysfs-platform-pmic-ucsi-devices.txt`: `e7e7464fc599448eaa9e160566c680a9203c32aa67bc7fc054397317a9861701`
  - `sysfs-rpmsg-tree.txt`: `58b976bc57169ff1b5a19844f663db89299bf0bccbdcfd93a7cd44f8437669c0`
  - `sysfs-typec-tree.txt`: `f4b494d56f6dfbf5f94d921e5438d6681eeb093171a2858133e51f2f311f5074`
  - `sysfs-power-supply-tree.txt`: `bd257e1b72a9eb136d5bf2104ca995c69a0a84c8e7be33ee158cf277b6b63ed7`
  - `dumpsys-usb.txt`: `1b823f0da3c4a0e27b9597b9b7fce50a582ea5d097f9f5d0e68e157f9eb53c3f`
  - `logcat-kernel-pmic-ucsi.txt`: `c0c701b27eadaff28de7905590f2467a16764faa5ab6f28d960a73570d679aef`
- Clear stock Android no-hub USB baseline: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-typec-role-files/20260501T155822Z-clear-android-usb-baseline-nohub`
  - `summary.txt`: `61151b18fcb7a555c1039c2dd60fad88215195272813f1a4b25954660c0eb4b0`
  - `dumpsys-usb.txt`: `23a9599942bf6b8eb5c50507abae32892e762fa12f1a4eca27a9147765b6b5da`
  - `service-list.txt`: `c56d669b31a8f9380613c9a4eb08a35916d9fffd3834952c40b6bfed7c7d4fb0`
  - `sys-class-lists.txt`: `96707bea6adbffbaf2dcf7ffbc3c5b264ed316d8e8cd7a6a409f91a50ad22371`
  - `dwc3-paths.txt`: `bc439bcd17895c6dffce3a70bfc0a32eb24e02160140ebe659db28fdd62a2d31`
  - `manifest.sha256`: `99d6ebb84da137b7ea9dd9721fa6b2967124251753176e87e0cffacff104bc26`
- Silver stock Android no-hub USB baseline (LLP 0130 §U3 unattended capture, build-machine `usb:7-1`, serial `00339362A000940`, slot `_a`, fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`): `/Users/ccheever/expose-build/oracle-bundles/silver-stock-nohub-20260501T201311Z`
  - mirrored on `build-machine` at `/home/ccheever/expose-build/tmp/silver-stock-nohub-oracle-20260501T201311Z`
  - `MANIFEST.txt`: `17d2baafda0668ea421807486795b62ed502936f657ae264477eb623c28de572`
  - `dumpsys-usb.txt`: `69dfd67d34e0d5d4d74e8332589a803358e4c22db8cc16ec90537fd6f10c8ab0`
  - `getprop.txt`: `863162664cdc20ef8b64998e91b96cd2b1141b31854bfda844edea23d3e07ea7`
  - `getprop-usb-filter.txt`: `63d700c23eb2e002621df144a4dd35b0b031a587d93d82f4deab732c831bfb35`
  - `proc-modules.txt`: `2806be55d4130c6ade2d411191c034ff8987af7e898198930647f6f84a53011b`
  - `service-list.txt`: `c56d669b31a8f9380613c9a4eb08a35916d9fffd3834952c40b6bfed7c7d4fb0`
  - `sys-a600000-ssusb-ls.txt`: `41f71627ab3c70c67d3a5898923bb9fd19f193ed3c9d2a96f5abd1ca0d126db8`
  - `sys-a600000-dwc3-ls.txt`: `f2cf44072902679b3f788a5b087575c85d29c7b683a1375e2ff1ec8f6b831b20`
  - `stock-init-qcom-usb.rc` (1901 lines, gadget-only): `d2e89875dee2e7bc7253e00706ee1d3feb4c1e455b932742ede93db2d7b08cb7`
  - `stock-init-qcom.rc` (960 lines): `d54ceac86479f8462da9f5e0e2a040e1c5c863c7ec5c0daba26aa735f821579e`
  - `stock-init-target.rc` (275 lines): `400b6bb89df9d8f541a2b96663e1d06f6043018b8e8a0018204f6e40724b3efc`
  - `stock-init-qti-kernel.rc` (198 lines): `870841c3e43c56990100b7c00bbd99d6425817c5f4874a486c0a57b7be80d0d1`
  - `stock-init-usb-service-qti.rc` (matches OTA): `d930596fd5216cd2969f758467e5c3fa150cd0f4cab83b7c4a0eb69d425efb7e`
  - `stock-init-usb-gadget-service-qti.rc` (matches OTA): `a48811734df0bd68e031839bd5b3fd21d4c892ec1e8e063ec202c784f7a58aa8`
- Pink stock Android no-hub USB baseline (LLP 0130 §U-PINK-NOFLASH-READY companion + §U3 unattended capture, Windows bench `DESKTOP-L4B2E3H`, serial `003163628001520`, slot `_a`, fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`, kernel `6.6.92-android15-8-g3637f4904cf5-ab13944661-4k`, captured 2026-05-01T20:28:51Z): `roms-etc/nothing-pink-stock-android-usb-state/20260501T202851Z-pink-stock-android-usb-state-nohub`
  - `manifest.sha256`: `3acfecff0c08312ff4e3e76986c3ea887cab8943e7a8a59f40271bfd83d625c7`
  - `summary.txt`: `8572f892c8a99e92e8c964eea8b637dbd289876aac31898308a0f20e2b5699f7`
  - `dumpsys-usb.txt`: `e50f1c761072cc1e2613e164196cb171ac6d77e8d61bf5552a1a3799b11d1bde`
  - `proc-modules.txt`: `7a195e26d390e9c76b27eed2be9684ff06ba5fd2173f3b268a0d2c037cb63eaf`
  - `proc-modules-usb-related.txt`: `f0ad797c06ebc4aaa0e3b9445ce4ed10bbd77388bdf9ad8e02d78d7758872574`
  - `sys-class-usb-role.txt`: `66d5af8056108463df987a8ce6e181bd8b06e97263688351e8b2d2f6042acb62`
  - `sys-class-power-supply.txt`: `c1bf4614951a257fccdb1123717d38cc45d243d1e2574a559e76c2e2947abb12`
  - `soc-rpmsg-tree.txt`: `1a8930e90d9a74eaf5b14f274aef0a306bd382c9db73a7ad59742d8a9e55288d`
  - `soc-pmic-glink-listing.txt`: `6cd61ca79570db69fafcdb4a9f7cd644156ed926e7289e3a500e9e907f97ea73`
  - `soc-ssusb-listing.txt`: `29242ddd2b080062e2e9f5ef0ccdb6680ab3ec0beba819abd7643c0d8928aa34`
- Pink fleet stock Android no-hub USB oracle (N-PINK fleet run, Windows bench `DESKTOP-L4B2E3H`, serial `003163628001520`, slot `_a`, fingerprint `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2602042215:user/release-keys`, kernel `6.6.92-android15-8-g3637f4904cf5-ab13944661-4k`, captured 2026-05-03T23:30:38Z): `roms-etc/nothing-pink-stock-android-usb-state/20260503T233038Z-n-pink-stock-usb-oracle-001`
  - `manifest.sha256`: `609ee565eac690e9406a09269b909d54f5713818d6a308d608418d11c48b6615`
  - `summary.txt`: `fe095bc880e32763285636a118a5077d75dd701d7f5ea9898d125f97a3809c05`
  - `dumpsys-usb.txt`: `b4cde25626cb9ca40a2ef19d568993fd99ca51d65ad779a5eb9a59d391284abd`
  - `proc-modules-usb-related.txt`: `f0ad797c06ebc4aaa0e3b9445ce4ed10bbd77388bdf9ad8e02d78d7758872574`
  - `sys-class-usb-role.txt`: `66d5af8056108463df987a8ce6e181bd8b06e97263688351e8b2d2f6042acb62`
  - `soc-pmic-glink-listing.txt`: `6cd61ca79570db69fafcdb4a9f7cd644156ed926e7289e3a500e9e907f97ea73`
  - `soc-ssusb-listing.txt`: `935c374ca6f432479c28834d525846e90066e1ede4c10da695ed1976d6d50f00`
- Pink Windows bench readiness inventory (LLP 0130 §U-PINK-NOFLASH-READY, no-flash, no-EDL, captured 2026-05-01T20:13:40Z): `roms-etc/nothing-pink-windows-bench-state/20260501T201340Z-pink-windows-bench-state`
  - confirms: pink boots Android 16 build incremental `2602042215`, slot `_a`, `verifiedbootstate=orange`, ADB visible to Windows (`VID_18D1&PID_4E11`), no EDL/9008 visible, `NothingFlashTool.exe` (sha `053f6d26f41b13879b7b6d1d77f91944e50a488d4987eefaa0ec45c518c57ccc`) and `25111Pro_release_user_20260204_221542.ntpi` (sha `4be6c3bf3ec78e6cd464aff38541aa7505897089c2034b6374e865f87bfc0c1e`) staged.
- Clear hostdiag markers:
  - `20260501T105611Z-d6-clear-ucsi-sysfs-diag-144-unattended/target-marker.txt`: `fdb141ed6bfb17fee69746ae068d027e7bd7d9a5ac04e5165fdd18ed35148a43`
  - `20260501T110840Z-d6-clear-ucsi-observe-only-145-unattended/target-marker.txt`: `500ffea3d3704720e648d836d97e12344423ff04f22fb8d5058575e78816c27b`
  - build-only 146 summary: `20260501T111817Z-d6-clear-ucsi-kmsg-durable-146-unattended-orchestrator/summary.txt`: `1a527520f182d9edd3621429cf28263f12d10a2b6aaa56b0ab12e07509f5cc20`
  - run 146 summary: `20260501T114010Z-d6-clear-ucsi-kmsg-durable-146-observe-run-orchestrator/summary.txt`: `83dc0081b1acd753101b4ca2834facabcd0608b1d4295d811c167a437f3649cb`
  - run 147 summary: `20260501T114216Z-d6-clear-ucsi-kmsg-durable-long-147-unattended-orchestrator/summary.txt`: `7ba86dfb9afd00bc9f2e66c12fe33b120f5f9d43e69b92245133525d6a98781c`
  - postrestore bundle summary: `20260501T115006Z-d6-clear-ucsi-kmsg-durable-147-postrestore/summary.txt`: `dfc269f97ae5a08fe03bbea89f24e7384d67e78897c78fef00f9342f5e2581c8`
  - run 148 summary: `20260501T115315Z-d6-clear-ucsi-kmsg-durable-slim-148-unattended-orchestrator/summary.txt`: `3ced3e08996145ccfe4cbc20adb1f9a8a532fcee65a9f9f9c78474323ad0ee22`
  - run 148 postrestore summary: `20260501T120317Z-d6-clear-ucsi-kmsg-durable-slim-148-postrestore/summary.txt`: `a3fac0b57b279a09d1328997d170efdb6d9adc30df45e862eeb4121686d7370d`
  - run 148 target marker: `20260501T120317Z-d6-clear-ucsi-kmsg-durable-slim-148-postrestore/target-marker.txt`: `d6633d489d685f304b7a210520bdbb6197d35fb88e3c10dfede47d4b0c1e4a94`
  - run 149 summary: `20260501T120726Z-d6-clear-ucsi-kmsg-waitonly-149-unattended-orchestrator/summary.txt`: `7ccd80d0e138f288d39c8f194f98ac56ec7c05856dc14a587eb4ab82277ecbf3`
  - run 149 postrestore summary: `20260501T121537Z-d6-clear-ucsi-kmsg-waitonly-149-postrestore/summary.txt`: `e361cd0641be88aa60c767801a935d582347dc847dabc3b7255b8bbe5bda55dc`
  - run 150 summary: `20260501T122035Z-d6-clear-ucsi-marker-first-150-run-orchestrator/summary.txt`: `ca56a4441c1172fac3ce8914da5fb6dedf70da2bfda76b5a68dd01ebb68e36e8`
  - run 150 postrestore summary: `20260501T122704Z-d6-clear-ucsi-marker-first-150-postrestore/summary.txt`: `62637105108fdac1a25f532714cdb538c4be8f365d931d9e2dc12c56b0a0b7f3`
  - run 150 target marker: `20260501T122704Z-d6-clear-ucsi-marker-first-150-postrestore/target-marker.txt`: `ae7d90a74dcca0a05e3ee034a71a2d012a86e29f3421379c0b60feaba8ece92e`
  - run 151 summary: `20260501T123335Z-d6-clear-ucsi-step-marker-151-run-orchestrator/summary.txt`: `5a9c8aa8dd4415c81fc9b4727bc55a7654e7d1937adcebc86959316d5dc73cd9`
  - run 151 postrestore summary: `20260501T123807Z-d6-clear-ucsi-step-marker-151-postrestore/summary.txt`: `57a14c06500f0f0badb402e8c12dca062cdee9829a87a7058eef667ac66e24fb`
  - run 151 target marker: `20260501T123807Z-d6-clear-ucsi-step-marker-151-postrestore/target-marker.txt`: `17b90616e15f6a3b9b9dd14ec28dc71a90862d8867147011236ef77e31931447`
  - run 152 summary: `20260501T124247Z-d6-clear-ucsi-step-no-ucsi-post-152-run-orchestrator/summary.txt`: `077bfffa1d22a1a7a0011f774f3851e9499d75cb3f79de70438a58a93337c6eb`
  - run 152 Android-return summary: `20260501T124345Z-d6-clear-ucsi-step-no-ucsi-post-152-run/summary.txt`: `b5aa37ad3a7ae58c82ddab5f5045e08106cce247357a7b29ebaf1d6015a2769e`
  - run 152 target marker: `20260501T124345Z-d6-clear-ucsi-step-no-ucsi-post-152-run/target-marker.txt`: `d670241c275bdc202193814dd21b46ca2abb6ede4e22ca65a408ea4f3366d16f`
  - run 153 summary: `20260501T125727Z-d6-clear-ucsi-quiet-post-153-run-orchestrator/summary.txt`: `81d0656f6c941cd4a1d8af29cf4571ab91af2c02f345fde2e20f79900c087f27`
  - run 153 Android-return summary: `20260501T130137Z-d6-clear-ucsi-quiet-post-153-run/summary.txt`: `ff3e68129f7e107df3ada797f06ec24b34b8dbe758ef0ef61de7124f39009aed`
  - run 153 target marker: `20260501T130137Z-d6-clear-ucsi-quiet-post-153-run/target-marker.txt`: `95f27ceb4281143020e040188edc53cff3cfb54ed5205dbc5f4d5b7a1cbabe77`
  - run 154 summary: `20260501T130727Z-d6-clear-ucsi-quiet-wait-154-run-orchestrator/summary.txt`: `cc7b04d8c12354a0723ded1e5c72249c1eadf3fa01304572fa860a75174b84e2`
  - run 154 Android-return summary: `20260501T131115Z-d6-clear-ucsi-quiet-wait-154-run/summary.txt`: `cad21f444bcf045a547bb7706243a3e324f2e2d327e90636f809d3c8585c9a12`
  - run 154 target marker: `20260501T131115Z-d6-clear-ucsi-quiet-wait-154-run/target-marker.txt`: `f01e299265f1e8a26bc85c91c0c6758d08f363921e70bcdf24b52c008082e04a`
  - run 155 summary: `20260501T132012Z-d6-clear-pmic-rpmsg-sysfs-155-run-orchestrator/summary.txt`: `2d12aa026e0db030e43ebba2a8fa9b0f96ef302f27dff5e209e8e07a6c891b8a`
  - run 155 postmanual summary: `20260501T132502Z-d6-clear-pmic-rpmsg-sysfs-155-postmanual/summary.txt`: `56a6c7bb09ed0fdac5cfd435e292ca194342b45631e08b455fa5b3eb5e2f392a`
  - run 155 target marker: `20260501T132502Z-d6-clear-pmic-rpmsg-sysfs-155-postmanual/target-marker.txt`: `328672c0fa5c7b6588f8e473999334f33b0187e16d09243647a77987f24cc549`
  - run 156 summary: `20260501T132942Z-d6-clear-pmiclink-sysfs-156-run-orchestrator/summary.txt`: `39ae072c83a5ebb635634fb9e2f62cb51956c7232b7674937c0138c20cc135c6`
  - run 156 Android-return summary: `20260501T133534Z-20260501T132942Z-d6-clear-pmiclink-sysfs-156-postandroid/summary.txt`: `583889f6cafe5c0b7e32e5aab4df9b667f8eaedab883e2af86218118d672e28c`
  - run 156 target marker: `20260501T133534Z-20260501T132942Z-d6-clear-pmiclink-sysfs-156-postandroid/target-marker.txt`: `5981703dc2bd2a8b31c31809b2c3fff5d504bf0ab4ea45d4316bd9238d19aeea`
  - run 157 summary: `20260501T134608Z-20260501T134735Z-d6-clear-adsp-pas-sysfs-157-run-orchestrator/summary.txt`: `b05014fea1772f9b1c684bffa43098c2b90d82766d0f0badd539c5d8bd0b11ff`
  - run 157 Android-return summary: `20260501T135028Z-20260501T134608Z-d6-clear-adsp-pas-sysfs-157-postandroid/summary.txt`: `5d43b07c06866e061f1c61bb0c56650191ec4ad94e6ba96afaeb0fa4b99df6e9`
  - run 157 target marker: `20260501T135028Z-20260501T134608Z-d6-clear-adsp-pas-sysfs-157-postandroid/target-marker.txt`: `a98cc8604a45d42c6f5487288fcb8159cfb25b959aad8c13eb1845d0bf56fba2`
  - run 158 summary: `20260501T135617Z-20260501T135706Z-d6-clear-smp2p-adsp-sysfs-158-run-orchestrator/summary.txt`: `43f8a41b6041f9ebb53bbf530a48b93eb188af43c724f70546fa6af74ff9a174`
  - run 158 Android-return summary: `20260501T140040Z-20260501T135617Z-d6-clear-smp2p-adsp-sysfs-158-postandroid/summary.txt`: `aa2795fe4e686ff380c905a8887c12d35a79b5f212ea4bc4fe397f27156415ff`
  - run 158 target marker: `20260501T140040Z-20260501T135617Z-d6-clear-smp2p-adsp-sysfs-158-postandroid/target-marker.txt`: `66f401d2fe4fda4cfd6dba4e09ad0e61d7fb1d1461b5e8981264c2ab466dd92a`
  - run 159 summary: `20260501T141718Z-d6-clear-adsp-fw-sysfs-159-run-orchestrator/summary.txt`: `5efb42df3710551637f98284d7902e06b24a184f2946cbc4ad24a49f0da7c27a`
  - run 159 Android-return summary: `20260501T141815Z-d6-clear-adsp-fw-sysfs-159-run/summary.txt`: `1cd7cb11cd23da46a4543bbac70246dd9b6b09336208ae4b2cb0dffc2cd89242`
  - run 159 target marker: `20260501T141815Z-d6-clear-adsp-fw-sysfs-159-run/target-marker.txt`: `56450cb4544b38df0dd0aac1bfdbb2c6b0fa3eb57f87a1d3956ceb79025251f1`
  - run 160 summary: `20260501T143746Z-d6-clear-typec-fw-role-160-run-orchestrator/summary.txt`: `bd062726abc88c6730040057d76985c540919bd3881681b6b57f42fd687fd275`
  - run 160 host HID summary: `20260501T143746Z-d6-clear-typec-fw-role-160-run-orchestrator/host-hid-control/summary.txt`: `bde86621f698e740d894e265d461e28f602b2a40fd6b1c2408c62ab84b63b74e`
  - run 160 postmanual summary: `20260501T144310Z-20260501T143746Z-d6-clear-typec-fw-role-160-postmanual/summary.txt`: `f17268785c54db086700d29d396e7fd92fd4bc499b581ea7219177217b6ade8e`
  - run 160 selected metadata manifest: `20260501T144310Z-20260501T143746Z-d6-clear-typec-fw-role-160-postmanual/metadata-selected.sha256`: `d17d8e0241e46618834b23e7bdf0665ce3852bfd5e1c598574d42c8a1785da27`
  - run 161 summary: `20260501T145005Z-d6-clear-typec-phy-fw-role-161-run-orchestrator/summary.txt`: `61b2d5978a6c0c674698b0d0a27df0c5d0997ad6f9e1aff5fb98e715f01f3cfc`
  - run 161 host HID summary: `20260501T145005Z-d6-clear-typec-phy-fw-role-161-run-orchestrator/host-hid-control/summary.txt`: `e10f70205631524c513fef015e48ca7645f637141f8ae4a52bcc8cb67b2afef0`
  - run 161 postmanual summary: `20260501T145508Z-20260501T145005Z-d6-clear-typec-phy-fw-role-161-postmanual/summary.txt`: `4f5d767a3c31a526bbcfccac299b4c73f93409502360b1340dbc50e01bd014f7`
  - run 161 selected metadata manifest: `20260501T145508Z-20260501T145005Z-d6-clear-typec-phy-fw-role-161-postmanual/metadata-selected.sha256`: `251aaf2798d199ad4d3b1d6fe81c9ad62d3484051d55f036cdbea778cb69c27c`
  - run 162 summary: `20260501T150400Z-d6-clear-typec-phy-fw-observe-162-run-orchestrator/summary.txt`: `8ba9e6a13bb98e825f4938a9d1bbb974e3381a8a5a00a269449e3b294660b3a7`
  - run 162 host HID summary: `20260501T150400Z-d6-clear-typec-phy-fw-observe-162-run-orchestrator/host-hid-control/summary.txt`: `2890b339401a8281e14814b3384f6ddea7e21aee495c491c17e98abd74b765dd`
  - run 162 postmanual summary: `20260501T150906Z-20260501T150400Z-d6-clear-typec-phy-fw-observe-162-postmanual/summary.txt`: `a999a55c56965cce3757928d97bc0308c16c5dfc48bd13c89f6374dc535d270e`
  - run 162 selected metadata manifest: `20260501T150906Z-20260501T150400Z-d6-clear-typec-phy-fw-observe-162-postmanual/metadata-selected.sha256`: `8c4e969bd5112b77ade498ef16bed9d0696cf8de7c036af8b36503d94e80fa0e`
  - run 163 summary: `20260501T151748Z-d6-clear-typec-phy-fw-preonly-163-run-orchestrator/summary.txt`: `898ccfa7acaa7a685a3ed2595ed6088cd4b9e4b5713e23d4a818fe16f4695a65`
  - run 163 Android-return summary: `20260501T151844Z-d6-clear-typec-phy-fw-preonly-163-run/summary.txt`: `687caa02112360efe6652f73c879ddb928356741a7e401ab194578e17a2549d9`
  - run 163 target marker: `20260501T151844Z-d6-clear-typec-phy-fw-preonly-163-run/target-marker.txt`: `ea86a877195c2faac80d52532e5b6f9969842899e4ed4c20e09c096e27206161`
  - run 163 selected metadata manifest: `20260501T151958Z-20260501T151748Z-d6-clear-typec-phy-fw-preonly-163-postandroid/metadata-selected.sha256`: `ccbcdbe9d3f5da17d42f9ed809a009abafbae2b1a5e2ebf1917e3ef88220f995`
  - run 164 summary: `20260501T152511Z-d6-clear-typec-phy-fw-softoff-164-run-orchestrator/summary.txt`: `947ad55e7e669a8bbde05cb27063dab1fd849a02f5d0b8287b9d997003528006`
  - run 164 Android-return summary: `20260501T152607Z-d6-clear-typec-phy-fw-softoff-164-run/summary.txt`: `13937bfb863ef308daf47533186c2d3ef3ac741b29437f9f7a8de19907a7dfab`
  - run 164 target marker: `20260501T152607Z-d6-clear-typec-phy-fw-softoff-164-run/target-marker.txt`: `276bfc4eba78e218bb4fb50d2634a7ff056eeffe33d995c6aee4383ed4ba090a`
  - run 164 selected metadata manifest: `20260501T152706Z-20260501T152511Z-d6-clear-typec-phy-fw-softoff-164-postandroid/metadata-selected.sha256`: `1299310f26d2cc74dce12657c22f61e41216bdc92707f7515bb32b703638964b`
  - run 165 summary: `20260501T153250Z-d6-clear-typec-phy-fw-role-steps-165-run-orchestrator/summary.txt`: `c3daa00c2cf1dc33c278fb29f8c7095a02b6bb2ea8cf0265253f0e4961864ee1`
  - run 165 selected metadata manifest: `20260501T153428Z-20260501T153250Z-d6-clear-typec-phy-fw-role-steps-165-postmanual/metadata-selected.sha256`: `5302aa58af15aa654809bdb0f8fb881b0e0de083d70902a6f40de01d255db7da`
  - run 166 summary: `20260501T153952Z-d6-clear-typec-phy-fw-source-ssusb-166-run-orchestrator/summary.txt`: `c0db80b6f98d5df2fa5ce7a017db704b61ed5e3dddc5962c3c725ad55e6a307d`
  - run 166 Android-return summary: `20260501T154046Z-d6-clear-typec-phy-fw-source-ssusb-166-run/summary.txt`: `89e3b1a9769a0ccfa7ebac6150dfbd35428d44d32250c08d63bd16f970a2c3bc`
  - run 166 target marker: `20260501T154046Z-d6-clear-typec-phy-fw-source-ssusb-166-run/target-marker.txt`: `4f97fe36def2a9401645a10c51fd902785218024159f66b596d30ec15674d322`
  - run 166 selected metadata manifest: `20260501T154145Z-20260501T153952Z-d6-clear-typec-phy-fw-source-ssusb-166-postandroid/metadata-selected.sha256`: `8497e260dda6d7b3872ebfeb03537e0eac1966686f5032b354bcf8d16db807c5`
  - run 167 summary: `20260501T154654Z-d6-clear-typec-phy-fw-dataonly-167-run-orchestrator/summary.txt`: `7e1569059f31d19b84919f976dc9df6ca514ab1652000e5515044cf8ab60b9df`
  - run 167 selected metadata manifest: `20260501T154830Z-20260501T154654Z-d6-clear-typec-phy-fw-dataonly-167-postmanual/metadata-selected.sha256`: `5ecaba533aa21733782ef11abfa82144d65720127cc20ea7a342853407af3591`
  - run 168 summary: `20260501T160108Z-d6-clear-typec-phy-fw-classdata-168-run-orchestrator/summary.txt`: `69020e195c7ed194ff737e7650dbd3fae7af8b5f9147b3292329767e219e29ef`
  - run 168 Android-return summary: `20260501T160206Z-d6-clear-typec-phy-fw-classdata-168-run/summary.txt`: `d05461eee1c8f64ea214a774a4f1267cb1f3eaebea435632540d8437fc2ccc91`
  - run 168 target marker: `20260501T160206Z-d6-clear-typec-phy-fw-classdata-168-run/target-marker.txt`: `31ce528485652e8fda9cf1d000d2c80ca47b5f347aa40bf5975ce8b983945749`
  - run 168 selected metadata manifest: `20260501T160300Z-20260501T160108Z-d6-clear-typec-phy-fw-classdata-168-postandroid/metadata-selected.sha256`: `cfc5d603078f25904d6724f515bd080c3598b4194168fada163c891b815c530c`
- Selected OTA partition extraction on `expose-builder-nothing-primary`:
  - extraction root: `/home/ccheever/expose-build/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635/selected-extract`
  - `selected-partitions/odm.img`: `b5fa69381fc994bf1e44b1e932a1a8990a46668a0850339c94fc8d968d379ece`
  - `selected-partitions/product.img`: `d573cff9b2de77a9a22a2e35953caa96f66c0f4ce3d8795d6c6a61f23387dffc`
  - `selected-partitions/system.img`: `f040ad929d8c883b5a5fb8fc0ed877668857255a0f166b46bb7e6e65b538cb3f`
  - `selected-partitions/system_ext.img`: `1839d2a0664f1ca8ac75e60f411a60e2ac1979356c6b23d4c8e8a442fe1c4499`
  - `selected-partitions/vendor.img`: `798742f951d96e7ba67c4a225f745c74af64d179706a1b068808228230c7fba1`
  - `selected-partitions/vendor_dlkm.img`: `91bff4786ba0fec29fc8341e1e80f82c8df9d5708a12000738249859385059e5`
- Stock USB userspace files extracted from the same OTA:
  - `vendor/bin/hw/android.hardware.usb-service.qti`: `bd6ee4215ee8bf045d5cb319513670fb52d4eb8158b00ea433c5bd3cead8367f`
  - `vendor/bin/hw/android.hardware.usb.gadget-service.qti`: `926f3827c60a61873b89370b62bf36591feb50894c03caabfe15aacbb08c6b7d`
  - `system_ext/bin/usbudev`: `5c3b316944d4e699fc34364276eabc710c83fce5cc13d17c682751b45e7914dc`
  - `vendor/etc/init/android.hardware.usb-service.qti.rc`: `d930596fd5216cd2969f758467e5c3fa150cd0f4cab83b7c4a0eb69d425efb7e`
  - `vendor/etc/init/android.hardware.usb.gadget-service.qti.rc`: `a48811734df0bd68e031839bd5b3fd21d4c892ec1e8e063ec202c784f7a58aa8`
  - `system_ext/etc/init/usbudev.rc`: `0290dd411ae66cd45703e845fc50d3c79c26177f8dcdb3e692ffacda6fccd451`
  - `vendor/etc/ueventd.rc`: `0100c1008286e68d791de1972fe3578490e5024dac09291d0a8033ceff9cd61e`
  - `vendor/build.prop`: `38aac0c91e07d14c12900e697fd883cf91828b7f9addca8d4dd3c334dfa57826`
- Stock module dependency files on `expose-builder-nothing-primary`:
  - `/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/unpacked/_peek_vendor_with_display_rails/lib/modules/modules.dep`: `feb70cf53b21b4807ef5a37f22d6db5eed712ef9b17c5aa6db5c19ee9d20a6d8`
  - `/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/unpacked/_peek_vendor_with_display_rails/lib/modules/modules.softdep`: `47715659189d69ee46b39f1b3dc61bc0ee29b1b8eb283d757a59a7df72c149a6`
- Android common kernel source used for source-path inspection: `/home/ccheever/expose-build/kernel/android-common-6.6-2025-07_r10`, commit `3637f4904cf55eb3e7eccb9d747d754a4e199740`
  - `drivers/usb/typec/class.c`: `2e6516304777ef35d416d79cfb46c9f1581692320a0fa95b61df2e068c0a8a0b`
  - `drivers/usb/typec/ucsi/ucsi.c`: `284692accb1571ac2b872fca3b0a8a271ccacca26b357016329916e3f9f50941`
  - `drivers/usb/typec/ucsi/ucsi_glink.c`: `3a128c2360290c05177d19fc97afb8799ad5881a33b2e32dc60a744a7eba4c8f`
  - `drivers/usb/roles/class.c`: `05f664da8a54270ee4aaf45cc92f5084aacaeee4f31ac5fb45257f3042ad4f33`
- Qualcomm USB HAL source used for stock userspace source-path inspection: `/Users/ccheever/expose-build/source-cache/qcom-opensource-usb/core-technologies.lnx.15.1.r15-rel`, commit `a02021c9a032bd4febca862cbdb91af5c8ef33d6`
  - origin: `https://git.codelinaro.org/clo/la/platform/vendor/qcom-opensource/usb.git`
  - branch: `core-technologies.lnx.15.1.r15-rel`
  - `hal/Usb.cpp`: `24a8c1beb337feed681bedd7b50ec43cb2e715a1c397b5d2b243d93e4d85cb2f`
- Current staged diagnostic payloads:
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-ucsi-kmsg-durable-target.rc`: `06eaa08dc2a3268149be2e6bdaa36bbd838facdd04e42f78345d1a5092ec30e9`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-ucsi-observe-only-target.rc`: `e1cd624d86cb7cfafcfec502e4c34e469d24c8f470b08ba697e9b8909c970463`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-ucsi-marker-first-target.rc`: `2938d2c8d8032bd68011342cb083416bfe2c4919c09955cfaf7df86fb116c621`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-ucsi-step-marker-target.rc`: `d4a40d98e5c93d586b0ce4e3988d69182fe4e8ca94a0c9be9060ad9906d73d2c`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-ucsi-step-marker-no-ucsi-post-target.rc`: `be141d9fb69029d91bc39a3f61d0a597fb755e160979eb192363cb76307711ae`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-ucsi-quiet-post-target.rc`: `23fae384b92e98108e58152c073874f193534bc6ad8a509e8e0cce1478b56e6d`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-ucsi-quiet-wait-target.rc`: `4f8c01fc376515c072ed8c58e8925b66a75c5bb7d4482f65a4836bafe1dd6c4c`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-pmic-rpmsg-sysfs-target.rc`: `4cca627a4204fa70953791df612f884e07f05844b939136055ba413f291916b8`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-pmiclink-sysfs-target.rc`: `661d68906e217b7dbdd5ff10d4fbc150eca50eef07e7077ee94ae225fd98be70`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-adsp-pas-sysfs-target.rc`: `1ab29b869a425eea192949ea51a317875033a5beba19dcfe15a4b2fc57b96c48`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-smp2p-adsp-sysfs-target.rc`: `60df57c201ec370f062c19375a99046681640870a979a761f57321269631dc2a`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-adsp-fw-sysfs-target.rc`: `9cf893bc353c64e4111a8cce5c319e0e5c24a81d6415355528b1ace16ae5ff01`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-fw-role-sysfs-target.rc`: `0f6e9242beb25a81053b7ff3b501579d9f6e981952a738dfd2a9d17359db2856`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-role-sysfs-target.rc`: `795f3229a8cc40a1a273159bf85a1f5dc0c95c825a95214defec8e1e62312a87`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-observe-sysfs-target.rc`: `073a7c8a81abfccae13ec037a648f2c276306f9aad3b4581553c57ef0ed66ec4`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-preonly-sysfs-target.rc`: `2328ee914ebb0831fd27edd9fd228d7fada9212c9bdc30485e5f5ee8422330c8`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-softoff-sysfs-target.rc`: `ef02d0875f74cb96ba799108b309d0086e1a8fc526081ad3c66ce277c5a4567b`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-role-steps-sysfs-target.rc`: `76478f60b37a0eb24a54b75b2fc0fd47e0ed87999de1958ecace698bb311294b`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-source-ssusb-sysfs-target.rc`: `aee7aea0275e56d0b1c857c99c584fca572cbe675c1d9ab2e0467c80850d9161`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-dataonly-sysfs-target.rc`: `929bfd12599435265ebeed93902aa9d660a7f54e0cc96858db7a8f8d6d38f01b`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-classdata-sysfs-target.rc`: `5f12c54e980c9d149a015d8d6e1e9de3e3c4cca6460235c3bc43b61d0fdaf83f`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-classdata-kmsg-sysfs-target.rc`: `4afa0b617ecba36f3fa46d20789ea3045fe5583cacfa86f629d7161402a7d07f`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-classdata-kmsg-immediate-sysfs-target.rc`: `de43acf822212cbdd9975f44de0e0416119439c3446a3bbb0f202c92819da97f`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-classdata-kmsg-immediate-171-sysfs-target.rc`: `c361e57430f8e3c6d054bb843eb80f2b354765fd2d22e404295cce43598093f4`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-pd-wait-readonly-172-sysfs-target.rc`: `19959292302fdbfac19b4abf20b03544ff2a1e598c112e31d8abc440a9dc1bcf`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-pd-late-readonly-173-sysfs-target.rc`: `689669c55258c3d0cbd88851b4171306e94c777da3bdc84fc89c126baf5cc5de`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-pd-waitpath-readonly-174-sysfs-target.rc`: `980abb9f7e83c29427319d7e4fc04cfb3554f11d67d118e7e9ab0bc79877474e`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-pd-hidwait-readonly-175-sysfs-target.rc`: `d131f7cd1ebcdd630ef085c69fdb5e5ad462dcbf90453484f23434a965f36fb5`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-pd-dispatchdelay-readonly-176-sysfs-target.rc`: `886cfd7e7290788165298c1bfbb098ed264a0620b75493ceee6e8ef91bede646`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-pd-dispatchdelay-readonly-177-sysfs-target.rc`: `515affcd4e2f3d49e96aab7f9279788856eb71c12eef67617f1341d8815f3973`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-gadgetoff-classdata-178-sysfs-target.rc`: `9bee8c5c5d953a13c0619f4b1b421ae93c2700869b61acc30f8494591ee60ba1`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-fullclosure-readonly-182-sysfs-target.rc`: `c599dbd36d6dbdce539f11e5f1092ede5f434b88caf462ac1ba46cee33cfa7f9`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-orderedclosure-readonly-183-sysfs-target.rc`: `5c7ef9448bceaaccd51a1ecead3420941f1d8c47ee9a950f6d1d6ae30e15d678`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-moduleload-185-sysfs-target.rc`: `c014ec381a70d2d366452ceac7af4396b4994750713e748ff85a9cc3555f0fd7`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-moduleload-186-sysfs-target.rc`: `a4e28d63cc6ce5a10d05c0f4f8a368f33f5f1bd51c95434144145686348f06e5`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-moduleload-187-sysfs-target.rc`: `47b5ee371cd12dc0b85afc29acf2412ec74358da7d8c2b29a8c2aeeec7d18075`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-uevent-watch-readonly-188-sysfs-target.rc`: `529264a9125cf3f49efd888eafff0f05505b124f25416b007500d461abf1dfda`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-typec-phy-fw-classdata-fixed-189-sysfs-target.rc`: `cf938af7c635240d6efb8ed9717e9d660ae050edcdaed0fdfa8b5d3c6ddeedb4`
  - `src/phase0/nothing-builtin-init/payload/expose-keyboard-usb-role-switch-host-190-sysfs-target.rc`: `2de417d911f5947336048eed29074f9c957ec04c528ab972e8eb376e878ad531`
  - `src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-ssusb-host-metadata-target.rc`: `89eedb5f4652a010355434197aea450cb14ca34ef90ac9960dd05ab03a1beccf`
  - `src/phase0/nothing-builtin-init/payload/expose-tool.c`: `6de810dd5215ddbc191461d34482f273d284ce336afa89a9d34f86a79b624b0a`
  - `scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh`: `5b1770688871422301b666ea5072ecaefd79dbf8be85c162f18a57fdba722b7f`
  - `scripts/run-nothing-phone-clear-pre-keyboard-status-probe.sh`: `a014269f6e293789a3662912045b16ffda53c1821a08167c9807ab7d35bd07f5`
  - `scripts/run-nothing-phone-boot-probe.sh`: `899cd33260396d5e78649035384af65c99b62d1e1c87dfe1fbfc5151b1c804d3`
  - `scripts/collect-nothing-phone-probe-evidence.sh`: `08b15a5343ca9d15938d8db8f28aa009628c33aa028a62184827439d6db51609`
- 188 read-only build (LLP 0130 §U2 unattended build, staged on `build-machine`):
  - boot.img: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-builtin-native-stage0-keyboard-typec-uevent-watch-readonly-188-clear/boot.img`
  - boot.img sha256: `1b82862372a0e717396c9652e5f088af31ff6c6848e890adddacacccadf64312`
  - replacement_kernel sha256: `4f92bc35baf420170c25e9a4d2c7f9c8e7dfd116f7b658461eb4bb4121251783`, release `6.6.92-android15-8-g3637f4904cf5-ab13944661-4k+`
  - initramfs/expose-rc sha256: `529264a9125cf3f49efd888eafff0f05505b124f25416b007500d461abf1dfda`
  - initramfs/expose-tool sha256: `0b8bfa76286befb86815f2770d95944702fe6df0effa8682a7c572790a6dddc1`
  - initramfs/expose-init sha256: `8f8ceb74b762681445adc52ca9e9a5e55daf4e24fa5a609e8e58774fa8385f3b`
  - initramfs manifest sha256: `787d8407265fe5d18816220ec0b8f0a035777c9673d95223e6efff46d2a0170e`
  - run capsule: `docs/nothing-uevent-watch-readonly-188-capsule.yaml`
  - built_at_utc 2026-05-01T20:29:24Z, repo commit `4211198517e491d52ec18476bccd492554e54aeb` with the 188 RC rsynced atop the existing `build-machine` working tree
- Fixed vendor_dlkm closure builds after the extra-module load-list correction:
  - run 187 boot: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-moduleload-187/boot.img`: `c206e800569fcbba6897125bbdc5c8e3a69c572933980d3ac58b47c946acdea4`
  - run 187 stage0 payload manifest: `9ae4bf589ca8e6fac0ec6fa1ec17c7da39792845728b9053a342e92475e2570a`
  - run 187 vendor-module manifest: `59743fe0daef0a2f74dc442e820834814c99f9f3b00510d34c995352d77d2340`
  - run 189 boot: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-classdata-fixed-189/boot.img`: `56227ffe6cf4d33d62f568191df14eb282c6e12b38c5b797916819c067fe4060`
  - run 189 stage0 payload manifest: `75652868eec7f79673dbf31e81062f6530876e91f5d67a37fc1e168d41bb65ba`
  - run 189 vendor-module manifest: `dd009c190ceb6af19b1072704aa6b36a682e4ece4259e37b4b1be1c3d4404122`
  - run 190 boot: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-usb-role-switch-host-190/boot.img`: `65f51b2ba767236dcbe4e3098727f4e8b1002b28b66353d94c9fcbd491c6df8e`
  - run 190 stage0 payload manifest: `dba96ef693a27f367a15ff44c64cc375191d31467a8d8c9cd58b608d261f9672`
  - run 190 vendor-module manifest: `084cb1ef9abd816932e3b5b7fa68d424e3de722ce56a2b0afded40c633766da1`
  - superseded build-only 191 boot: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d4-clear-keyboard-ssusb-host-metadata-191/boot.img`: `13f717ca5c9a57ccd7ed3f7af23476791f0cb8c295401bb8483f7229fe42f72b` (do not run; native init still had periodic `USB_ROLE_FORCE=1` device-role writes)
  - corrected build-only 194 boot: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d4-clear-keyboard-ssusb-host-metadata-194/boot.img`: `f72e9af79e675283cc3f259f288f2d0a050a555777da5c3e8f01b5df90f64cb7`
  - build-only 194 stage0 payload manifest: `8db7ee1259f4f32895bbfc89764a4909e8ff9cc0f57b364f0615782877abd564`
  - build-only 194 builtin initramfs manifest: `c53860b54669e11b6e49581bb4f22cd8e1b03ea32eb167bec5c8477d61491b67`
  - build-only 194 vendor-module manifest: `020f46db73affe224dfe5b498b0a00bae813680f9cc422f27f7dda6e758d4bb4`
  - build-only 194 extra-module manifest: `519c5b0526d9926b16b489efd4aa20905af48838057b8327d538bf583d0cb7d2`
  - build-only 194 extra-firmware manifest: `421a23d926d8b4dabb3845adf19e01fa0d7f54a5d762bec92680303a4c6127e8`
  - build-only 194 native init: `9e6168411b18aa7e03bd93d355b7cb40e6dc83a7ec2d14ef8d7c91fcb61fbde5` (`native_init_stage0_usb_role_force=0`, `native_init_stage0_usb_driver_diag=0`)
  - build-only 194 payload binaries: `payload/expose-tool` `1e4fb5c5b7ec4702612fb9d08d0ed0cc1bb50ccc7fe0d4d9cb6ec842e7e062c0`, `payload/expose-rc` `89eedb5f4652a010355434197aea450cb14ca34ef90ac9960dd05ab03a1beccf`
  - build-only 194 attended run capsule: `docs/nothing-d4-clear-keyboard-ssusb-host-metadata-194-capsule.yaml`
  - build-only 195 boot: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d4-clear-keyboard-ssusb-evdev-195/boot.img`: `b48f8dd19dfd3787f5755abe8d7e188cb2e4e29a43f8d9388969819eefa85d43`
  - build-only 195 stage0 payload manifest: `6bc0dc28dc5f47c8f091af8e580c40a8407c87efa9bdc58feef09907ec371bff`
  - build-only 195 builtin initramfs manifest: `0e11994ae86a063193720e78cb3524d9f19ec7bcd405264838226074cd4720ce`
  - build-only 195 native init: `2af3a4191d88496bdd5beb93546be0343b20667102682b5bbc29abedc203ee69` (`native_init_stage0_usb_role_force=0`, `native_init_stage0_usb_driver_diag=0`)
  - build-only 195 payload binaries: `payload/expose-tool` `1e4fb5c5b7ec4702612fb9d08d0ed0cc1bb50ccc7fe0d4d9cb6ec842e7e062c0`, `payload/expose-rc` `779adb681b3b29884c0ac2262281205876ae02317267f14cfb69b87567c54fe3`
  - build-only 195 attended run capsule: `docs/nothing-d4-clear-keyboard-ssusb-evdev-195-capsule.yaml`
  - build-only 196 boot: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d4-clear-keyboard-ssusb-command-196/boot.img`: `93f95ad275ade7ec4afd8138547513e53ead122b705a37278ef83d9c1ad0be94`
  - build-only 196 stage0 payload manifest: `fcff418e9080dfae568bdbabc30be0bd577aa1926cf5944fadfb3769947a3405`
  - build-only 196 builtin initramfs manifest: `c1b9d52941394e053d3d0b3d95153a4c3099408893e1370cbd9fc9bd2dbba96c`
  - build-only 196 native init: `c2ec6391bbcce51981924b2c00ea434521083b13aa831f01250083315de28f7e` (`native_init_stage0_usb_role_force=0`, `native_init_usb_driver_diag=0`)
  - build-only 196 payload binaries: `payload/expose-tool` `5b9a0007fefa5ee54cc34c9c27cfde324025eff4dfc254c31e5005934b5e1332`, `payload/expose-rc` `07e2d35ec9dd1dce9e28e9e9b2eb18b837787712e76503f423f35ebb2b197500`
  - build-only 196 attended run capsule: `docs/nothing-d4-clear-keyboard-ssusb-command-196-capsule.yaml`
- Attended manual-switch run 194, 2026-05-02 UTC (`fastboot boot` from the
  direct Mac cable, then operator moved Clear to the powered hub + keyboards
  after upload):
  - manual run bundle:
    `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260502T090848Z-d4-clear-keyboard-ssusb-host-metadata-194-manual-switch`
  - post-Android evidence:
    `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260502T091419Z-d4-clear-keyboard-ssusb-host-metadata-194-fixed-collector-check-2`
  - pre bootloader bundle:
    `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260502T090311Z-pre-d4-clear-keyboard-ssusb-host-metadata-194-manual`
  - post bootloader bundle:
    `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260502T091211Z-post-d4-clear-keyboard-ssusb-host-metadata-194-manual-switch`
  - boot image sha256:
    `f72e9af79e675283cc3f259f288f2d0a050a555777da5c3e8f01b5df90f64cb7`
  - result: phase marker reached `done`; `ssusb` role was `host` before and
    after the diagnostic loop; `xhci-hcd.1.auto`, `usb1`, `usb2`, hub devices,
    `hidraw0..4`, and `input0..7` appeared; kmsg shows `Dell KB216 Wired
    Keyboard` and `Yiancar-Designs NK87` HID/input devices enumerated under
    `usb-xhci-hcd.1.auto`.
  - caveats: `/dev/dri/card0` was absent after the manual cable switch, so the
    RM69260 DRM diagnostic frame failed at open (`errno=2`); `/dev/input` was
    not synthesized in stage0 even though `/sys/class/input` exists. This is D4
    USB/HID enumeration progress, not an on-screen shell/input proof yet.
- Attended manual-switch run 195, 2026-05-02 UTC, reused the 194 topology but
  replaced the DRM dependency with an evdev observer:
  - post-Android evidence:
    `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260502T093106Z-d4-clear-keyboard-ssusb-evdev-195-postandroid`
  - pre bootloader bundle:
    `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260502T092838Z-pre-d4-clear-keyboard-ssusb-evdev-195-manual`
  - post bootloader bundle:
    `/Users/ccheever/expose-build/firmware/nothing-4a-pro/bootloader-state/20260502T093115Z-post-d4-clear-keyboard-ssusb-evdev-195-manual-switch`
  - boot image sha256:
    `b48f8dd19dfd3787f5755abe8d7e188cb2e4e29a43f8d9388969819eefa85d43`
  - result: phase marker reached `done`; `ssusb` stayed `host`; Type-C stayed
    `host [device]` / `source [sink]`; HID still exposed `hidraw0..4`; the
    observer opened 8 event devices and logged `payload_keyboard_observe_key`
    for `A`, `S`, `D`, `ENTER`, and Caps Lock-related key codes. The final
    observe line reports `devices=8 events=378 last_code=30 last_value=0
    last_name=A`.
  - caveat: the 195 rc used `160` for several optional directory snapshot
    limits even though the payload parser caps that argument at `128`, so some
    post-loop directory listing files were not persisted. This did not affect
    the evdev proof because the observer itself created/opened the event nodes
    and the kmsg USB/HID/input/key slices persisted. The rc was corrected after
    the run for future rebuilds.
- Temporary boot images tested after this note was started:
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-ucsi-kmsg-durable-146/boot.img`: `b0d9466b5af98b831fb288300785df7d599f621bfbee5e612a4e7029e3345813`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-ucsi-kmsg-durable-long-147/boot.img`: `a119b05c92518ae46db8a40c21d06ba68e2e34a0af48bbda58ac6548bfcda85b`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-ucsi-kmsg-waitonly-149/boot.img`: `c9b916cc49baa2c5150c41c0034def41575bc32132e46c7cab5b0dc0f703be32`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-ucsi-marker-first-150/boot.img`: `bec4f18aea6db5af6d479d90763ab7d097c3cb3b3bfa8b7a141535e7b82bad47`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-ucsi-step-marker-151/boot.img`: `44826de820dfe729a589d3db398efa8c888951c7742dc7a8022a958a7bd95b9f`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-ucsi-step-no-ucsi-post-152/boot.img`: `8c515dec8998fa210eb0692c1bb822cf3b384719cb62b5337f8c7f5f8a607719`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-ucsi-quiet-post-153/boot.img`: `c4dddb5f6cb009f1af901bb20618a4e4b486f8d5e0c6cce073a53ce769844979`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-ucsi-quiet-wait-154/boot.img`: `b4f8e400f094b684f433b7c7676f2d6bfd69f2e8baee6e339e7c76c859453d97`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-pmic-rpmsg-sysfs-155/boot.img`: `829c7f174b1d60c2151695a05edc96b8bd0f9bcb1476d784b91efc21cd7caf2e`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-pmiclink-sysfs-156/boot.img`: `9b549f6552aa8551de1374fd04a9f5843187f186870c9ea96f8454a54559b4ed`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-adsp-pas-sysfs-157/boot.img`: `59604a9b4bc26c99307f003101c3bb0f904c280fdccef5c92585f89db9967c82`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-smp2p-adsp-sysfs-158/boot.img`: `40f4726be95d2cf3dcf36d1d043fdb9859eeb3aa588b920a5dd4cb4cf9e42f19`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-adsp-fw-sysfs-159/boot.img`: `c8eee5853a1de42781d76b3086c9ea809b4ee4ab509f8c2662ea212b30c39bc3`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-fw-role-160/boot.img`: `9715d1d8543824d758f6ec67f1eb438979f778891ecd67d65547ed7440315abc`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-fw-role-160/initramfs-root-tree.txt`: `e2c0b22dd263951bf139d48cf47ea93b01a7fcdec9ff436604e791fe68e7cf83`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-role-161/boot.img`: `a54caccb04a8debec98526610a1ead1fc0a799909950b9500c820f72a7ab3466`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-role-161/initramfs-root-tree.txt`: `ad5f4f33eb82cf7c0e541f1e96f8e7806c8a72bc9f0da69ba7dd31558e1f865f`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-observe-162/boot.img`: `be0b7acc530d185a3bd31ad85e94bbea5739c206a79e227b68756e764676fd4a`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-observe-162/initramfs-root-tree.txt`: `59517f675c65a8f7db4957091ed46ec7496f8cac3c19a1e840cd7c1a3eedc521`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-preonly-163/boot.img`: `8aa36473cc1caf07476304753301b675c945328cbe6983da75654bb6727c8558`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-preonly-163/initramfs-root-tree.txt`: `b78ade939e7fe3987c9a06529f327cd2e2d4f8142aab5b4ba0f887977225b00a`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-softoff-164/boot.img`: `771a5a4607567691ccf80c356bb31fb8a76134e47111d47742f2cdcb1a730c35`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-softoff-164/initramfs-root-tree.txt`: `f31d43427e51f36df932fe34f6aff7d27784393a0da8b456cc20cde6f7033a31`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-role-steps-165/boot.img`: `4bc87e7a2a2320378c81d91b6feda2f430b5cc12aac7db824c3cd010ee3dde78`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-role-steps-165/initramfs-root-tree.txt`: `cb6f6503ccc80fc5f4d8f6a857be0534c81045f1a077f36a21206fceb7546008`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-source-ssusb-166/boot.img`: `ab326f4c2cd38581c736d4b2be3694dde99281db1c23a167ec90b9418944f5f2`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-source-ssusb-166/initramfs-root-tree.txt`: `29151cc5ab005d665658c3acbf39225304dabde182e820177f4b4f086e6688f5`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-dataonly-167/boot.img`: `eb66c261e0ff7bd5aa9aaefb8ab3b11c306b5b461929d3d6916617903ed7bc56`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-dataonly-167/initramfs-root-tree.txt`: `c29042b6318f437aa8781546b623a50524abc24740be5b8838bbe4b589a72354`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-classdata-168/boot.img`: `d04f29f9615f6ac93ccc7e0928a0d4b7c01da50ac993634f991e2b846add7ed3`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-classdata-168/initramfs-root-tree.txt`: `4009604e9be44e684bc0114b013648edae5d086e1b47523e58aacd279b6aab8f`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-classdata-168/extra-firmware-manifest.txt`: `421a23d926d8b4dabb3845adf19e01fa0d7f54a5d762bec92680303a4c6127e8`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-classdata-kmsg-169/boot.img`: `82789c57a7892a48fe1e5f7544162d95fcbbf305b6480dae994a90f9f31355d4`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-classdata-kmsg-169/initramfs-root-tree.txt`: `0676006f00086dd6c43939102a913cb38deb06beabc4587d27416a2d883d7ee1`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-classdata-kmsg-immediate-170/boot.img`: `60d91b67145d44ac57ed6998675df607fb83003bd66a4d910736d72356b80bbe`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-classdata-kmsg-immediate-170/initramfs-root-tree.txt`: `9ab84148fc33f152a29dd239164bc5fa53e064e146461b25eaa7d59448fb88b8`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-classdata-kmsg-immediate-171/boot.img`: `578bfe0f801214b390042013b17b455145a533a6693d4ff0f3358fb4d45a67ea`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-classdata-kmsg-immediate-171/initramfs-root-tree.txt`: `e1692ae36c14dd99cf98e6940dc8db7f9749456db82b57290b722e75fecc8be9`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-classdata-kmsg-immediate-171/stage0-payload.manifest`: `a8a1f0e3a1dd874b39b0a9def4277875fd51cc55fba1d7776d111be4fd71156b`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-wait-readonly-172/boot.img`: `709bed670eafc498b0749ac81a21b5fc66685aa5632017cd628202ba07965b06`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-wait-readonly-172/initramfs-root-tree.txt`: `8571023c9aad0f89d84f16a011bb16c9fc3e77c10bffe461889e8e46d5778329`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-wait-readonly-172/stage0-payload.manifest`: `cbda804ebf2722cb709cc763b6adb62ed53b9436225747dba99068adf2e23596`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-late-readonly-173/boot.img`: `a42b78a88e919f3b2c8d511de888f02d8f78eaa7ff89d006bd176aaccb8a4544`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-late-readonly-173/initramfs-root-tree.txt`: `d8aaad34582ef499b6b82855b143c2e16bec0256f406de240b6e15ffe58d0787`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-late-readonly-173/stage0-payload.manifest`: `709ca214141ec9417932f731170677675e0996128e33441640f1cff7a888108e`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-waitpath-readonly-174/boot.img`: `1b8a42a3c62a2f9943d0e41ec941533eb1a987150d10ccbbfd58c155ddb92433`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-waitpath-readonly-174/initramfs-root-tree.txt`: `d3f5f314cab9c5e45e710d6f5dc7b6fc0e2aebb3d3bc7611e6e261bde6425597`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-waitpath-readonly-174/stage0-payload.manifest`: `110091995f65755abe3162c4ce81b276557c794b4c4565c94473d87bee0add86`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-hidwait-readonly-175/boot.img`: `97953dedd17d92e421a29aa4912f89ad3de3f01491ff856d0d61f38387a1fb6c`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-hidwait-readonly-175/initramfs-root-tree.txt`: `7098c441e3a8de9bf9dddbcb06284702e2608b29e01b58be81a420fe2046587d`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-hidwait-readonly-175/stage0-payload.manifest`: `0c22c13e3833402d4215433a05180dd60d54060de98d9773a2966bf9a73fc296`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-176/boot.img`: `d656baa66974d16aa0b76311bb03abb76c671d816803e9505e4f036c06a39f5b`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-176/initramfs-root-tree.txt`: `a4ab3ade9413d8a2694b70bc83e9206d5544d9050f43872e783c698eb6a4f029`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-176/stage0-payload.manifest`: `653acbc15045d09aa4a1b63f14ca6ffeabd1b49f1ced6abcbc1276b3410f26a4`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-177/boot.img`: `386ae821ff7d428deec03506a56d44b0b77b81f109f6851453b636b22d60d83c`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-177/initramfs-root-tree.txt`: `bafeb6b718d556c5459b1d59056faf699275cef5cc851c1f9633cfbba8bbaac2`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-177/stage0-payload.manifest`: `897ed54d0da9929d5977b747fe0fc589119d30de235cc5e75ab99dde9ca28f1f`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-177/vendor-module-manifest.txt`: `84d67f202d64dd48344a1b18390f82680065d5ab21fefb22ceb72a9d4be43820`
  - `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-gadgetoff-classdata-178/boot.img`: `e7ece001ae996543b396e70113d85b8def99c23642de1941d1c31d906e002ed4`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-gadgetoff-classdata-178/initramfs-root-tree.txt`: `92f163dc200c31a8e3e1176326261048d81752f21d9a31a50308c5244a9a66ab`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-gadgetoff-classdata-178/stage0-payload.manifest`: `a6419b48db36c7b3d1fd6932f40d4f79b4cfd1da8c7fe5d450a60e12bef3961d`
  - `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-typec-phy-fw-gadgetoff-classdata-178/vendor-module-manifest.txt`: `355e61c141cb543105484dee01f2bb6916fddb66e07e204e5eb3880f7c1ef4e5`
- Run 159 retained build manifests from `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-adsp-fw-sysfs-159/`:
  - `extra-firmware-manifest.txt`: `421a23d926d8b4dabb3845adf19e01fa0d7f54a5d762bec92680303a4c6127e8`
  - `initramfs-root-tree.txt`: `bacf2fd02f641a0e4fcbdb40a63ce5e4d50cbe1bb58a18f58d7664003de9d36e`
- Run 151 retained metadata from `20260501T123807Z-d6-clear-ucsi-step-marker-151-postrestore/metadata-aconfig`:
  - `expose-clear-kmsg-pmic-pre-151.txt`: `8608457f8b5cc9e03d1846ff8489390ae19987f74fa3e8f7f53bd253d9824dbd`
  - `expose-clear-kmsg-pmic-post-151.txt`: `60c2bbb72ca08ecaf14a2e8593daf54eb4bbbf1ee7c282f96ba187f9668d85e5`
  - `expose-clear-kmsg-pdr-pre-151.txt`: `b599b9108d83d9a992ef9e354ea8b73c0e94a11612a32009fb62bec33e60750e`
  - `expose-clear-kmsg-pdr-post-151.txt`: `f132c7b193f21451c69ff3cf0fbc5674c26605bd7e5c961c359fa0c417678203`
  - `expose-clear-kmsg-rpmsg-pre-151.txt`: `c68e111816a921361c19b5837d96c190170211ea4046e94d58c79c7c4820ba44`
  - `expose-clear-kmsg-rpmsg-post-151.txt`: `932bba2afcc9e6fb70adb6816bd2c52cb4060a79a9dc43d9f405c9e11e27e433`
  - `expose-clear-kmsg-ucsi-pre-151.txt`: `716bb965f79da30fb8f8122b2f339c78603214769a37c02eab80e7b93ca52954`
  - `expose-clear-kmsg-ucsi-post-151.txt.missing`: `44f8c9c7a0b1fe4048bcefc0285c845cc998df4216f029fcb46914f4a1778f80`
- Run 152 retained metadata from `20260501T124345Z-d6-clear-ucsi-step-no-ucsi-post-152-run/metadata-aconfig`:
  - `expose-clear-kmsg-pmic-pre-152.txt`: `fe9521426ef1b90c9ec708f88419263a48ed383573f77e3d0841261b2b0a92c0`
  - `expose-clear-kmsg-pmic-post-152.txt`: `1be5a1c574ade1224008964a08559e59d699d433d86d95bcea06f9ebde9ce296`
  - `expose-clear-kmsg-pdr-pre-152.txt`: `b5e84b6a90faae71838dcf22e8a54e2331a3ccc9a901788ee2ecd8eb0fc49c69`
  - `expose-clear-kmsg-pdr-post-152.txt`: `c6e3427e671792d010361ddeb80a54ed5cc56311fb61b7768dacd15faeb00124`
  - `expose-clear-kmsg-rpmsg-pre-152.txt`: `e058fc5e19e5442386ac938c593215ba29a2b6386328991d53f8f5793999567f`
  - `expose-clear-kmsg-rpmsg-post-152.txt`: `25b98075e96010efb4c8f44d04711cbaf1df7da521d7b30dc9a5914b5803d88c`
  - `expose-clear-kmsg-ucsi-pre-152.txt`: `579f1e7bf3c9ef2371485cba2c23132efe5d82adb514eb63b90a125d3b9731df`
  - `expose-clear-kmsg-ucsi-post-152.txt.missing`: `98563284aa1da7cdd4baff8961941c88d3b79cb9b77d12c1aefaf336b259d90f`
- Run 153 retained metadata from `20260501T130137Z-d6-clear-ucsi-quiet-post-153-run/metadata-aconfig`:
  - `expose-clear-kmsg-pmic-pre-153.txt`: `7815951ae3fb5b03291ccb1476c5b3fd5e65d9c5fac3959792e84bb147b0ca81`
  - `expose-clear-kmsg-pmic-post-153.txt`: `491cc391aafb59eba2b92c002d5a27615371d69cde61dc86aedd378bc6010ff0`
  - `expose-clear-kmsg-pdr-pre-153.txt`: `d6095394f40bd2559396e48adb7c5ad08dca9009a5d0172c6db34cf31df68e3d`
  - `expose-clear-kmsg-pdr-post-153.txt`: `36f81a67455e87fc7d1b33c957c51ef027fd11ac7a161f070c6b30e1ca78c50a`
  - `expose-clear-kmsg-rpmsg-pre-153.txt`: `abc2ef362d007bf3b16844cc00d1c744fc048c3757f76cc2a192034e5138ebcd`
  - `expose-clear-kmsg-rpmsg-post-153.txt`: `d87357301534550841b4c46be8a3b1dac9a9035caf92e4de00a05188f3909b91`
  - `expose-clear-kmsg-ucsi-pre-153.txt`: `e1e9515535f6a586ffdb55b536d05daf716b8a6e5de3c0155a883ca1940060f5`
  - `expose-clear-kmsg-ucsi-post-153.txt`: `e1e9515535f6a586ffdb55b536d05daf716b8a6e5de3c0155a883ca1940060f5`
- Run 154 retained metadata from `20260501T131115Z-d6-clear-ucsi-quiet-wait-154-run/metadata-aconfig`:
  - `expose-clear-kmsg-pmic-pre-154.txt`: `586a17eedc0d0fdc2d399835f00b63bacbc14f5fb841cde1e51a547f16f8f980`
  - `expose-clear-kmsg-pmic-post-154.txt`: `c3c48af7dbd54684ca211f8cf0f1cf1145cf1dcaca8c12203a4449aa8044f425`
  - `expose-clear-kmsg-pdr-pre-154.txt`: `24407d95d0783f3532385b3ce2ab07a4b95a598878ba2d125efdb06be68363c4`
  - `expose-clear-kmsg-pdr-post-154.txt`: `8684f82bf8993fee757bbda31be6b18aee1de9b32d5a777d37832b6619aa00f5`
  - `expose-clear-kmsg-rpmsg-pre-154.txt`: `96ed8af4be3cc06022cb381096c385692eee6ca8bb5eecbe044157ba9e0fbcc1`
  - `expose-clear-kmsg-rpmsg-post-154.txt`: `fcbb4ed257d693d15b4714f6963ab79b2e72e3923f938666dc7e1796ec7c6668`
  - `expose-clear-kmsg-ucsi-pre-154.txt`: `67973662b1c16b7c8be55dd8d05d032e7b777e57e0ed6dfe637fbd2433351c4a`
  - `expose-clear-kmsg-ucsi-post-154.txt`: `67973662b1c16b7c8be55dd8d05d032e7b777e57e0ed6dfe637fbd2433351c4a`
- Run 155 retained metadata from `20260501T132502Z-d6-clear-pmic-rpmsg-sysfs-155-postmanual/metadata-aconfig`:
  - `expose-clear-kmsg-pmic-rtr-pre-155.txt`: `89698f90ff9f1afe3fbf950f5961fdcdbb5f0f1f1ea57d2e23691432b605f6ee`
  - `expose-clear-kmsg-rpmsg-pre-155.txt`: `f179146c4873bc72ce5e7668aadce0d7b8284eb64ce969d88360601b1439f0ac`
  - `expose-clear-remoteproc-pre-155.txt`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
  - `expose-clear-rpmsg-pmic-driver-pre-155.txt`: `8e7c53cfe20487cab3ae4d13d0b498ebb4ffbb53b80dec0fa504cda2e12241f2`
  - `expose-clear-rpmsg-devices-pre-155.txt.missing`: `0c1dd48afb82ee91f63528329d6237659f36f93503446d0d424227d3c2897ee6`
  - `expose-clear-pmic-parent-pre-155.txt.missing`: `92dc0bc8c0890e6de254f2734be801ad50412963f89ed6e6ab14f08461313a3a`
- Run 156 retained metadata from `20260501T133534Z-20260501T132942Z-d6-clear-pmiclink-sysfs-156-postandroid/metadata-aconfig`:
  - `expose-clear-kmsg-pmic-logs-post-156.txt`: `8b7c186d6eb4e2d8845b7e4c406d5d607f1e96f203189b89009316ac217ce29f`
  - `expose-clear-kmsg-pmic-logs-pre-156.txt`: `2fb5ad8ec5a43533360db1e6a3b506d4531b459c363e36334613da65682d74a6`
  - `expose-clear-kmsg-pmic-rtr-post-156.txt`: `49b37d6f2e6fae1d4efa629874ed60d7e67260afcb5f49309ade678377522bf2`
  - `expose-clear-kmsg-pmic-rtr-pre-156.txt`: `b1a2c171478cdcdf8d5e192b0c8d4de861cc34e60a2464e36a2137a10776e112`
  - `expose-clear-pmic-parent-post-156.txt`: `5000dfbda635bf4869b562a938da6f4b65fe5cc263f58ef1511ebc1f67430f71`
  - `expose-clear-pmic-parent-pre-156.txt`: `5000dfbda635bf4869b562a938da6f4b65fe5cc263f58ef1511ebc1f67430f71`
  - `expose-clear-remoteproc-post-156.txt`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
  - `expose-clear-remoteproc-pre-156.txt`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
  - `expose-clear-rpmsg-devices-post-156.txt`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
  - `expose-clear-rpmsg-devices-pre-156.txt`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
  - `expose-clear-rpmsg-pmic-driver-post-156.txt`: `8e7c53cfe20487cab3ae4d13d0b498ebb4ffbb53b80dec0fa504cda2e12241f2`
  - `expose-clear-rpmsg-pmic-driver-pre-156.txt`: `8e7c53cfe20487cab3ae4d13d0b498ebb4ffbb53b80dec0fa504cda2e12241f2`
- Run 157 retained metadata from `20260501T135028Z-20260501T134608Z-d6-clear-adsp-pas-sysfs-157-postandroid/metadata-aconfig`:
  - `expose-clear-adsp-platform-pre-157.txt`: `c151f01706e57a56a46101bd817d1f20f187c6ffedc748a6a20ecc4c597bd5b8`
  - `expose-clear-adsp-platform-post-157.txt`: `c151f01706e57a56a46101bd817d1f20f187c6ffedc748a6a20ecc4c597bd5b8`
  - `expose-clear-q6v5-pas-driver-pre-157.txt`: `8e7c53cfe20487cab3ae4d13d0b498ebb4ffbb53b80dec0fa504cda2e12241f2`
  - `expose-clear-q6v5-pas-driver-post-157.txt`: `8e7c53cfe20487cab3ae4d13d0b498ebb4ffbb53b80dec0fa504cda2e12241f2`
  - `expose-clear-remoteproc-pre-157.txt`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
  - `expose-clear-remoteproc-post-157.txt`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
  - `expose-clear-rpmsg-devices-pre-157.txt`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
  - `expose-clear-rpmsg-devices-post-157.txt`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- Run 158 retained metadata from `20260501T140040Z-20260501T135617Z-d6-clear-smp2p-adsp-sysfs-158-postandroid/metadata-aconfig`:
  - `expose-clear-adsp-platform-pre-158.txt`: `bfb8eefb9afd4edb92377eb4441f162884201335523c8fbc60e752fef2a09ffa`
  - `expose-clear-adsp-platform-post-158.txt`: `bfb8eefb9afd4edb92377eb4441f162884201335523c8fbc60e752fef2a09ffa`
  - `expose-clear-q6v5-pas-driver-pre-158.txt`: `015372db6db6bf14fd69ef2b16fe31beb9c789cc075126801d0a3cdc3e72bef6`
  - `expose-clear-q6v5-pas-driver-post-158.txt`: `015372db6db6bf14fd69ef2b16fe31beb9c789cc075126801d0a3cdc3e72bef6`
  - `expose-clear-remoteproc-pre-158.txt`: `946c175c067c63b88ef67da16402ba687f04381e89e5ab47a9070bf0fbed4b68`
  - `expose-clear-remoteproc-post-158.txt`: `946c175c067c63b88ef67da16402ba687f04381e89e5ab47a9070bf0fbed4b68`
  - `expose-clear-rpmsg-devices-pre-158.txt`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
  - `expose-clear-rpmsg-devices-post-158.txt`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
  - `expose-clear-rpmsg-pmic-driver-pre-158.txt`: `8e7c53cfe20487cab3ae4d13d0b498ebb4ffbb53b80dec0fa504cda2e12241f2`
  - `expose-clear-rpmsg-pmic-driver-post-158.txt`: `8e7c53cfe20487cab3ae4d13d0b498ebb4ffbb53b80dec0fa504cda2e12241f2`
  - `expose-clear-pmic-parent-pre-158.txt`: `5000dfbda635bf4869b562a938da6f4b65fe5cc263f58ef1511ebc1f67430f71`
  - `expose-clear-pmic-parent-post-158.txt`: `5000dfbda635bf4869b562a938da6f4b65fe5cc263f58ef1511ebc1f67430f71`
- Run 159 retained metadata from `20260501T141815Z-d6-clear-adsp-fw-sysfs-159-run/metadata-aconfig`:
  - `expose-clear-firmware-pre-159.txt`: `77952b5eb7a22a6e25b4ced31b1c6e9b8ac803d06f16736e89443acff2e8639d`
  - `expose-clear-firmware-post-159.txt`: `77952b5eb7a22a6e25b4ced31b1c6e9b8ac803d06f16736e89443acff2e8639d`
  - `expose-clear-kmsg-firmware-pre-159.txt`: `5447b98669ce753ea7155174e4a7b2fc56fb5027f550e56e1ed3ef9d85088089`
  - `expose-clear-kmsg-firmware-post-159.txt`: `cc8ae122ecc17cc1528d13616267cdb034b24c9e7a3aa04f468b815a022e2a77`
  - `expose-clear-kmsg-remoteproc-pre-159.txt`: `446583aa727e728191c9fc27cb3c5ebb9b711baaf6bdf5a63d5e8c9fc14ec24f`
  - `expose-clear-kmsg-remoteproc-post-159.txt`: `4e1789a9c4ab778e3ba1fc9774cf109a90c5996cdd8d07f46b0b02a15af62959`
  - `expose-clear-kmsg-q6v5-pre-159.txt`: `48d9158d3820662ee4c026668b81aadee6b2afff13c042cd8a2c63c80890ac28`
  - `expose-clear-kmsg-q6v5-post-159.txt`: `e72724a57bfc48563f64cc5207115df15708a2d344048cc12ca203b10ce9c4ae`
  - `expose-clear-kmsg-glink-pre-159.txt`: `e64ce4eca4502022a2649bfb5b0064afd78570510207f91979f238a33e56cb72`
  - `expose-clear-kmsg-glink-post-159.txt`: `e5d55d5ba1d7a159b69b0c3d281c0aa35c9de9114d0ec9ecf50cfe2c57397a27`
  - `expose-clear-adsp-platform-pre-159.txt`: `bfb8eefb9afd4edb92377eb4441f162884201335523c8fbc60e752fef2a09ffa`
  - `expose-clear-q6v5-pas-driver-pre-159.txt`: `015372db6db6bf14fd69ef2b16fe31beb9c789cc075126801d0a3cdc3e72bef6`
  - `expose-clear-remoteproc-pre-159.txt`: `946c175c067c63b88ef67da16402ba687f04381e89e5ab47a9070bf0fbed4b68`
  - `expose-clear-rpmsg-devices-pre-159.txt`: `8fe7b849e6652aab0d7f692f0d96a90da0a12fae7513286c7a60e6c204c20b0d`
  - `expose-clear-rpmsg-pmic-driver-pre-159.txt`: `f0e7480154d2b1ea7f5f60ef2c5e34bd1957caf9da65132af2d28869ec82a737`
  - `expose-clear-pmic-parent-pre-159.txt`: `38512df1a9c7f29f544821f6e4c01c2de9874edb36cfc31feaf22730054cc107`
- Run 160 retained metadata from `20260501T144310Z-20260501T143746Z-d6-clear-typec-fw-role-160-postmanual/metadata-aconfig`:
  - `expose-clear-typec-fw-role-160-phase.txt`: `907f872f267e86c261994d67557416d878a1d710e5c6aec18835d512cf785085`
  - `expose-clear-d4-keyboard-hostdiag-live.txt`: `c57b8fbfbc5c3abd95831ceb46bc7972e8018f6a99993fbcdaec846ce74393ff`
  - `expose-clear-ssusb-pre-160.txt`: `1f324d468cce5aec61839330e0293ba2bae12fa6f40fba3d10e3c5a6e1e47030`
  - `expose-clear-power-supply-pre-160.txt`: `4384569f852fe21985d57c0c6b13c5d2500d9cbe6869454841b5548cc86b26e6`
  - `expose-clear-kmsg-ucsi-pre-160.txt`: `df715636fd115e90b4cd9339307a165d56a87111b8c507c769d20de0afb7a436`
  - `expose-clear-kmsg-typec-pre-160.txt`: `93736613694b7f438ce6333177632d20a81ff921c9415b64c0a1f08072940073`
  - `expose-clear-kmsg-dwc3-pre-160.txt`: `ab1d080903e09535c513f9e0690f613182300fbf95c633daf500e14a0e172943`
  - `expose-clear-kmsg-xhci-pre-160.txt`: `80e618da0ff9170c7e4a77f6da74db07350a0d8bd967fae2a1f914472c8da82b`
- Run 161 retained metadata from `20260501T145508Z-20260501T145005Z-d6-clear-typec-phy-fw-role-161-postmanual/metadata-aconfig`:
  - `expose-clear-typec-phy-fw-role-161-phase.txt`: `31147a4940612d259f6a731a979470ae6f89c72cb1376d0c00c0e215a5af46da`
  - `expose-clear-ssusb-pre-161.txt`: `b8265694399590aad1280899cfa95055c06ad475a7dbb58c6301fa6653c605b7`
  - `expose-clear-dwc3-pre-161.txt`: `545dcb8fb55abe5083079ab5d4b561c9c92f137e3e5c649f1413c73b4a1cc6b9`
  - `expose-clear-typec-class-pre-161.txt`: `3fe9c9ebbaaaa32429c772f046138fe3ea7cb076c215009c2c4a4134ccbf3615`
  - `expose-clear-typec-port0-pre-161.txt`: `40d96ad022923f1f1e2e2e77892f8d3f50647d8cc2c39dd7fef720dca42e2172`
  - `expose-clear-ucsi-power-pre-161.txt`: `c632d574844884d1719ce425ece386850a57196009aa866d6a7478b3752eefeb`
  - `expose-clear-usb-role-pre-161.txt`: `f694be677fa07135ce659d0cd86e1a5d7d13b53de61e4a4b690f11d31908f5e4`
  - `expose-clear-kmsg-dwc3-pre-161.txt`: `ec0b9c2b1b46870d0ff56ef8ec36fd5c710b318bf1aaf49111e7c8eb9f535843`
  - `expose-clear-kmsg-phy-pre-161.txt`: `fcd7dc5f831e39e07729670cc23fdae6112d41ed76f8aae63b6e6b0eaff5c94a`
  - `expose-clear-kmsg-ucsi-pre-161.txt`: `e22f43dc89120d6c3ec0d68535216fa6c328c5c6a5fcc3d5b34c51e762da1a9e`
- Run 162 retained metadata from `20260501T150906Z-20260501T150400Z-d6-clear-typec-phy-fw-observe-162-postmanual/metadata-aconfig`:
  - `expose-clear-typec-phy-fw-observe-162-phase.txt`: `8a145802b88e43fd99b19eac23cf1c0fb0258de7dfe89faa009a94fd888cadcb`
  - `expose-clear-d4-keyboard-hostdiag-live.txt`: `42ecbaf5db37439c0283912b639412a533206d02d1646b699b22abfceadfeb0d`
  - `expose-clear-ssusb-pre-162.txt`: `0fbcced8442ec55fc3f5720a2f004fc643672208eb26808ab04715980aac762d`
  - `expose-clear-dwc3-pre-162.txt`: `545dcb8fb55abe5083079ab5d4b561c9c92f137e3e5c649f1413c73b4a1cc6b9`
  - `expose-clear-typec-class-pre-162.txt`: `3fe9c9ebbaaaa32429c772f046138fe3ea7cb076c215009c2c4a4134ccbf3615`
  - `expose-clear-typec-port0-pre-162.txt`: `40d96ad022923f1f1e2e2e77892f8d3f50647d8cc2c39dd7fef720dca42e2172`
  - `expose-clear-usb-role-pre-162.txt`: `f694be677fa07135ce659d0cd86e1a5d7d13b53de61e4a4b690f11d31908f5e4`
- Run 163 retained metadata from `20260501T151958Z-20260501T151748Z-d6-clear-typec-phy-fw-preonly-163-postandroid/metadata-aconfig`:
  - `expose-clear-typec-phy-fw-preonly-163-phase.txt`: `ea86a877195c2faac80d52532e5b6f9969842899e4ed4c20e09c096e27206161`
  - `expose-clear-ssusb-pre-163.txt`: `bc816d0414adc33a3bcc22de76802a6f2fe7f0e38fa6697ef2ffdef6982479c1`
  - `expose-clear-dwc3-pre-163.txt`: `545dcb8fb55abe5083079ab5d4b561c9c92f137e3e5c649f1413c73b4a1cc6b9`
  - `expose-clear-typec-class-pre-163.txt`: `3fe9c9ebbaaaa32429c772f046138fe3ea7cb076c215009c2c4a4134ccbf3615`
  - `expose-clear-usb-role-pre-163.txt`: `f694be677fa07135ce659d0cd86e1a5d7d13b53de61e4a4b690f11d31908f5e4`
- Run 164 retained metadata from `20260501T152706Z-20260501T152511Z-d6-clear-typec-phy-fw-softoff-164-postandroid/metadata-aconfig`:
  - `expose-clear-typec-phy-fw-softoff-164-phase.txt`: `276bfc4eba78e218bb4fb50d2634a7ff056eeffe33d995c6aee4383ed4ba090a`
  - `expose-clear-kmsg-dwc3-post-164.txt`: `a5c37add5519629697ce758691025776c4c247ce6d1e43afa6126e3b11a16267`
  - `expose-clear-ssusb-pre-164.txt`: `b8265694399590aad1280899cfa95055c06ad475a7dbb58c6301fa6653c605b7`
  - `expose-clear-ssusb-post-164.txt`: `b8265694399590aad1280899cfa95055c06ad475a7dbb58c6301fa6653c605b7`
  - `expose-clear-dwc3-pre-164.txt`: `545dcb8fb55abe5083079ab5d4b561c9c92f137e3e5c649f1413c73b4a1cc6b9`
  - `expose-clear-dwc3-post-164.txt`: `545dcb8fb55abe5083079ab5d4b561c9c92f137e3e5c649f1413c73b4a1cc6b9`
- Run 165 retained metadata from `20260501T153428Z-20260501T153250Z-d6-clear-typec-phy-fw-role-steps-165-postmanual/metadata-aconfig`:
  - `expose-clear-typec-phy-fw-role-steps-165-phase.txt`: `aeaf8f687cab452b70cfae3612722f5f6537cacf1de8482f41502c17b87456b9`
  - `expose-clear-ssusb-pre-165.txt`: `9a2a58337e6c1652c232413d8b648145ba809cc12291e6fad732c3ed388d59b6`
  - `expose-clear-dwc3-pre-165.txt`: `545dcb8fb55abe5083079ab5d4b561c9c92f137e3e5c649f1413c73b4a1cc6b9`
  - `expose-clear-typec-class-pre-165.txt`: `3fe9c9ebbaaaa32429c772f046138fe3ea7cb076c215009c2c4a4134ccbf3615`
  - `expose-clear-typec-port0-pre-165.txt`: `40d96ad022923f1f1e2e2e77892f8d3f50647d8cc2c39dd7fef720dca42e2172`
- Run 166 retained metadata from `20260501T154145Z-20260501T153952Z-d6-clear-typec-phy-fw-source-ssusb-166-postandroid/metadata-aconfig`:
  - `expose-clear-typec-phy-fw-source-ssusb-166-phase.txt`: `4f97fe36def2a9401645a10c51fd902785218024159f66b596d30ec15674d322`
  - `expose-clear-kmsg-write-line-post-166.txt`: `5f4c13a4bb7cb82432ab9282fab3704fe3ee6804d4b4c856c14aaa630a95308f`
  - `expose-clear-kmsg-dwc3-post-166.txt`: `db774923f21e9b649ec3c492278f3bdf8c6770cf5ee8bed4bc961e870dc1ef09`
  - `expose-clear-usb-devices-post-166.txt`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- Run 167 retained metadata from `20260501T154830Z-20260501T154654Z-d6-clear-typec-phy-fw-dataonly-167-postmanual/metadata-aconfig`:
  - `expose-clear-typec-phy-fw-dataonly-167-phase.txt`: `f78e4e54aa474037acbc18fa813245c26c986aa7908f248aad2f0fe1510f532e`
  - `expose-clear-ssusb-pre-167.txt`: `91c505abfb52cc6ee46b0e52a93f39fa6292799c26ed291cb54ac4d200e0bebd`
  - `expose-clear-dwc3-pre-167.txt`: `545dcb8fb55abe5083079ab5d4b561c9c92f137e3e5c649f1413c73b4a1cc6b9`
  - `expose-clear-typec-class-pre-167.txt`: `3fe9c9ebbaaaa32429c772f046138fe3ea7cb076c215009c2c4a4134ccbf3615`
  - `expose-clear-typec-port0-pre-167.txt`: `40d96ad022923f1f1e2e2e77892f8d3f50647d8cc2c39dd7fef720dca42e2172`
- Run 168 retained metadata from `20260501T160300Z-20260501T160108Z-d6-clear-typec-phy-fw-classdata-168-postandroid/metadata-aconfig`:
  - `expose-clear-typec-phy-fw-classdata-168-phase.txt`: `31ce528485652e8fda9cf1d000d2c80ca47b5f347aa40bf5975ce8b983945749`
  - `expose-clear-kmsg-write-line-post-168.txt`: `3a697adb81ce0a8c3ea03210bbb857c9ce4a55608b177827d63eb85ea378d2e7`
  - `expose-clear-typec-class-pre-168.txt`: `3fe9c9ebbaaaa32429c772f046138fe3ea7cb076c215009c2c4a4134ccbf3615`
  - `expose-clear-typec-class-post-168.txt`: `3fe9c9ebbaaaa32429c772f046138fe3ea7cb076c215009c2c4a4134ccbf3615`
  - `expose-clear-typec-port0-pre-168.txt`: `40d96ad022923f1f1e2e2e77892f8d3f50647d8cc2c39dd7fef720dca42e2172`
  - `expose-clear-typec-port0-post-168.txt`: `40d96ad022923f1f1e2e2e77892f8d3f50647d8cc2c39dd7fef720dca42e2172`
- Run 169 immediate/post-role-read boundary:
  - orchestrator summary `20260501T161258Z-d6-clear-typec-phy-fw-classdata-kmsg-169-run-orchestrator/summary.txt`: `6fddf86afeadea97765ac15d90558125caca19a2de4eb4243cc47f1857dc8651`
  - postfastboot Android metadata-selected manifest `20260501T161431Z-20260501T161258Z-d6-clear-typec-phy-fw-classdata-kmsg-169-postfastboot-android/metadata-selected.sha256`: `456b22e79afa9f2c60e218dcc5adab3d12de0190b89b52b4260936b79c6f365f`
  - postfastboot Android manifest `20260501T161431Z-20260501T161258Z-d6-clear-typec-phy-fw-classdata-kmsg-169-postfastboot-android/manifest.sha256`: `84f7c82605ef1c6f4718bf6048ab97f947a20a46706846afc41bad89ce38b393`
- Run 170 immediate-kmsg probe:
  - unmonitored orchestrator summary `20260501T162128Z-d6-clear-typec-phy-fw-classdata-kmsg-immediate-170-run-orchestrator/summary.txt`: `9292fc8105c67fd5215f4eb7d3c972daf4eafb1777883b3adff5d4022451c8f7`
  - unmonitored postfastboot Android manifest `20260501T162301Z-20260501T162128Z-d6-clear-typec-phy-fw-classdata-kmsg-immediate-170-postfastboot-android/manifest.sha256`: `123358d9df903abd633700127370c9211b235f08c3e8c32bc9d3386576ee9eb8`
  - HID-monitored orchestrator summary `20260501T162455Z-d6-clear-typec-phy-fw-classdata-kmsg-immediate-170-rerun-hidmon-orchestrator/summary.txt`: `70315ba72461bb1011fef294cf302dd7d827180ba1fd63d65a5480a35143b23e`
  - HID-monitored metadata-selected manifest `20260501T162801Z-20260501T162455Z-d6-clear-typec-phy-fw-classdata-kmsg-immediate-170-rerun-hidmon-postandroid-metadata/metadata-selected.sha256`: `77fa635c4482cced2516d443e0bdccb854457b862c51a96fa0349bc9ff5eef67`
  - HID-monitored metadata manifest `20260501T162801Z-20260501T162455Z-d6-clear-typec-phy-fw-classdata-kmsg-immediate-170-rerun-hidmon-postandroid-metadata/manifest.sha256`: `42a87c0de44f0c74fc11495aabb77fa809120e565cb8d118ccd0e4f5975fad38`
- Run 171 immediate-kmsg probe with readable metadata-output helper:
  - orchestrator summary `20260501T163404Z-d6-clear-typec-phy-fw-classdata-kmsg-immediate-171-hidmon-orchestrator/summary.txt`: `1d16ccc38c0a0796e61f18de36545d3bfabbc73bf4504dfbaff9dbabc32acd84`
  - metadata-selected manifest `20260501T163636Z-20260501T163404Z-d6-clear-typec-phy-fw-classdata-kmsg-immediate-171-hidmon-postandroid-metadata/metadata-selected.sha256`: `2a74d7582040c44412cb89b52ef1e125fd7ef396c0965fef7a6b04d0de0392b5`
  - metadata manifest `20260501T163636Z-20260501T163404Z-d6-clear-typec-phy-fw-classdata-kmsg-immediate-171-hidmon-postandroid-metadata/manifest.sha256`: `d762e583fd4427667cacde527604fbe65651d54e045ebbf8223a3361b94255ac`
- Run 172 read-only HAL-gate sampler:
  - orchestrator summary `20260501T170420Z-d6-clear-typec-phy-fw-pd-wait-readonly-172-hidmon-orchestrator/summary.txt`: `e97c7daf29e580c5bb6d96e7c7d99570e0bf9a9c99cfb701230cf0c08937571f`
  - host HID summary `20260501T170420Z-d6-clear-typec-phy-fw-pd-wait-readonly-172-hidmon-orchestrator/host-hid-control/summary.txt`: `ade3007794d7353fe8015014495211ab5f562d4c128f6eb3be7a14e7765732e4`
  - Android-return metadata-selected manifest `20260501T170746Z-20260501T170420Z-d6-clear-typec-phy-fw-pd-wait-readonly-172-hidmon-orchestrator-postandroid/metadata-selected.sha256`: `3f227105849ae823fb6e38c16e14b0652f26c60e602295865848694f209444c2`
- Run 173 late single-sleep sampler:
  - orchestrator summary `20260501T171519Z-d6-clear-typec-phy-fw-pd-late-readonly-173-hidmon-orchestrator/summary.txt`: `7bb012b6ae44e48aa97faad4305d8b0aae685e4ea912af5d6d7e83f06cd7a87e`
  - host HID summary `20260501T171519Z-d6-clear-typec-phy-fw-pd-late-readonly-173-hidmon-orchestrator/host-hid-control/summary.txt`: `4e287c20771fdc7d5e89911b11c1d55277d8eff779adb84deaf21731199b3f9e`
  - empty Android-return manifest `20260501T171923Z-20260501T171519Z-d6-clear-typec-phy-fw-pd-late-readonly-173-hidmon-orchestrator-postandroid/manifest.sha256`: `f491c80323c1369213bfdb28f4e1c4abff38adea952184eaf869e6ed0b9137ed`
- Run 174 durable wait-path sampler:
  - orchestrator summary `20260501T172611Z-d6-clear-typec-phy-fw-pd-waitpath-readonly-174-hidmon-orchestrator/summary.txt`: `fe298665d9d3f46d0e95b8904275198c0116a30e506deb0e9267628b6170b977`
  - host HID summary `20260501T172611Z-d6-clear-typec-phy-fw-pd-waitpath-readonly-174-hidmon-orchestrator/host-hid-control/summary.txt`: `727d5210e04d6ca2bdfdb277573795233a42479e3d5f34db9b8b4d494dd8afaa`
  - postfastboot Android metadata-selected manifest `20260501T173113Z-20260501T172611Z-d6-clear-typec-phy-fw-pd-waitpath-readonly-174-hidmon-orchestrator-postfastboot-android/metadata-selected.sha256`: `208e9f83416128dd928ea0aa28f652b0457670bb166d1efe2ba4ef1234c094de`
  - postfastboot Android manifest `20260501T173113Z-20260501T172611Z-d6-clear-typec-phy-fw-pd-waitpath-readonly-174-hidmon-orchestrator-postfastboot-android/manifest.sha256`: `6f232b403cf91edba4b9c0c0ab4f3da76a6a59c737652e0fcb5530e4a76bfba1`
- Run 175 HID-only wait-path sampler:
  - orchestrator summary `20260501T173632Z-d6-clear-typec-phy-fw-pd-hidwait-readonly-175-hidmon-orchestrator/summary.txt`: `7c10c982640abdd943d40ba3554417b951b4bec63b9eeb139f8a8c6dad1d4556`
  - host HID summary `20260501T173632Z-d6-clear-typec-phy-fw-pd-hidwait-readonly-175-hidmon-orchestrator/host-hid-control/summary.txt`: `0c6952889802bebb8372ac9be2df99531fa7e3cbf5346ef685432d38945b567b`
  - postfastboot Android metadata-selected manifest `20260501T174135Z-20260501T173632Z-d6-clear-typec-phy-fw-pd-hidwait-readonly-175-hidmon-orchestrator-postfastboot-android/metadata-selected.sha256`: `610a65b026d2145e773d0ce251bc6c53d2ae75d5dff09d835149985c25f63570`
  - postfastboot Android manifest `20260501T174135Z-20260501T173632Z-d6-clear-typec-phy-fw-pd-hidwait-readonly-175-hidmon-orchestrator-postfastboot-android/manifest.sha256`: `77f9e60b16cefab7b000a12b1bad27e73744d74298eb6fc4c7086895436da2f9`
- Run 176 dispatch-delay one-shot sampler:
  - orchestrator summary `20260501T174948Z-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-176-hidmon-orchestrator/summary.txt`: `62301191babc021a4ee63aadbc2b6505dd61f36c2930074fc1d773099e48bd7e`
  - host HID summary `20260501T174948Z-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-176-hidmon-orchestrator/host-hid-control/summary.txt`: `901f712e416a8ec5d60da72e56fd626496a516b0967983dd26137d4ee627d7a0`
  - Android-return metadata-selected manifest `20260501T175444Z-20260501T174948Z-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-176-hidmon-orchestrator-postandroid/metadata-selected.sha256`: `ad23af2feca51bb07a04a1536adfe5f92ba220376997f0738b635cac96e76776`
  - Android-return manifest `20260501T175444Z-20260501T174948Z-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-176-hidmon-orchestrator-postandroid/manifest.sha256`: `d333a619c2cafcc4ba12cab4b35e45c08f0973b7b52260e38c4829162cc4af65`
- Run 176 retained metadata from `20260501T175444Z-20260501T174948Z-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-176-hidmon-orchestrator-postandroid/metadata-aconfig`:
  - `expose-clear-typec-phy-fw-pd-dispatchdelay-readonly-176-phase.txt`: `38359a95f3a63c72081545004f467db9b2be9feb648f742086d78f19183dfe69`
  - `expose-clear-typec-class-snapshot-176.txt`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
  - `expose-clear-usb-role-snapshot-176.txt`: `f694be677fa07135ce659d0cd86e1a5d7d13b53de61e4a4b690f11d31908f5e4`
  - `expose-clear-kmsg-ucsi-snapshot-176.txt`: `3d023ef8b1ec049ed0f129a014510e13d029a829f53431fe5f25ff7e707045e3`
  - `expose-clear-kmsg-typec-snapshot-176.txt`: `c24b0cb02f3d0edf57e5b803265ce853994b51e28a9ed40029b24cd420107e01`
- Run 177 corrected dispatch-delay one-shot sampler:
  - orchestrator summary `20260501T180412Z-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-177-hidmon-orchestrator/summary.txt`: `020a3de0111460ab99cb9acf865f5f07ba12ea01fc925cfc11e7429d67be0121`
  - host HID summary `20260501T180412Z-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-177-hidmon-orchestrator/host-hid-control/summary.txt`: `3c85be9107fdd1b9efd502ef03f2987fed8500a62aa29b13f943f29b12fa2666`
  - Android-return metadata-selected manifest `20260501T180835Z-20260501T180412Z-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-177-hidmon-orchestrator-postandroid/metadata-selected.sha256`: `6a57f2b3995ffc3ef2b718e19bc9553b70ebd5ef221acf9287f25a9d929f51c4`
  - Android-return manifest `20260501T180835Z-20260501T180412Z-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-177-hidmon-orchestrator-postandroid/manifest.sha256`: `686537140122bdb833ab2960d2288b0b2ecdb655c5f71f73cdab0fe47e0e256e`
- Run 177 retained metadata from `20260501T180835Z-20260501T180412Z-d6-clear-typec-phy-fw-pd-dispatchdelay-readonly-177-hidmon-orchestrator-postandroid/metadata-aconfig`:
  - `expose-clear-typec-phy-fw-pd-dispatchdelay-readonly-177-phase.txt`: `cde62fe8498cad9b22c0c1ffe331289e22a6e945d720217ed4b1f805598f5cec`
  - `expose-clear-typec-class-snapshot-177.txt`: `3fe9c9ebbaaaa32429c772f046138fe3ea7cb076c215009c2c4a4134ccbf3615`
  - `expose-clear-typec-port0-snapshot-177.txt`: `40d96ad022923f1f1e2e2e77892f8d3f50647d8cc2c39dd7fef720dca42e2172`
  - `expose-clear-typec-partner-snapshot-177.txt`: `dafd6efbc7f6d7383fd25b2684cf81833a8ce9c25e6df9d6b9c8040dafb5fcd6`
  - `expose-clear-class-data-role-snapshot-177.txt`: `d7b50ee6603c033f65b7d6755d46f0f46b45e8d01b407387319d448c09d724b8`
  - `expose-clear-class-power-role-snapshot-177.txt`: `90e91c53ff8a12560c7d0f088d1bfbbc9c2c07b34b45cc2965fe1addef9fecd5`
  - `expose-clear-class-power-operation-mode-snapshot-177.txt`: `24f439d83a624314450b7f658bfb461e6b2adf43e72ac071c2b35b0f5145a812`
  - `expose-clear-class-partner-supports-pd-snapshot-177.txt`: `5040625b1fb6fa4af07226683f6e6003b29e5e70b16f8cfb24be7a752393f0ee`
  - `expose-clear-usb-pd-snapshot-177.txt`: `36977940cab5d244c9c4841782d825feb7e77338efd2ff580c5b20e2e165851f`
  - `expose-clear-usb-role-snapshot-177.txt`: `f694be677fa07135ce659d0cd86e1a5d7d13b53de61e4a4b690f11d31908f5e4`
- Run 178 gadget-off plus public class data-role probe:
  - orchestrator summary `20260501T181520Z-d6-clear-typec-phy-fw-gadgetoff-classdata-178-hidmon-orchestrator/summary.txt`: `42037be64b7197afab5a4878a390902ad3f05d5de5cd01ec045d414337a4f19f`
  - host HID summary `20260501T181520Z-d6-clear-typec-phy-fw-gadgetoff-classdata-178-hidmon-orchestrator/host-hid-control/summary.txt`: `19ffc262b54741e4d3c437aaf71b61151a925bdf1800e6f1358a6a8b6bca9c13`
  - Android-return metadata-selected manifest `20260501T181944Z-20260501T181520Z-d6-clear-typec-phy-fw-gadgetoff-classdata-178-hidmon-orchestrator-postandroid/metadata-selected.sha256`: `98521f7b0e99f01f3d145c8b96c44d8f867d5d8919c8925e9d6a142f5776e3b2`
  - Android-return manifest `20260501T181944Z-20260501T181520Z-d6-clear-typec-phy-fw-gadgetoff-classdata-178-hidmon-orchestrator-postandroid/manifest.sha256`: `a44b56aa24897f73546f56b7c0b57c0fea3b286be070603c53900c91222fa1ed`
- Run 178 retained metadata from `20260501T181944Z-20260501T181520Z-d6-clear-typec-phy-fw-gadgetoff-classdata-178-hidmon-orchestrator-postandroid/metadata-aconfig`:
  - `expose-clear-typec-phy-fw-gadgetoff-classdata-178-phase.txt`: `4767bd247ba5a52b181a29bac901aac4fab7cc1b76e923c1f85ffca360f6e157`
  - `expose-clear-class-data-role-pre-178.txt`: `d7b50ee6603c033f65b7d6755d46f0f46b45e8d01b407387319d448c09d724b8`
  - `expose-clear-class-power-role-pre-178.txt`: `90e91c53ff8a12560c7d0f088d1bfbbc9c2c07b34b45cc2965fe1addef9fecd5`
  - `expose-clear-class-power-operation-mode-pre-178.txt`: `24f439d83a624314450b7f658bfb461e6b2adf43e72ac071c2b35b0f5145a812`
  - `expose-clear-class-partner-supports-pd-pre-178.txt`: `5040625b1fb6fa4af07226683f6e6003b29e5e70b16f8cfb24be7a752393f0ee`
  - `expose-clear-gadget-udc-pre-178.txt`: `73f2566b4574db776a14e4b55c5e23886f7f3129bd3ef6523e2fb81e2bd48155`
  - `expose-clear-gadget-udc-after-178.txt`: `01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b`
  - `expose-clear-gadgetoff-result-178.txt`: `942c0391998c47e2884843cd3a14853233cb284b07d0a7ebc5536b288549bd9f`
  - `expose-clear-kmsg-write-line-post-178.txt`: `464d0d74b8c9351f317fc34f428746d32b7789c7fbc68e325db4ea5a9392ba9a`
  - `expose-clear-xhci-find-post-178.txt`: `5c53ef91ca8704738fe4f3768821b1c6f91dffc15f4341695cf06162a4476d6f`

Tool versions:

- `rg`: `ripgrep 15.1.0 (rev af60c2de9d)`
- local `adb`: `Android Debug Bridge version 1.0.41`
- `expose-builder-nothing-primary` `modinfo`: `kmod version 31`
- `expose-builder-nothing-primary` `fsck.erofs`: `fsck.erofs (erofs-utils) 1.8.10`
- `expose-builder-nothing-primary`: `Linux expose-builder-pixel 6.8.0-100-generic #100-Ubuntu SMP PREEMPT_DYNAMIC Tue Jan 13 16:40:06 UTC 2026 x86_64 x86_64 x86_64 GNU/Linux`

## Stock Sequence Summary

The Clear stock Android hub capture has `port0` connected as DFP/source/host in `dumpsys usb`, with `host_connected=true` and `source_power=true`. The working host tree is `/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3/xhci-hcd.1.auto` with `usb1`, `usb2`, five `hidraw` nodes, and input events for the Dell KB216 plus NK87 keyboards.

The stock PMIC GLINK oracle shows the child layer that stage0 is missing. Android has `/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi`, `qcom,altmode`, and `qcom,battery_charger`; the UCSI child owns `typec/port0`, `usb_power_delivery/pd0`, and `power_supply/ucsi-source-psy-soc:qcom,pmic_glink:qcom,ucsi1`. The stock RPMSG tree has ADSP PMIC endpoints `3000000.remoteproc-adsp:glink-edge.PMIC_LOGS_ADSP_APPS.-1.-1` and `3000000.remoteproc-adsp:glink-edge.PMIC_RTR_ADSP_APPS.-1.-1` bound under `/sys/bus/rpmsg/drivers/pmic_glink_rpmsg`.

The no-hub stock Android baseline, captured over the Mac USB control cable, reports `port0` as connected UFP/sink/device but still advertises source/host, source/device, sink/host, and sink/device role combinations in `dumpsys usb`, with `can_change_mode=true`, `can_change_power_role=true`, and `can_change_data_role=true`. The same shell cannot list `/sys/class/typec` (`Permission denied`), and `cmd usb` has no shell command implementation, so framework `dumpsys usb` is currently the cleanest unprivileged Android oracle for no-hub role posture.

The 2026-05-01 pink stock Android no-hub baseline, captured on the Windows bench DESKTOP-L4B2E3H over a single USB-C control cable, reports the same UFP/sink/device posture, the same kernel build (`6.6.92-android15-8-g3637f4904cf5-ab13944661-4k`), and the same vendor module set (`dwc3_msm`, `ucsi_qti_glink`, `qti_pmic_glink`, `altmode_glink`, `qti_battery_charger`, `phy_msm_snps_eusb2`, `phy_msm_m31_eusb2`, `repeater_qti_pmic_eusb2`, `phy_msm_ssusb_qmp`, `qcom_q6v5_pas`, `smp2p`, `smp2p_sleepstate`, `pdr_interface`, `xhci_sideband`, `redriver`, `wcd_usbss_i2c`, `fsa4480_i2c`). The PMIC GLINK child layer is intact: `soc:qcom,pmic_glink:qcom,ucsi`, `soc:qcom,pmic_glink:qcom,altmode`, and `soc:qcom,pmic_glink:qcom,battery_charger` all bound, and the UCSI child owns `typec`, `power_supply`, and `usb_power_delivery`. The RPMSG tree is fully populated: `PMIC_LOGS_ADSP_APPS` and `PMIC_RTR_ADSP_APPS` are both bound to `pmic_glink_rpmsg`. `/sys/bus/usb/devices` is empty (no downstream devices). This confirms pink stock matches the same kernel/module/PMIC closure that stage0 has been reconstructing for Clear, and confirms the recovery left the stock USB stack identical to the clear unit's stock state.

The pink-on-Windows `dumpsys usb` reports a consequential difference from the Clear-on-Mac baseline: pink shows only two role combinations `[power_role=source/data_role=host, power_role=sink/data_role=device]` and `can_change_power_role=false`, `can_change_data_role=false`. Clear-on-Mac shows all four role combinations and `can_change_*=true`. Same phone family, same OTA, same kernel, same modules — the only variable is the partner. The HAL gate `canSwitchRoleHelper(portName)` reads `/sys/class/typec/<port>-partner/supports_usb_power_delivery`, and that attribute reflects the partner's PD capability advertisement. Macs advertise full PD plus DR_SWAP/PR_SWAP support over CC; Windows-host PCs typically do not. The Mac's `can_change_data_role=true` is therefore a HAL signal that the partner advertised PD; the Mac may still refuse to actually accept a `DR_SWAP` PD message at swap time, which is consistent with the firmware then returning `UCSI_ERROR_CC_COMMUNICATION_ERR` (`-ECOMM`) to the kernel. Pink-on-Windows would never reach that swap because the HAL gate is closed at the framework level. The takeaway for stage0 is that Mac-only-control-cable topology may be reaching `port0/data_role=host` only because the Mac advertised PD — but the underlying CC negotiation can still be rejected, and a topology test that puts a real downstream powered hub between the phone and any host is the cheapest physical experiment that should differentiate "advertises PD but won't swap" from "won't even try".

The stock USB userspace is Qualcomm's split USB HAL plus gadget HAL. `vendor.usb.controller=a600000.dwc3` and `vendor.usb.use_gadget_hal=1` in `vendor/build.prop`; init starts `vendor.usb-hal` from `/vendor/bin/hw/android.hardware.usb-service.qti` and `vendor.usbgadget-hal` from `/vendor/bin/hw/android.hardware.usb.gadget-service.qti`, both as `system` with group `usb`. `ueventd.rc` grants `system:usb` write access to `/sys/class/typec/port0/{data_role,power_role,port_type}` and `/sys/bus/platform/devices/a600000.ssusb/mode`, plus root:usb write access to `a600000.ssusb/dynamic_disable`. Stage0 root therefore has enough ordinary DAC privilege; run 168's `ECOMM` is not a simple permission failure.

The 2026-05-01 silver no-hub oracle (Sources entry below) directly confirms the userspace contract on a live stock build (`Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`). The 1901-line `vendor/etc/init/hw/init.qcom.usb.rc` is exclusively gadget configfs setup (g1/g2 hierarchy, function descriptors, idVendor/idProduct per `sys.usb.config`, EUD enable on `vendor.usb.eud=1`). Empirical search across `init.qcom.usb.rc`, `init.qcom.rc`, `init.target.rc`, `init.qti.kernel.rc`, `init.qti.kernel.target.rc`, and the two HAL service RCs yields zero matches for `typec`, `usb_role`, `data_role`, `power_role`, `preferred_role`, or `set_role`. The only `host`/`role` matches outside `/config/usb_gadget` are the EUD knobs (`vendor.usb.eud=1` writes `/sys/module/eud/parameters/enable` and `/sys/kernel/debug/pmic-votable/USB_ICL/force_*`) and unrelated UNIX-socket / WiFi `hostapd` text. The two HAL RCs are seven-line service stanzas only; the `service vendor.usb-hal` and `service vendor.usbgadget-hal` blocks contain no on-property triggers and no sysfs writes. The two HAL RCs captured live also hash exactly to the OTA-extracted versions already recorded in Sources (`d930596fd5216cd2969f758467e5c3fa150cd0f4cab83b7c4a0eb69d425efb7e` and `a48811734df0bd68e031839bd5b3fd21d4c892ec1e8e063ec202c784f7a58aa8`), so this empirical observation applies to both the live silver phone and the OTA-extracted vendor partition. This closes the hypothesis that any single `on property:` or `on boot` line is the missing role trigger; the entire host-mode policy lives in the binary HAL service plus kernel UCSI/PMIC GLINK code, reacting to Type-C uevents.

The extracted `android.hardware.usb-service.qti` strings match CodeLinaro's Qualcomm USB HAL source path `vendor/qcom/opensource/usb/hal/Usb.cpp`. In that implementation, `switchRole(dataRole=HOST)` writes `host` to `/sys/class/typec/<port>/data_role`, reads the same file back, and reports failure if the bracketed current role did not change. It does not write the direct PMIC/UCSI child path. It advertises `canChangeDataRole` and `canChangePowerRole` only when the partner exists and `/sys/class/typec/<port>-partner/supports_usb_power_delivery` starts with `y`. The HAL also handles Type-C uevents by reading `/sys/class/typec/port0/power_operation_mode`, adjusting gadget MaxPower/bmAttributes for USB PD, and switching the port back to DRP only when it observes a disconnected partner state outside an active role switch.

The stock kernel log shows the useful sequence after Android is up: DWC3 exits low-power mode, the eUSB2 repeater reports OK, FSA4480 UCSI events arrive, `xhci-hcd.1.auto` registers root hubs, the VIA hub appears, and then both keyboards enumerate. Early stock boot logs also include `hs_phy_irq` and VBUS lookup errors around `a600000.ssusb`; those are not fatal by themselves because the same boot later reaches a working xHCI/HID host tree.

The stage0 hostdiag markers diverge earlier. In run 144, all 17 tracked USB module names are present and the native role write to `a600000.ssusb` reports host, but `pmic_child_flags` is `1/1/1/0/0/0/0/0/0/0/0/0`, `typec_entries=0`, `xhci=0/0`, `hidraw_entries=0`, and `key_events=0`. Run 145 is observe-only and still shows the same missing PMIC GLINK child layer: PMIC parent/log/sys nodes exist, but UCSI/typec/power/altmode/battery children do not materialize.

Static module dependencies align with that divergence. `ucsi_qti_glink.ko`, `altmode-glink.ko`, `qti_battery_charger.ko`, `qti_battery_debug.ko`, `charger-ulog-glink.ko`, `qti-glink-adc.ko`, and `pmic-glink-debug.ko` depend on `qti_pmic_glink.ko`. `fsa4480-i2c.ko` and `wcd_usbss_i2c.ko` depend on `ucsi_qti_glink.ko`. `dwc3-msm.ko` depends on the UCSI and mux path through `wcd_usbss_i2c.ko`, `ucsi_qti_glink.ko`, `repeater.ko`, `redriver.ko`, and `qti_pmic_glink.ko`. Stock `modules.softdep` also declares `softdep dwc3_msm pre: phy-generic phy-msm-snps-hs phy-msm-ssusb-qmp eud`.

Static inspection of the stock vendor `dwc3-msm.ko` (`4dde67679af18c30b444484157d17d7321e2a2e04b91974709b6b6c3a65d4f16`) matches run 190's behavior. `modinfo` identifies it as Qualcomm's "DesignWare USB3 MSM Glue Layer", with the same DWC3 softdep and dependencies on the redriver/repeater/WCD USBSS path. Its symbol and message strings include the role-switch get/set path, host start/stop path, `mode_store`, `dynamic_disable`, `bus_vote`, VBUS lookup failure text, and the `min/max/cancel only.` line seen in kmsg. That is enough to tie the sysfs `ssusb` write to the Qualcomm controller role-switch machinery, but not enough to explain the exact `EINVAL` after side effects; payloads should continue to treat readback, xHCI child creation, and root-hub enumeration as the authority.

Runs 146 and 147 exercised the observe-only PMIC/UCSI kmsg payloads through temporary `fastboot boot`. Both reached the pre-grep stage and sent HID status/tick reports, then returned through fastboot before the 180 second observe loop completed. Android later returned on slot `_a` with `sys.boot_completed=1`, `verifiedbootstate=orange`, and the stock Android 16 fingerprint. The old run 145 marker remained in `/metadata/aconfig/expose-clear-d4-keyboard-hostdiag-live.txt`, so neither 146 nor 147 wrote a new hostdiag marker or post-grep files. The retained pre files are still useful: they show `qti_pmic_glink.ko` and `pdr_interface.ko` loaded, repeated fixed dependency cycles between `/soc/qcom,pmic_glink/qcom,ucsi/connector` and `/soc/ssusb@a600000`, `pmic_glink soc:qcom,pmic_glink: Failed to create device link (0x180) with a600000.ssusb`, no `rpmsg` hits, and pre-payload stat misses for `qcom,ucsi`, `qcom,altmode`, and `qcom,battery_charger`.

Run 148 reduced the pre-grep size enough to enter `keyboard-hostdiag-observe-loop` and write a fresh durable hostdiag marker at `elapsed=1`. It still returned through fastboot before post-grep files were written. The new marker confirms the divergence without role forcing: `host_action=3`, `role_writes=0`, `native_roles=device/-/-/peripheral`, `native_drivers=1/1/1/1/1`, `pmic_child_flags=1/1/1/0/0/0/0/0/0/0/0/0`, `dep_module_flags=1/1/1/1/1/1/0/1/1/1/0/1`, `typec_entries=0`, `xhci=0/0`, `usb_counts=0/0/0`, and `hidraw_entries=0`. The pre-grep files again show the UCSI connector / `ssusb@a600000` dependency cycle, the PMIC GLINK device-link failure to `a600000.ssusb`, no `rpmsg` hits, and missing UCSI/altmode/charger child paths.

Run 149 used a wait-only payload with compact pre-greps and a 160 second wait. It reached the pre-grep phase, then returned through fastboot without post-grep files or a fresh marker. Run 150 used the marker-first payload and proves the durable marker path works independently of hostdiag: `/metadata/aconfig/expose-clear-d4-keyboard-hostdiag-live.txt` contains `version=4,label=d4-clear-ucsi-marker-first-150,phase=pre_greps_done`. The host HID stream shows `sleep_begin seconds=20`, then only native stage0 status/tick reports until fastboot return; no `sleep_done`, post-grep reports, or final marker were observed. Its retained pre-grep files preserve the same UCSI connector / `ssusb@a600000` dependency cycle, `pmic_glink` device-link failure, missing UCSI/altmode/charger child paths, and `hits=0 needle=rpmsg records=2206`.

Run 151 removed the second sleep and proved that the post-grep pipeline can run through PMIC, PDR, and RPMSG. It wrote `version=5,label=d4-clear-ucsi-step-marker-151,phase=after_post_rpmsg`, retained post PMIC/PDR/RPMSG files, and still showed UCSI/altmode/charger child paths missing. It then stalled in the UCSI post-grep: HID reached `kucsi_post i=32`, but there was no `kg l=kucsi_post`, final marker, or `expose-clear-kmsg-ucsi-post-151.txt` file.

Run 152 omitted only the UCSI post-grep. It completed cleanly with `version=6,label=d4-clear-ucsi-step-no-ucsi-post-152,phase=done`, emitted `reboot_auto line=25`, returned to Android with `sys_boot_completed=1`, and retained pre/post PMIC/PDR/RPMSG plus pre UCSI files. The post stats still reported `ucsi_child_post`, `altmode_child_post`, and `charger_child_post` missing; PMIC post evidence still retained the UCSI connector / `ssusb@a600000` fixed dependency cycle and PMIC GLINK device-link failure. That makes the UCSI post-grep an instrumentation trap, not the cause of the USB-host divergence.

Run 153 added quiet kmsg grep variants that suppress per-hit ACM/HID/PMSG reports while keeping the durable output files and one summary marker. With that change, the UCSI post-grep completed: HID shows `kgq l=kucsi_post h=64 r=1028 t=0`, then `reboot_auto line=27`, and the Android-return marker is `version=7,label=d4-clear-ucsi-quiet-post-153,phase=done`. The UCSI pre and post files have the same hash, and the UCSI/altmode/charger child paths remained missing before and after the greps.

Run 154 used the same quiet greps and added a one-second wait after the pre-grep block. It completed with `version=8,label=d4-clear-ucsi-quiet-wait-154,phase=done`, and HID shows `sleep_begin seconds=1`, `sleep_done seconds=1`, then `stat_missing` for `ucsi_child_post`, `altmode_child_post`, and `charger_child_post`. The UCSI pre and post hashes are again identical.

Run 155 was a partial PMIC/RPMSG transport diagnostic. It wrote `version=9,label=d4-clear-pmic-rpmsg-sysfs-155,phase=after_pre` and retained pre files, but two `list-dir-durable-optional` commands used `max_entries=160`, above the parser cap of 128, so the RPMSG device and PMIC parent snapshots failed. It still shows empty `/sys/class/remoteproc`, a generic `pmic_glink_rpmsg` driver directory with only `bind`, `module`, `uevent`, and `unbind`, and `hits=0 needle=PMIC_RTR records=2200`. The broad `rpmsg` grep is not endpoint evidence because the run tag itself contained `rpmsg`.

Run 156 corrected the list-dir bounds and avoided `rpmsg` in the probe tag. It completed with `version=10,label=d4-clear-pmiclink-sysfs-156,phase=done`. Before and after a one-second wait, `/sys/class/remoteproc` and `/sys/bus/rpmsg/devices` were empty, `/sys/bus/rpmsg/drivers/pmic_glink_rpmsg` still contained only `bind`, `module`, `uevent`, and `unbind`, and the PMIC GLINK parent contained only generic attributes plus the IPCC supplier. The UCSI, altmode, and charger children remained missing before and after the wait. The pre PMIC_RTR and PMIC_LOGS greps had zero hits; the post files only match the earlier quiet-grep summary lines and are not real endpoint creation.

Run 157 added `qcom_q6v5_pas.ko` to the previous USB module set. That created the `3000000.remoteproc-adsp` platform device and the `qcom_q6v5_pas` driver, but the driver still had no bound devices and `/sys/class/remoteproc` stayed empty. Kernel evidence shows the remoteproc nodes waiting for `/soc/qcom,smp2p-*/slave-kernel` suppliers, so PAS alone is not sufficient.

Run 158 added `smp2p.ko` and `smp2p_sleepstate.ko` before `qcom_q6v5_pas.ko`. That cleared the ADSP supplier wait, bound `qcom_q6v5_pas` to ADSP/CDSP/MSS/WPSS, and created `/sys/class/remoteproc/remoteproc0..3`. The next barrier was firmware: ADSP and CDSP both requested `adsp.mdt` and `cdsp.mdt` and failed with `request_firmware` error `-2`. RPMSG devices remained empty and the PMIC parent still had no UCSI, altmode, or charger children.

The ADSP/CDSP firmware used for run 159 came from the OTA `modem` partition, not from a checked-in blob. The extracted FAT16 image contained `/image/adsp*` and `/image/cdsp*`; the staged list has 76 non-`.jsn` files and hash `77952b5eb7a22a6e25b4ced31b1c6e9b8ac803d06f16736e89443acff2e8639d`. The key MDT hashes are `adsp.mdt` `ba85469767db03711f74593e7bb30034d14318efeeeea8a3fb17946e76bd5e7a` and `cdsp.mdt` `1360e929fe6b28d3cf1bd21fe25bd4817fc74165b9710a31c71bc50bd8497667`.

Run 159 staged those 76 ADSP/CDSP firmware files into `/lib/firmware` in the initramfs, using the same smp2p/PAS/USB/PMIC module closure. The run reached `version=13,label=d4-clear-adsp-fw-sysfs-159,phase=done`. Kernel logs show `remoteproc0` booting `adsp.mdt`, `remoteproc1` booting `cdsp.mdt`, and both processors reporting `now up`. `/sys/bus/rpmsg/devices` then populated with ADSP and CDSP GLINK endpoints, including `PMIC_LOGS_ADSP_APPS` and `PMIC_RTR_ADSP_APPS`; `/sys/bus/rpmsg/drivers/pmic_glink_rpmsg` bound both PMIC endpoints. The PMIC GLINK parent also gained `soc:qcom,pmic_glink:qcom,ucsi`, `soc:qcom,pmic_glink:qcom,altmode`, and `soc:qcom,pmic_glink:qcom,battery_charger` children. This reproduces the stock PMIC GLINK child layer inside stage0.

Run 160 kept the run 159 firmware closure and made a bounded Clear-only role request, but still used the earlier imperfect PHY list. It reached `phase=after_role` and wrote a detailed hostdiag marker at `elapsed=1`, then returned to fastboot before the post snapshot. The marker shows the PMIC UCSI child exists, but UCSI `typec/port0` and the UCSI source power supply are absent, `a600000.ssusb` is still deferred, `a600000.dwc3` is absent, `xhci=0/0`, and the recovery eUSB2 supplier modules are not loaded (`reppm/snps/m31` all `0`). The DWC3 kmsg says `unable to get hsphy device`.

Static module inspection after run 160 found the mistake: the vendor module directory has `phy-msm-snps-eusb2.ko`, `phy-msm-m31-eusb2.ko`, and `repeater-qti-pmic-eusb2.ko`, while the earlier list named missing `phy-msm-snps-hs.ko` and `eusb2-repeater.ko`. `modules.load.recovery` loads `phy-msm-ssusb-qmp.ko`, `phy-msm-snps-eusb2.ko`, `phy-msm-m31-eusb2.ko`, `dwc3-msm.ko`, and later `repeater-qti-pmic-eusb2.ko`. The hashes are `phy-msm-snps-eusb2.ko` `8927b9d4deb789c791cd6f927c3fddad70d6e9cc25be261c0849cbec88aed4bf`, `phy-msm-m31-eusb2.ko` `13853130bb6a036c7d0f3ff8f996fea0173bf01a151314d1f2455cff4ba98f48`, and `repeater-qti-pmic-eusb2.ko` `a5b91ebbd9bee6713f68f505e4669a041a06a4fc1746dec324283e34e6d87981`.

Run 161 replaced the missing/wrong PHY names with the exact recovery eUSB2 supplier set while keeping ADSP/CDSP firmware staged. That moved the boundary again. Pre-role metadata shows `a600000.ssusb` bound to `msm-dwc3`, `a600000.dwc3` exists and is bound to `dwc3`, `/sys/class/usb_role` has both `a600000.ssusb-role-switch` and `a600000.dwc3-role-switch`, `/sys/class/typec` has `port0` and `port0-partner`, UCSI `typec/port0` exists with role attributes, and the UCSI source power supply exists. The host Mac also found the Expose Stage0 HID gadget and sent one `status` report. The payload reached only `phase=after_pre`; the first bounded role/disconnect action after that caused a return to fastboot before `phase=after_role`, so role-write ordering is now the next isolated question.

Run 162 used the same firmware and exact recovery PHY closure without explicit role writes, but did enter the hostdiag observe loop. It reached the detailed hostdiag marker at `elapsed=3`, with `native_roles=device/-/-/peripheral`, `typec=host_[device]/source_[sink]/-/empty`, PMIC/UCSI/typec/DWC3/UDC all present, and `xhci=0/0`. It stopped before `phase=after_observe` and returned through fastboot. Run 163 removed the hostdiag loop and kept only the same pre-role snapshots; it reached `phase=done` and returned to Android. That separates the stable pre-role baseline from the hostdiag sampling path.

Run 164 split only the first run 161 action, `/sys/class/udc/a600000.dwc3/soft_connect=0`, and also reached `phase=done`. The write failed with `errno=22` (`unsupported command '0'`) but did not reset the phone, so it is not the reset boundary. Run 165 then used per-write markers through the original role sequence. It reached `phase=after_glink_power` and returned through fastboot before `after_glink_data`, isolating the next write, `/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi/typec/port0/data_role=host`, as the first reset-inducing operation in that sequence.

Run 166 skipped all data-role writes and tried source setup plus `a600000.ssusb-role-switch=host`. It completed, but the attempted writes were ineffective: `preferred_role=source` failed with `EACCES`, `power_role=source` failed with `EINVAL`, `ssusb_role=host` failed with `EINVAL`, and `dwc3_role=host` failed with `ENOENT`. No xHCI or USB device entries appeared. Run 167 tested data-role writes without the source-power sequence; it reached `phase=after_class_data` and returned through fastboot before `after_glink_data`, which isolated the direct PMIC/UCSI path as the unsafe write. Run 168 then tested only `/sys/class/typec/port0/data_role=host`; it reached `phase=done`, returned to Android, and captured `payload_write_file_line_failed ... label=class_data_host ... errno=70`. The pre/post Type-C class and `port0` directory snapshots were byte-identical. The safe class path is therefore not a working transition; it is rejected with `ECOMM`, while the direct PMIC/UCSI `typec/port0/data_role=host` path remains the reset-inducing boundary.

Run 169 added pre kmsg capture and post role-file reads around the public class write. It reached `phase=after_class_data` and returned through fastboot after the post directory listings but before the post role-file reads and post kmsg files. That run should be treated as an instrumentation boundary: run 168 proves the public class write alone can complete, while run 169 shows extra post-read inspection can perturb the failed UCSI state. Run 170 split the question again by collecting immediate post-write kmsg and avoiding post role-file reads. The first unmonitored run returned through fastboot without new `*170*` metadata, but the HID-monitored rerun reached `phase=done`, returned to Android, and reproduced the `errno=70` public class data-role failure. Its UCSI/PMIC/typec kmsg files did not include a more specific vendor error; they show the usual UCSI connector / `ssusb@a600000` fixed dependency cycle, `pmic_glink` device-link failure, successful `ucsi_qti_glink.ko` load, UCSI child/typec path existence, and the payload write failure.

Run 171 reran the same immediate-kmsg payload after updating `expose-tool` so all output files under `/expose-metadata/aconfig/` use the same owner and SELinux label as durable marker files. That fixed the unreadable class/link/data-role evidence files from run 170. The clean pre-state is `class_port0_link -> ../../devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi/typec/port0`, `class_port0_device_link -> ../../../soc:qcom,pmic_glink:qcom,ucsi`, and both public class and direct PMIC/UCSI data-role files read `host [device]`. The write to `/sys/class/typec/port0/data_role` still failed with `errno=70`, and class/typec/USB-role directory listings were unchanged pre/post.

Runs 172 through 177 turned the HAL-gate sampler into a bounded instrumentation question. Run 172 sampled too early: at the first `t0` snapshot, `/sys/class/typec` was empty, the PMIC/UCSI child path was missing, the phase marker reached only `after_t0`, and the second payload sleep never completed before the host reboot command. Run 173 put the wait at the front, but the single long sleep produced no `*173*` metadata and only stage0 status/tick HID reports. Run 174 replaced the long sleep with a durable wait loop for `/sys/class/typec/port0`; HID reported the path absent from 1 through 7 seconds, then payload progress stopped while stage0 ticks continued and the phone returned to fastboot. Run 175 removed repeated metadata writes and still stopped after HID-only `stat()` polling reported the same path absent through 7 seconds. Run 176 moved the delay into native stage0 dispatch and then took one bounded snapshot at about 13 seconds, but that build accidentally dropped the ADSP/PAS/smp2p closure (`smp2p`, `smp2p_sleepstate`, `qcom_q6v5_pas`, and its support modules), so its empty `/sys/class/typec` snapshot is a build-closure regression rather than a readiness result. Run 177 restored the full closure and repeated the delayed one-shot snapshot; it reached `phase=done`, returned to Android, and preserved the HAL gate state: `/sys/class/typec` contained `port0` and `port0-partner`, `power_operation_mode=usb_power_delivery`, partner `supports_usb_power_delivery=yes`, USB PD exposed `pd0`, and the role files still read `host [device]` and `source [sink]`.

Run 178 tested whether the same-boot Stage0 HID gadget was blocking the public class role swap. It used the corrected run 177 closure, read the HAL gate state, unbound `/config/usb_gadget/expose/UDC`, verified the gadget UDC file became empty, and then wrote `host` to `/sys/class/typec/port0/data_role`. The write still failed with `errno=70` (`ECOMM`), and the only xHCI sysfs hit was `a600000.ssusb/xhci_test`; no real xHCI child/root hub appeared. The remaining blocker is therefore not merely that the Stage0 HID gadget is still bound.

Runs 179 through 187 corrected an important build-closure error. The 179/181/182/183/184/185/186 family copied the vendor_dlkm extras into `/lib/modules`, but the final `/expose-modules.load` did not include `smp2p.ko` or `smp2p_sleepstate.ko`, because those modules were absent from `VENDOR_MODULES_DIR` and only present in the extra vendor_dlkm source directory. Run 184 made this visible: `qti_pmic_glink.ko` and `ucsi_qti_glink.ko` loaded, but `module_smp2p` and `module_smp2p_sleepstate` were missing at payload time; `/sys/class/remoteproc` was empty, remoteproc devices were deferred on `smp2p-*/slave-kernel`, the PMIC parent bound but lacked `pmic_glink_ucsi`, and `/sys/class/typec` was empty. Run 180 is not a valid discriminator because `STAGE0_CONTROL_SECONDS=8` killed a 20-second payload wait. The build script now resolves a requested vendor module from `EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR` when the vendor dependency-expanded list names a module that is missing from `VENDOR_MODULES_DIR` but present in vendor_dlkm. This preserves the request/dependency-expanded load position instead of merely copying the file into the initramfs.

Run 187 is the fixed-closure proof. The embedded `/expose-modules.load` includes `ipclite.ko`, `smp2p.ko`, `smp2p_sleepstate.ko`, `qcom_q6v5_pas.ko`, `pdr_interface.ko`, `qti_pmic_glink.ko`, and `ucsi_qti_glink.ko` in the intended order. It reached `phase=done`, returned to Android, and preserved `/sys/class/remoteproc/remoteproc0..3`, `/sys/class/typec/port0` plus `port0-partner`, the PMIC UCSI child, and `glink_typec_port0`. That reclassifies runs 182 through 186 as under-loaded vendor_dlkm closure probes, not as evidence that the full closure failed.

Run 189 repeated the public class `data_role=host` write under the fixed closure. It reached `phase=done`; pre and post Type-C state stayed `data_role=host [device]`, `power_role=source [sink]`, `power_operation_mode=usb_power_delivery`, and partner PD support `yes`. The write to `/sys/class/typec/port0/data_role` still failed with `errno=70`, and `/sys/bus/usb/devices` stayed empty. This preserves the UCSI `SET_UOR` conclusion after the build-closure fix: the public class path reaches UCSI and is rejected by the PPM/partner communication state.

Run 190 split the direct controller role-switch path from the UCSI class path. Its pre-state had `/sys/class/usb_role/a600000.ssusb-role-switch/role=device`, Type-C still `host [device]` / `source [sink]`, and no USB bus devices. The payload wrote `host` to `/sys/class/usb_role/a600000.ssusb-role-switch/role`; the syscall reported `errno=22`, but the state changed to `host`, `/sys/bus/usb/devices` gained `usb1`, `usb2`, `1-0:1.0`, and `2-0:1.0`, and `/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3/xhci-hcd.1.auto` appeared. The `a600000.dwc3-role-switch` sysfs directory appeared as a downstream class entry, but it still had no writable `role` file, so the attempted DWC3 role write failed with `ENOENT`. Type-C data and power role files remained `host [device]` and `source [sink]`. This validates `a600000.ssusb-role-switch` as the authoritative DWC3/xHCI host-mode trigger, independent of UCSI `data_role` success; the remaining unproven layer is downstream device/HID enumeration under a physical hub/keyboard topology.

Run 194 packages the run 190 finding into the D4 keyboard path and proves downstream hub/HID enumeration. The operator used a manual switch topology: `fastboot boot` over the direct Mac cable, then moved Clear to the powered hub with a Dell KB216 and Yiancar-Designs NK87 attached immediately after upload. The payload reached `phase=done` and returned to stock Android without a panic. `ssusb` was already `host` in the pre snapshot, Type-C stayed `host [device]` / `source [sink]`, and `xhci-hcd.1.auto` was present. `/sys/bus/usb/devices` contained the hub tree before and after the diagnostic loop; `/sys/class/hidraw` contained `hidraw0..4`; `/sys/class/input` contained `event0..7` and `input0..7`; kmsg shows both the Dell KB216 and NK87 enumerated as USB HID/input devices under `usb-xhci-hcd.1.auto`. This closes downstream USB/HID enumeration for Clear's powered-hub topology. Caveats: `/dev/dri/card0` was absent after the manual cable switch, so the RM69260 display diagnostic failed at open (`errno=2`), and stage0 had not synthesized `/dev/input`, so keyboard events are not yet wired into an on-screen shell. Build-only 191 was superseded because native init still compiled the periodic device-role force path; intermediate 192/193 builds validated the wrapper fixes but missed either the fixed closure or the extra vendor_dlkm/firmware staging. The post-return collector now accepts `METADATA_ACONFIG_PATTERNS`, including globbed metadata files after the 2026-05-02 stdin/glob fix, and the 194 capsule records the exact phase/ssusb metadata globs to pull after Android returns.

Run 195 closes the next D4 runtime layer. It reused the manual-switch topology,
kept the same Nothing-specific ssusb host action, synthesized `/dev/input`
event nodes from `/sys/class/input`, and ran the existing evdev observer without
requiring `/dev/dri/card0`. The run reached `phase=done`, returned to stock
Android, opened 8 event devices, and recorded 378 `EV_KEY` events. The key log
captures the requested attended sequence, including `A`, `S`, `D`, `ENTER`, and
Caps Lock-related codes, and the USB diagnostic counters show `events` climbing
from 0 to 348 during the loop. This is a real keyboard input proof in stage0,
not just HID enumeration. The remaining D4 work is to connect those key events
to a command/shell path and, separately, recover a visible display path after
the manual cable switch.

Run 196 closes the next command/control layer. It added
`keyboard-command-nothing-ssusb-loop`, a tiny internal stage0 command bridge
that recognizes the key-down sequence `A,S,D,ENTER` and writes a durable
`stage0-key-sequence-control` action file. The first attended attempt did not
move the phone to the hub and correctly produced `result=not_triggered`. The
retry used the same manual-switch topology and succeeded:
`expose-clear-d4-keyboard-ssusb-command-196-action.txt` reports
`result=triggered`, `triggered=1`, `sequence=A,S,D,ENTER`,
`trigger_elapsed=6`, and `trigger_key_events=62`; the summary also reports
`triggered=1`, `open_devices=8`, `input_dev_entries=8`, `hidraw_entries=5`,
and `usb_counts=20/8/6`. Kmsg contains
`payload_keyboard_command_triggered ... sequence=A,S,D,ENTER`. Evidence is in
`20260502T095306Z-d4-clear-keyboard-ssusb-command-196-retry-postandroid`;
pre/post bootloader captures are
`20260502T095142Z-pre-d4-clear-keyboard-ssusb-command-196-retry-manual` and
`20260502T095330Z-post-d4-clear-keyboard-ssusb-command-196-retry-triggered`.
This is not yet an interactive shell, but it proves physical USB keyboard input
can trigger trusted stage0 control behavior and persist the control output
after Android returns.

Run 197 tested the display-retention side without regressing the control path.
It wrapped the proven `keyboard-command-nothing-ssusb-loop` with
`drm-keyboard-command-nothing-ssusb-loop`, whose intent was to open and commit
`/dev/dri/card0` while the phone was still attached to the Mac, then keep that
DRM fd alive while the operator moved Clear to the powered hub and typed
`A,S,D,ENTER`. The first attempt missed the switch cue and returned to
fastboot; the retry moved to the hub and triggered successfully. The action
file reports `result=triggered`, `triggered=1`, `trigger_elapsed=19`,
`trigger_key_events=7`, `open_devices=3`, `hidraw_entries=2`, and
`usb_counts=16/7/5`. The DRM pre-open failed before the switch was relevant:
`expose-clear-d4-keyboard-ssusb-display-command-197-display.txt` reports
`result=display_failed`, `step=open`, `errno=2`, `waited=21`, `fb=0`, and
`draw_count=0`. So run 197 preserves the keyboard command proof but moves the
display blocker earlier: `/dev/dri/card0` is not yet materialized during this
stage0 window, even while the phone remains on the Mac cable.

Run 198 promoted the keyboard bridge from a fixed chord to tiny command-line
semantics. `keyboard-shell-nothing-ssusb-loop` collects printable key-down
events into a line buffer, treats Enter as submit, and executes built-in
commands. The attended run used the same manual-switch topology and asked the
operator to type `status` then Enter. The transcript records a first mistyped
line `TATUS`, then the successful line `STATUS`. The result file reports
`result=ok`, `line=STATUS`, `trimmed_line=STATUS`, `command=STATUS`, and
`message=status_snapshot_captured`. It executed at `elapsed=10` with
`key_events=25`, `open_devices=8`, `input_dev_entries=8`, `hidraw_entries=5`,
`usb_counts=20/8/6`, `role_writes=1`, `host_write_counts=1/1`,
`pmic_ucsi=1/1/1/1`, and `modules=1/1/1/1/1`. Evidence is in
`20260502T104320Z-d4-clear-keyboard-ssusb-shell-198-postandroid`, with
pre/post bootloader bundles
`20260502T104120Z-pre-d4-clear-keyboard-ssusb-shell-198-manual` and
`20260502T104352Z-post-d4-clear-keyboard-ssusb-shell-198-status-command`.
This is still a small built-in interpreter, not a POSIX shell, but it proves
physical keyboard input can drive a typed stage0 command and persist that
command's output.

Run 199 is staged as a build-only follow-up, not yet phone-run. It extends the
198 one-line command path with `keyboard-shell-session-nothing-ssusb-loop`, a
bounded session mode that accepts up to eight submitted lines and exits on
`DONE`/`EXIT`/`QUIT`. The vocabulary is now `STATUS`, `HELP`, `ECHO <text>`,
`MARK <text>`, `READMARK`/`READ`, and `DONE`. Each non-empty submitted line
writes both latest and indexed durable line/result files, so the next attended
run can prove a command sequence rather than overwrite the previous command's
result. The intended operator sequence is `mark d6` Enter, `readmark` Enter,
`status` Enter, and `done` Enter. The build-only artifact is
`/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d4-clear-keyboard-ssusb-shell-session-199/boot.img`
with SHA-256
`586fa0ff415efbec161ff9ca0028d85faa81997af6a279415b3a0b7ca688b71d`; capsule:
`docs/nothing-d4-clear-keyboard-ssusb-shell-session-199-capsule.yaml`. This
does not change the physical classification: it still requires the attended
Mac-to-hub switch and keyboard input.

Run 200 is also staged build-only, not phone-run. It is the direct correction
to run 197's display pre-open hypothesis: run 197's packaged module request was
the fixed USB host closure and did not include the MSM DRM display module
closure. The new
`bootimg-d4-clear-keyboard-ssusb-display-command-msmdrm-200` artifact keeps the
same keyboard-command/manual-switch shape but adds
`msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:`
to the module request. Dependency expansion placed `drm_display_helper.ko`
before `msm_drm.ko`, and the build records
`vendor-module-load-expanded.txt` SHA-256
`80bfc216c6800a3c90c0dc1e86a9202cf2692cf0e2997c1dff5fa2464666587e`. The boot
image is
`/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d4-clear-keyboard-ssusb-display-command-msmdrm-200/boot.img`
with SHA-256
`f9db191be6210cfc8041ecc3dd0353f2e7664adda78c7864abe24b2f545ace42`; capsule:
`docs/nothing-d4-clear-keyboard-ssusb-display-command-msmdrm-200-capsule.yaml`.
The next attended result should therefore distinguish "card0 absent because
MSM DRM was not packaged" from "card0 absent despite MSM DRM loading with the
RM69260 selector."

Source inspection explains the run 168 and 178 error shape. The public Type-C class `data_role` store requires a DRD port and calls the port's `dr_set` operation; the role-file brackets show the current role, so `host [device]` means host-capable but currently device. For UCSI connectors, `dr_set` is `ucsi_dr_swap`: it requires a partner, sends `UCSI_SET_UOR` with `UCSI_SET_UOR_ACCEPT_ROLE_SWAPS`, and waits for a connector-change completion. The common UCSI error mapping returns `-ECOMM` only for `UCSI_ERROR_CC_COMMUNICATION_ERR`, after the PPM reports an error for the command. Qualcomm's `ucsi_glink` driver is just the PMIC GLINK transport for UCSI read/write/notify; it does not expose a separate vendor role path. The Qualcomm HAL also writes this same public class node for data-role swaps. That means the public class path is not a permission, HAL-gate, or Stage0-gadget failure; it reaches the UCSI role-swap machinery and is rejected by the partner/PPM communication state.

## Working Conclusion

The first known Clear divergence has moved downstream again. Stage0 can reproduce the stock ADSP/CDSP remoteproc, PMIC RPMSG, PMIC GLINK child-device layer, UCSI `typec/port0`, UCSI source power supply, `a600000.ssusb`, `a600000.dwc3`, USB role-switch class entries, UDC, same-boot HID gadget, DWC3/xHCI host root hubs, downstream powered-hub keyboard HID/input enumeration, synthesized `/dev/input` event nodes, real evdev key events, and a key-sequence-triggered stage0 control action. The required software baseline is: smp2p plus PAS loaded in dependency-expanded order, exact ADSP/CDSP firmware staged, recovery eUSB2/QMP PHY suppliers loaded, vendor_dlkm modules loaded from their extra source directory at their requested positions instead of only being copied, and the phone physically moved from the Mac fastboot cable to the powered hub/keyboard topology after `fastboot boot` upload.

There are now two separate role paths with different meanings. The public Type-C class path `/sys/class/typec/port0/data_role=host` still reaches UCSI `SET_UOR` and fails with `errno=70` (`ECOMM`) even after the fixed closure and even after unbinding the Stage0 HID gadget. That path remains a partner/PPM communication problem under the Mac-control topology. The direct controller path `/sys/class/usb_role/a600000.ssusb-role-switch/role=host` is authoritative for DWC3 host mode: run 190 changes `ssusb` from `device` to `host` and creates `xhci-hcd.1.auto`, `usb1`, and `usb2`, even though the write syscall reports `EINVAL`. The downstream `a600000.dwc3-role-switch` class entry is a mirror without a writable `role` file in this boot shape.

The next low-risk phone run is no longer another bare Type-C class role write,
generic host-enumeration probe, standalone evdev proof, internal control action
proof, "open DRM slightly earlier while waiting for the hub switch" retry, or
single-command shell proof. The 199 build-only artifact is the queued keyboard
vocabulary expansion, and the 200 build-only artifact is the queued display
materialization retry with the MSM DRM module closure present. Both should keep
the 194/195/196/197/198 manual-switch topology.
Static/source work on UCSI `SET_UOR` is still useful for explaining why the
Type-C class state remains `host [device]`, but it is no longer blocking
controller host, HID enumeration, key-event capture, or key-triggered control.

## Candidates

Candidate: clear-pmic-glink-ucsi-child-wait-and-kmsg
Phase: Type-C / PD partner state
Status: validated for child materialization, controller host, downstream HID enumeration, and stage0 evdev key events
Hypothesis: Stage0 loads `qti_pmic_glink` and `ucsi_qti_glink`, but the PMIC GLINK child layer does not finish materializing until the ADSP PMIC RPMSG endpoints are present. Without the UCSI/typec/power/mux child devices, writes to `a600000.ssusb` can update a visible role path while failing to run the stock partner/VBUS/mux path that leads to DWC3 host mode and xHCI.
Stock evidence: Stock Android has DFP/source/host in `dumpsys usb`, FSA4480 UCSI events in `logcat-kernel.txt`, `xhci-hcd.1.auto`, root hubs, HID nodes, and keyboard input events. Static dependencies connect `dwc3-msm`, `wcd_usbss_i2c`, `fsa4480-i2c`, `ucsi_qti_glink`, and `qti_pmic_glink`.
Stage0 divergent state: Hostdiag 144 has all tracked module flags set and reports native role host on `a600000.ssusb`, but `pmic_child_flags=1/1/1/0/0/0/0/0/0/0/0/0`, `typec_entries=0`, `xhci=0/0`, `hidraw_entries=0`, and `key_events=0`. Runs 145 through 156 repeatedly show the same missing PMIC/UCSI child layer. Runs 155 and 156 narrow the missing prerequisite to ADSP PMIC RPMSG: no remoteproc class entries, no RPMSG devices, no `pmic_glink_rpmsg` bound endpoint entries, and no PMIC GLINK platform children. Run 159 closes this candidate's child-materialization portion: with smp2p, PAS, and the staged ADSP/CDSP firmware, the PMIC RPMSG endpoints bind and the PMIC parent gains `qcom,ucsi`, `qcom,altmode`, and `qcom,battery_charger`.
Paths/functions: `/sys/devices/platform/soc/soc:qcom,pmic_glink`, `/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi`, `/sys/class/typec`, `/sys/class/usb_role/a600000.ssusb-role-switch/role`, `/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3/`, `qti_pmic_glink`, `ucsi_qti_glink`, `fsa4480-i2c`, `wcd_usbss_i2c`, `dwc3-msm`.
Payload delta: Keep the firmware-staged closure and corrected vendor_dlkm load order as the baseline for future USB host tests. For controller-host tests, use `a600000.ssusb-role-switch=host` as the bounded role action and treat role readback plus xHCI/root hubs as the proof signal.
Proof signal: Met for child materialization in run 159, controller host registration in run 190, hub/keyboard HID/input enumeration in run 194, and real evdev key events in run 195.
Disproof signal: Not hit for enumeration or evdev. Future failures should be assigned to key-to-shell/control bridging or display retention after the manual switch rather than to VBUS/hub power.
Conflict set: clear-broad-role-force, clear-dwc3-softdep-exact-preload, clear-eud-detach.
Confidence: medium-high

Candidate: clear-adsp-pmic-rpmsg-readiness
Phase: PMIC GLINK transport readiness
Status: validated
Hypothesis: PMIC GLINK parent binding is not enough. The UCSI, altmode, and charger platform children materialize only after the ADSP GLINK/RPMSG PMIC endpoints are present and bound to `pmic_glink_rpmsg`; stage0 reaches the parent but not that transport layer.
Stock evidence: The stock PMIC GLINK oracle has `soc:qcom,pmic_glink:qcom,ucsi`, `qcom,altmode`, and `qcom,battery_charger` platform children, and `/sys/bus/rpmsg/drivers/pmic_glink_rpmsg` is bound to `PMIC_LOGS_ADSP_APPS` and `PMIC_RTR_ADSP_APPS` endpoints under `3000000.remoteproc-adsp:glink-edge`.
Stage0 divergent state: Runs 153 and 154 have the PMIC GLINK parent and `pdr` hits, but the child paths remain absent. Run 156 completed the transport check cleanly: remoteproc and RPMSG device listings were empty pre/post, `pmic_glink_rpmsg` had only generic driver files, the PMIC parent had no UCSI/altmode/charger children, and post PMIC_RTR/PMIC_LOGS hits were self-matches from earlier quiet-grep summaries. Run 159 validates the hypothesis: ADSP/CDSP firmware staging brings up ADSP GLINK endpoints, binds `PMIC_LOGS_ADSP_APPS` and `PMIC_RTR_ADSP_APPS` to `pmic_glink_rpmsg`, and the UCSI/altmode/charger platform children appear.
Paths/functions: `/sys/bus/rpmsg/devices/3000000.remoteproc-adsp:glink-edge.PMIC_RTR_ADSP_APPS.-1.-1`, `/sys/bus/rpmsg/devices/3000000.remoteproc-adsp:glink-edge.PMIC_LOGS_ADSP_APPS.-1.-1`, `/sys/bus/rpmsg/drivers/pmic_glink_rpmsg`, `/sys/devices/platform/soc/soc:qcom,pmic_glink`, `qti_pmic_glink`, `pdr_interface`, `qcom_glink_smem`, `qcom_ipcc`.
Payload delta: No standalone follow-up. Carry forward the smp2p/PAS/firmware closure and test the next layer.
Proof signal: Met in run 159: `PMIC_RTR_ADSP_APPS` and `PMIC_LOGS_ADSP_APPS` bind to `pmic_glink_rpmsg`, followed by UCSI/altmode/charger platform children.
Disproof signal: Not hit. The PMIC RPMSG endpoints and child creation moved together.
Conflict set: clear-pmic-glink-ucsi-child-wait-and-kmsg, clear-dwc3-softdep-exact-preload.
Confidence: medium

Candidate: clear-adsp-remoteproc-firmware-availability
Phase: PMIC GLINK transport readiness
Status: validated
Hypothesis: After smp2p lets `qcom_q6v5_pas` bind the ADSP/CDSP remoteproc devices, stage0 still lacks the exact firmware files normally provided by `/vendor/firmware_mnt/image`. Staging `adsp.mdt`, `cdsp.mdt`, their segment blobs, and dtb blobs in `/lib/firmware` should let ADSP/CDSP boot and expose the PMIC GLINK endpoints.
Stock evidence: Stock Android has the ADSP PMIC RPMSG endpoints and PMIC GLINK child layer. The vendor fstab mounts the `modem` partition at `/vendor/firmware_mnt`, and the OTA `modem` partition contains the ADSP/CDSP firmware family under `/image`.
Stage0 divergent state: Run 158 creates `remoteproc0..3`, but ADSP and CDSP fail `request_firmware` for `adsp.mdt` and `cdsp.mdt` with error `-2`; RPMSG devices remain empty. Run 159 stages the 76-file ADSP/CDSP list into `/lib/firmware`, after which remoteproc0 and remoteproc1 boot and report `now up`.
Paths/functions: `/lib/firmware/adsp.mdt`, `/lib/firmware/cdsp.mdt`, `/sys/class/remoteproc/remoteproc0`, `/sys/class/remoteproc/remoteproc1`, `qcom_q6v5_pas`, `qcom_glink`, `qcom_glink_smem`, `/sys/bus/rpmsg/devices`.
Payload delta: Keep `EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE` as a bounded staging hook for remoteproc readiness tests; do not commit firmware blobs.
Proof signal: Met in run 159: ADSP/CDSP boot, RPMSG endpoints appear, PMIC endpoints bind, and PMIC GLINK UCSI/altmode/charger children appear.
Disproof signal: Not hit. If future firmware-staged runs regress, compare the staged manifest hash and remoteproc kmsg first.
Conflict set: clear-adsp-pmic-rpmsg-readiness.
Confidence: high

Candidate: clear-typec-role-after-pmic-child
Phase: Type-C / PD partner state
Status: closed for controller-host bring-up; public class data-role write still rejected with `ECOMM`; direct PMIC/UCSI data-role write unsafe; gadget unbind insufficient
Hypothesis: Once the firmware-staged closure and exact PHY supplier set create the PMIC GLINK UCSI child, UCSI `typec/port0`, and DWC3, a smaller UCSI/typec role or source transition may be enough to move `port0` to source/host and unblock xHCI. If UCSI/typec state reaches source/host but xHCI stays absent, the first remaining divergence moves to DWC3 host mode, VBUS, or xHCI registration.
Stock evidence: The stock hub oracle has `port0` DFP/source/host, `source_power=true`, `host_connected=true`, `xhci-hcd.1.auto`, root hubs, HID nodes, and keyboard input.
Stage0 divergent state: Run 159 proves the PMIC child layer can exist in stage0. Run 160 shows that without the exact recovery eUSB2 PHY suppliers, UCSI `typec/port0`, UCSI source power supply, and DWC3 are still absent and `a600000.ssusb` remains deferred. Run 161 adds those suppliers and reaches the complete pre-role baseline: `typec/port0`, `port0-partner`, UCSI source power supply, `a600000.dwc3`, USB role class entries, and same-boot HID gadget. Run 163 proves that baseline is stable when hostdiag and role writes are omitted. Run 164 shows the UDC soft-disconnect write is nonfatal but fails with `EINVAL`. Run 165 reaches `after_glink_power` and resets on the next direct PMIC/UCSI `data_role=host` write. Run 167 confirms the direct PMIC/UCSI data-role write is itself reset-inducing. Run 168 shows the `/sys/class/typec/port0/data_role=host` write is safe only because it fails with `ECOMM`; the Type-C class and `port0` directory listings do not change. Runs 170 and 171 reproduce that immediate public-class failure and show both class and PMIC/UCSI data-role files are still `host [device]` before the attempted swap. Run 169 shows that post-failure role-file reads can turn the same failed transition into a fastboot return. Runs 172 through 175 show that even read-only readiness probing is unsafe if it repeatedly touches an absent `/sys/class/typec/port0`: HID reports it absent through 7 seconds, then payload progress stops while stage0 ticks continue and the phone returns to fastboot. Run 176 avoids polling and returns cleanly, but it under-loaded the ADSP/PAS/smp2p closure, so its empty Type-C snapshot is not a valid readiness result. Run 177 restores the full closure and proves the HAL gate state is present at about 13 seconds: `port0`/partner, `supports_usb_power_delivery=yes`, `power_operation_mode=usb_power_delivery`, USB PD `pd0`, and role files `host [device]` plus `source [sink]`. Run 178 unbinds the Stage0 gadget before the public class data-role write; the gadget UDC file becomes empty, but the write still fails with `ECOMM` and no xHCI child appears. Run 189 repeats the public class write after the fixed vendor_dlkm load-list correction and still gets `ECOMM`. Run 190 proves this Type-C class failure is not necessary for controller host mode: `a600000.ssusb-role-switch=host` changes the controller role and creates xHCI/root hubs while Type-C remains `host [device]`.
Paths/functions: `/sys/class/typec/port0`, `/sys/class/usb_role/a600000.ssusb-role-switch/role`, `/sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi`, `/sys/devices/platform/soc/a600000.ssusb`, `/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3`, `ucsi_qti_glink`, `fsa4480-i2c`, `dwc3-msm`.
Payload delta: Do not use public Type-C `data_role=host` as the host-mode trigger for the next Clear D4 attempt. Keep it as a diagnostic only. The host payload should write `a600000.ssusb-role-switch=host`, then separately record whether Type-C remains `host [device]` or later catches up.
Proof signal: Already disproven as the host trigger by runs 168/178/189, and bypassed for controller host by run 190. A future hub run can still prove whether Type-C state eventually follows the controller transition.
Disproof signal: A future topology where public Type-C `data_role=host` succeeds and produces xHCI/root hubs would reopen this candidate; current evidence says do not block on it.
Conflict set: clear-broad-role-force, clear-dwc3-softdep-exact-preload, clear-eud-detach.
Confidence: medium-high

Candidate: clear-ssusb-role-switch-authoritative-host
Phase: DRD / DWC3 host mode
Status: validated for controller host, xHCI root hubs, downstream HID/input enumeration, stage0 evdev key events, and key-triggered stage0 control
Hypothesis: On Nothing/Clear, `/sys/class/usb_role/a600000.ssusb-role-switch/role` is the authoritative role-switch path for the Qualcomm controller. Writing `host` there can move `a600000.ssusb`/DWC3 into host mode and register xHCI even if UCSI Type-C `data_role` remains bracketed as current device.
Stock evidence: Stock hub oracle has `a600000.ssusb/a600000.dwc3/xhci-hcd.1.auto`, `usb1`, `usb2`, hub and keyboard devices, HID raw, and input events. Stock no-hub baselines list `a600000.ssusb-role-switch` and `a600000.dwc3-role-switch`, but the latter is downstream of DWC3 creation.
Stage0 divergent state: Run 190 starts with `ssusb` role `device`, no USB bus entries, and Type-C `host [device]` / `source [sink]`. After writing `host` to `a600000.ssusb-role-switch/role`, readback is `host`, `/sys/bus/usb/devices` contains `usb1`, `usb2`, `1-0:1.0`, and `2-0:1.0`, and `xhci-hcd.1.auto` appears under `a600000.dwc3`. The write returns `EINVAL`, so payloads must validate by readback and sysfs side effect instead of syscall success. The later `a600000.dwc3-role-switch` directory has no `role` file, so direct DWC3 role writes are not useful in this boot shape. Run 194 then used the manual-switch powered-hub topology and preserved hub plus keyboard enumeration: `Dell KB216 Wired Keyboard` and `Yiancar-Designs NK87` appeared as HID/input devices under `usb-xhci-hcd.1.auto`. Run 195 used the same topology, synthesized `/dev/input` nodes, opened 8 event devices, and captured 378 key events including `A`, `S`, `D`, `ENTER`, and Caps Lock-related codes. Run 196 used those events to trigger a durable `stage0-key-sequence-control` action from `A,S,D,ENTER`.
Paths/functions: `/sys/class/usb_role/a600000.ssusb-role-switch/role`, `/sys/devices/platform/soc/a600000.ssusb`, `/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3`, `/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3/xhci-hcd.1.auto`, `/sys/bus/usb/devices`.
Payload delta: Keep the single `a600000.ssusb-role-switch=host` action and the `keyboard-command-nothing-ssusb-loop` control bridge; next payloads can focus on shell semantics or display-retention recovery after the hub enumerates.
Proof signal: Met for controller host in run 190, downstream powered-hub HID/input enumeration in run 194, evdev key-event capture in run 195, and key-triggered stage0 control in run 196.
Disproof signal: Not hit for enumeration, evdev, or internal control. If a future run sees the key-triggered control action but no shell behavior, isolate the shell/command interpreter rather than USB host mode.
Conflict set: clear-typec-role-after-pmic-child, clear-dwc3-softdep-exact-preload, clear-eud-detach.
Confidence: high

Candidate: clear-eusb2-phy-supplier-set
Phase: DRD / DWC3 host mode
Status: validated
Hypothesis: The PMIC/UCSI layer is not enough for Clear's controller path. `a600000.ssusb` also needs the recovery eUSB2 PHY supplier set, specifically `phy-msm-snps-eusb2.ko`, `phy-msm-m31-eusb2.ko`, and `repeater-qti-pmic-eusb2.ko`; the earlier `phy-msm-snps-hs.ko` and `eusb2-repeater.ko` names are not present in this vendor module directory.
Stock evidence: `modules.load.recovery` lines 222 through 225 load `phy-msm-ssusb-qmp.ko`, `phy-msm-snps-eusb2.ko`, `phy-msm-m31-eusb2.ko`, and `dwc3-msm.ko`; line 234 loads `repeater-qti-pmic-eusb2.ko`.
Stage0 divergent state: Run 160 has PMIC UCSI but no UCSI typec port, no UCSI source power supply, no DWC3 child, and `a600000.ssusb` waiting for a supplier; the marker shows `reppm/snps/m31=0/0/0`. Run 161 uses the exact supplier set and gets `a600000.ssusb`, `a600000.dwc3`, USB role class entries, UCSI `typec/port0`, UCSI source power supply, UDC, and host-visible Stage0 HID.
Paths/functions: `phy-msm-snps-eusb2.ko`, `phy-msm-m31-eusb2.ko`, `repeater-qti-pmic-eusb2.ko`, `phy-msm-ssusb-qmp.ko`, `dwc3-msm.ko`, `/sys/devices/platform/soc/a600000.ssusb`, `/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3`.
Payload delta: Carry the exact recovery eUSB2 PHY supplier set forward as part of the minimal Clear USB baseline.
Proof signal: Met in run 161.
Disproof signal: Not hit.
Conflict set: clear-dwc3-softdep-exact-preload.
Confidence: high

Candidate: clear-dwc3-softdep-exact-preload
Phase: DRD / DWC3 host mode
Status: validated for DWC3 creation and xHCI root-hub registration when paired with the `ssusb` host write
Hypothesis: Even after PMIC/UCSI is fixed, the DWC3 controller needs the stock/recovery PHY and repeater supplier state before host registration.
Stock evidence: `modules.softdep` line 17 declares generic DWC3 pre-dependencies, while `modules.load.recovery` gives the device-specific eUSB2/QMP supplier set. Stock later logs DWC3 leaving low-power mode, eUSB2 repeater OK, and `xhci-hcd.1.auto` root hub registration.
Stage0 divergent state: Run 144 shows native drivers present and some role writes succeeding, but no xHCI child. Run 161 proves that the corrected recovery eUSB2 supplier set creates DWC3 and UDC before the explicit payload role writes. xHCI remains absent in the pre-role snapshot. Run 190 then pairs that fixed closure with `a600000.ssusb-role-switch=host`, and the DWC3 child plus `xhci-hcd.1.auto` root hubs appear.
Paths/functions: `dwc3-msm.ko`, `phy-msm-snps-eusb2.ko`, `phy-msm-m31-eusb2.ko`, `repeater-qti-pmic-eusb2.ko`, `phy-msm-ssusb-qmp.ko`, `eud.ko`, `/sys/devices/platform/soc/a600000.ssusb`, `/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3/`.
Payload delta: Keep this module/firmware closure as the required baseline for the `ssusb` host payload. Do not treat xHCI sideband or HID as first causes until a hub-attached run proves root hubs appear but downstream devices do not.
Proof signal: Met in run 190: the exact closure plus `ssusb` host readback produces `xhci-hcd.1.auto`, `usb1`, and `usb2`.
Disproof signal: Not hit for root-hub registration. Future failures after root hubs should be assigned to downstream USB enumeration, VBUS/hub power, or HID/input.
Conflict set: clear-pmic-glink-ucsi-child-wait-and-kmsg, clear-eud-detach, clear-broad-role-force.
Confidence: high

Candidate: clear-xhci-sideband
Phase: xHCI registration
Status: downstream effect
Hypothesis: `xhci-sideband.ko` is present in stock and may matter for audio/sideband use once xHCI exists, but current failures happen before the xHCI platform child appears.
Stock evidence: Stock `proc-modules.txt` includes `xhci_sideband`, and `modules.dep` lists `/lib/modules/xhci-sideband.ko`.
Stage0 divergent state: Pre-firmware hostdiag has `xhci=0/0`, so there is no child/root-hub state for sideband to augment. Run 190 creates the xHCI child/root hubs with `xhci-sideband.ko` already included in the ordered closure, but no downstream USB device was physically attached because the Clear phone was still cabled to the Mac host. Re-evaluate only after a hub-attached run creates root hubs but fails HID/input.
Paths/functions: `xhci-sideband.ko`, `/sys/devices/platform/soc/a600000.ssusb/a600000.dwc3/xhci-hcd.1.auto`.
Payload delta: Do not test as a standalone next payload. Revisit only after a run creates an xHCI child but fails at HID or keyboard input.
Proof signal: With xHCI already present, adding sideband changes HID/input behavior.
Disproof signal: No downstream HID/input failure exists yet with a real hub attached; sideband cannot be first cause until that layer is tested.
Conflict set: clear-dwc3-softdep-exact-preload.
Confidence: low

Candidate: clear-eud-detach
Phase: Gadget teardown
Status: lower priority after runs 178 and 190
Hypothesis: EUD/debug mode could hold part of the Qualcomm USB path in a non-host state until detached. Current evidence does not put it ahead of Type-C/UCSI role state under the firmware-staged baseline.
Stock evidence: `modules.softdep` names `eud` before `dwc3_msm`.
Stage0 divergent state: Stage0 durable markers already show empty gadget/UDC state in older hostdiag runs, while xHCI remains absent. Run 178 unbound the Stage0 HID gadget before the public class data-role write; the gadget UDC file became empty, but the role swap still failed with `ECOMM` and no xHCI child appeared. Run 190 then created DWC3/xHCI root hubs without an EUD-specific detach action, so EUD is not ahead of controller host registration. Revisit only if a hub-attached run creates root hubs but no downstream device enumeration.
Paths/functions: `eud.ko`, `/sys/class/udc`, `/sys/devices/platform/soc/a600000.ssusb`.
Payload delta: Keep as a later single-action test only if root hubs appear but the known-good hub/keyboard still fails to enumerate.
Proof signal: EUD detach changes downstream USB device enumeration or HID/input behavior after root hubs already exist.
Disproof signal: EUD state changes but downstream enumeration remains absent under the same hub topology.
Conflict set: clear-dwc3-softdep-exact-preload, clear-pmic-glink-ucsi-child-wait-and-kmsg.
Confidence: low

Candidate: nothing-stock-init-rc-role-write-absence
Phase: Type-C / PD partner state
Status: closed - rules out init RC as the missing trigger
Hypothesis: Some `on property:` or `on boot` line in stock vendor init writes a typec/role/preferred_role/usb_role path that stage0 has been missing.
Stock evidence: 2026-05-01 silver no-hub oracle bundle. Across the live phone's `/vendor/etc/init/hw/init.qcom.usb.rc` (1901 lines), `init.qcom.rc` (960 lines), `init.target.rc` (275 lines), `init.qti.kernel.rc` (198 lines), `init.qti.kernel.target.rc`, plus the two seven-line HAL service RCs and `vendor/etc/init/init.nt_cit.rc`, no line writes to `/sys/class/typec/`, `/sys/class/usb_role/`, `/sys/bus/typec/`, `/sys/devices/platform/soc/a600000.ssusb/{mode,role,preferred_role,data_role,power_role}`, `/sys/class/power_supply/usb*/online`, or any DRP/DFP/UFP knob. The only `host`/`role` matches outside `/config/usb_gadget` are EUD enable/disable on `vendor.usb.eud=1|0` and unrelated comments. The two HAL RCs match the OTA-extracted hashes already in Sources, so the live phone is running unmodified vendor init.
Stage0 divergent state: Run 165 already isolated the direct PMIC/UCSI write as reset-inducing and run 168/178 already isolated the public class write as `ECOMM`-rejected. The HAL gate is met (run 177). This candidate's purpose is to formally close the "maybe an init RC trigger" angle so subsequent static work focuses on the binary HAL plus kernel UCSI/PMIC GLINK code, not on init policy.
Paths/functions: `/vendor/etc/init/hw/init.qcom.usb.rc`, `/vendor/etc/init/hw/init.qcom.rc`, `/vendor/etc/init/hw/init.target.rc`, `/vendor/etc/init/android.hardware.usb-service.qti.rc`, `/vendor/etc/init/android.hardware.usb.gadget-service.qti.rc`.
Payload delta: None. Do not synthesize new init RC role triggers as candidates. Future static work concentrates on `android.hardware.usb-service.qti` action sequences (LLP 0132 daemon trace oracle on Pink), upstream UCSI partner/PPM rejection paths in `drivers/usb/typec/ucsi/ucsi.c`, and kernel typec uevent emission preconditions.
Proof signal: Met by the silver oracle bundle: zero matches across all stock RCs.
Disproof signal: Would require finding any single `init`-driven write to a typec/role path in any stock vendor partition. None exists in the captured set.
Conflict set: none (this finding only narrows scope; it does not contradict any other candidate).
Confidence: high

Candidate: nothing-stock-hal-event-driven-role-trigger
Phase: Type-C / PD partner state
Status: open - leading hypothesis for the SET_UOR ECOMM rejection
Hypothesis: The stock Qualcomm USB HAL writes `data_role=host` only after observing a Type-C uevent from the kernel that signals the partner is requesting (or has accepted) a role change. Stage0 writes `data_role=host` unsolicited from init RC at boot, before any partner-initiated role event has reached the UCSI PPM. The PPM therefore returns `UCSI_ERROR_CC_COMMUNICATION_ERR` (kernel-mapped to `-ECOMM`) because the role-swap request has no matching partner-side state machine action.
Stock evidence: `Usb.cpp` (CodeLinaro `core-technologies.lnx.15.1.r15-rel`, hash `24a8c1beb337feed681bedd7b50ec43cb2e715a1c397b5d2b243d93e4d85cb2f`) handles Type-C uevents by reading `power_operation_mode`, adjusting gadget MaxPower/bmAttributes for USB PD, and switching the port back to DRP only when it observes a disconnected partner state outside an active role switch. The HAL is event-driven; the silver no-hub oracle confirms init has no uevent-substitute. Upstream `drivers/usb/typec/class.c` and `drivers/usb/typec/ucsi/ucsi.c` show that `ucsi_dr_swap` requires a partner and sends `UCSI_SET_UOR` with `UCSI_SET_UOR_ACCEPT_ROLE_SWAPS`; that flag asks the partner to *accept* a swap initiated by us, but the PPM still relies on cable-side CC state being in a swap-eligible window.
Stage0 divergent state: Run 177 had partner present, `supports_usb_power_delivery=yes`, `power_operation_mode=usb_power_delivery`, USB PD `pd0`, and role files `host [device]` plus `source [sink]`. Run 178 unbound the gadget and still got `ECOMM`. None of the runs deliberately wait for a Type-C uevent indicating partner-initiated role change; the writes happen on the operator's command timeline, not on kernel-event timing.
Paths/functions: `drivers/usb/typec/ucsi/ucsi.c::ucsi_dr_swap`, `ucsi_send_command`, `UCSI_SET_UOR`, `UCSI_ERROR_CC_COMMUNICATION_ERR`, `Usb.cpp::handleTypecEvent`, `/sys/class/typec/port0`, `vendor.usb.controller`.
Payload delta: Add a kmsg-grep watcher that listens for `typec port0:` uevent records (`add`, `change`, `connect`) and only writes `data_role=host` after the watcher matches one of those. If no such uevent is ever seen during the bounded watch, do not write the role; record the absence as the disproof signal. Build-only initial variant: keep the run read-only (no role write) but add the uevent watcher and capture matched lines into `/expose-metadata/aconfig/expose-clear-typec-uevent-watch.txt`. The role write only lands once the read-only variant has captured at least one uevent in the same boot.
Proof signal: A uevent-gated role write succeeds (no `ECOMM`) and `xhci-hcd.1.auto` plus a root hub appear after the gated write.
Disproof signal: No `typec port0:` uevent fires in the bounded watch even with the powered hub plus keyboard attached, meaning Stage0 never observes the kernel-side state-change that the stock HAL is reacting to. That would push the next investigation to the kernel UCSI partner-detect path or to a hub-attach-after-boot semi-attended capsule.
Conflict set: clear-typec-role-after-pmic-child (this is its event-timing variant), clear-eud-detach.
Confidence: medium

Candidate: nothing-host-pd-claim-vs-actual-dr-swap
Phase: Type-C / PD partner state
Status: open - explains why Mac advertises swap-capable but UCSI rejects with ECOMM
Hypothesis: The HAL's `canSwitchRoleHelper(portName)` advertisement is a one-way read of the partner's `supports_usb_power_delivery` attribute, which only reflects the partner having sent a USB PD identification message. Whether the partner *actually accepts* a `DR_SWAP` PD message at swap time is a separate, runtime CC-line negotiation that the HAL never validates before advertising `canChangeDataRole=true`. Macs (Apple silicon USB-C controllers) advertise full PD plus role-swap support during enumeration, so the HAL gate opens; but the Mac may still NACK the actual `DR_SWAP` message at swap time, which appears to the kernel as `UCSI_ERROR_CC_COMMUNICATION_ERR` because the PPM cannot complete the CC-line handshake. Windows-host PCs typically do not advertise PD support during enumeration, so the HAL gate stays closed and the framework never even attempts the swap.
Stock evidence: 2026-05-01 pink stock Android no-hub baseline on Windows bench DESKTOP-L4B2E3H (`roms-etc/nothing-pink-stock-android-usb-state/20260501T202851Z-pink-stock-android-usb-state-nohub`) shows `dumpsys usb` `can_change_data_role=false` and `can_change_power_role=false` with only the two natural role combinations `[source/host, sink/device]`. 2026-05-01 clear no-hub baseline on this Mac (`/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-typec-role-files/20260501T155822Z-clear-android-usb-baseline-nohub`) shows `can_change_data_role=true`, `can_change_power_role=true`, and all four role combinations. 2026-05-01 silver no-hub baseline on Linux build-machine (`/Users/ccheever/expose-build/oracle-bundles/silver-stock-nohub-20260501T201311Z`) shows the same `can_change_data_role=true`, `can_change_power_role=true`, all four role combinations as the Mac-attached Clear capture - which means the differential is "non-Windows host" (Mac and Linux both advertise PD), not "Mac specifically". Same phone family, same kernel build, same module set, same Qualcomm USB HAL binary across all three captures. The only differing variable is the partner. The HAL source confirms `canSwitchRoleHelper` reads only `/sys/class/typec/<port>-partner/supports_usb_power_delivery`, with no further validation against actual PD-message round-trips.
Stage0 divergent state: Stage0 already runs on Clear under Mac control cable with the HAL gate closed (Stage0 does not run the Qualcomm HAL). The kernel UCSI path still sends `UCSI_SET_UOR` and the firmware still rejects with `ECOMM`. The 188 read-only uevent-watch payload is the right next step to learn whether the Mac CC line state ever produces a partner-initiated role event that would let the swap succeed.
Paths/functions: `Usb.cpp::canSwitchRoleHelper`, `/sys/class/typec/port0-partner/supports_usb_power_delivery`, `drivers/usb/typec/ucsi/ucsi.c::ucsi_dr_swap`, `UCSI_ERROR_CC_COMMUNICATION_ERR`.
Payload delta: No standalone payload. This candidate names a topology variable, not a software fix. The cheapest physical experiment that should differentiate "partner advertises PD but won't swap" from "partner won't even try" is to put a powered downstream hub between the phone's USB-C port and any host. If a hub-mediated topology reaches `xhci-hcd.1.auto` plus root hubs without `ECOMM`, this candidate explains why the bare Mac control cable failed and the next stage0 work is to gate role writes on hub-attach uevents.
Proof signal: With phone -> powered hub -> Mac (or Windows or no upstream), the next stage0 role write succeeds and produces a real xHCI child plus host-visible USB devices. This is an attended physical run; the proof is recorded post-restore.
Disproof signal: With the same hub topology, the role write still fails with `ECOMM`, indicating the partner-PD-claim difference is necessary but not sufficient and other firmware-side state matters.
Conflict set: nothing-stock-hal-event-driven-role-trigger (related; this candidate names the static topology variable while the other names the dynamic event variable).
Confidence: medium-high

Candidate: nothing-ucsi-cc-comm-vs-partner-rejection-distinction
Phase: Type-C / PD partner state
Status: open - kernel-side disambiguation that confirms the topology candidates above
Hypothesis: The `errno=70` (`-ECOMM`) returned by run 168, 170, 171, and 178 is specifically `UCSI_ERROR_CC_COMMUNICATION_ERR` per upstream kernel error mapping, *not* `UCSI_ERROR_PARTNER_REJECTED_SWAP` (which would map to `-EIO`) or `UCSI_ERROR_SWAP_REJECTED` (also `-EIO`). The PPM is reporting it could not complete the CC PD message exchange at all - either no DR_Swap PD response from the partner, or a malformed response - rather than the partner explicitly refusing the swap at the protocol level. This sharpening matters because the next semi-attended test should look for partners that complete CC PD exchange, not partners that respond more permissively to swap requests. It is a kernel-level corollary to `nothing-host-pd-claim-vs-actual-dr-swap`.
Stock evidence: Upstream `drivers/usb/typec/ucsi/ucsi.c::ucsi_read_error` lines 78-127 (kernel cache `android-common-6.6-2025-07_r10`, commit `3637f4904cf55eb3e7eccb9d747d754a4e199740`): only `UCSI_ERROR_CC_COMMUNICATION_ERR` returns `-ECOMM`; `UCSI_ERROR_PARTNER_REJECTED_SWAP`, `UCSI_ERROR_SWAP_REJECTED`, `UCSI_ERROR_PPM_POLICY_CONFLICT`, `UCSI_ERROR_HARD_RESET`, `UCSI_ERROR_OVERCURRENT`, and `UCSI_ERROR_UNDEFINED` `break` and fall through to `return -EIO`. `UCSI_ERROR_INCOMPATIBLE_PARTNER` returns `-EOPNOTSUPP`. `UCSI_ERROR_DEAD_BATTERY` returns `-EPERM`. `UCSI_ERROR_INVALID_*` returns `-EINVAL`. The stage0 build uses `CONFIG_TYPEC_UCSI=y`, so this exact code path is in the stage0 kernel image. `UCSI_ERROR_CC_COMMUNICATION_ERR` is `BIT(4)` from `drivers/usb/typec/ucsi/ucsi.h` line 165.
Stage0 divergent state: All published `errno=70` runs are kernel-mapped from the same single error bit. Run 170 and 171 captured immediate post-write kmsg and did *not* contain `Partner rejected swap`, `Swap rejected`, `PPM Policy conflict`, `Hard reset occurred`, or `Overcurrent condition` warning lines - those would be present from the same `ucsi_read_error` path if the PPM had reported a different error. Their absence is itself evidence the error is the CC PHY exchange one, not a partner-protocol rejection.
Paths/functions: `drivers/usb/typec/ucsi/ucsi.c::ucsi_read_error`, `drivers/usb/typec/ucsi/ucsi.h::UCSI_ERROR_CC_COMMUNICATION_ERR`, `drivers/usb/typec/ucsi/ucsi.h::UCSI_ERROR_PARTNER_REJECTED_SWAP`, `drivers/usb/typec/ucsi/ucsi.h::UCSI_ERROR_SWAP_REJECTED`.
Payload delta: No new payload; the existing 188 read-only RC plus a future hub-attached capsule already covers the next physical experiment. The contribution is interpretive: when the next semi-attended run runs, parse the error code precisely. If it returns `-ECOMM` (errno 70), the failure is still PHY-level. If it returns `-EIO` (errno 5), the partner exchanged messages but said no - which is a different problem.
Proof signal: A future run returns a non-`-ECOMM` error after physical topology change, confirming the CC PHY exchange completed and the failure category moved to partner-protocol or PPM-policy.
Disproof signal: All future runs continue to return `-ECOMM` regardless of partner topology. That would point at FSA4480 mux state or eUSB2 repeater PHY state, since the CC PHY layer would not be talking to any partner at all.
Conflict set: nothing-host-pd-claim-vs-actual-dr-swap (this candidate is its kernel-side corollary), nothing-stock-hal-event-driven-role-trigger.
Confidence: high
