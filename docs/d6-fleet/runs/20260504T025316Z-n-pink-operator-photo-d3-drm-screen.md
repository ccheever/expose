# 20260504T025316Z N-PINK Operator Photo D3 DRM Screen

Lane: `N-PINK`
Attention: attended observation
Status: positive display evidence / not D6 shell

## Observation

The operator supplied a chat photo of the N-PINK built-in panel after an
attended attempt. The visible screen shows color bars and text consistent with
the older D3 DRM/KMS smoke path:

```text
EXPOSE D3 DRM
CARD0 KMS SMOKE
3- - 69260- - -
```

The operator also reported that the screen returned to black after the photo.

## Interpretation

This is useful proof that the Pink panel can still light and that the KMS smoke
path reached `card0` with RM69260-looking panel text. It does not prove the
current staged volatile D6 keyboard shell candidate:

```text
label=n-pink-current-keyboard-shell-volatile-002
expected_screen=EXPOSE D6 SHELL
expected_keyboard_sequence=STATUS; MARK PINKD6; READMARK; DONE
```

Until a Windows drill directory/export, review result, or a fresh attended run
shows `EXPOSE D6 SHELL` plus visible keyboard input, N-PINK remains blocked on
the operator-attended keyboard-shell gate.

## Follow-Up

- Preserve any Windows drill artifacts for the attempt if they exist.
- If continuing the `-002` capsule, treat `EXPOSE D3 DRM` as wrong-banner
  evidence, not a pass.
- Keep the next valid attended proof target as `EXPOSE D6 SHELL` with visible
  `STATUS`, `MARK PINKD6`, `READMARK`, and `DONE` input.
