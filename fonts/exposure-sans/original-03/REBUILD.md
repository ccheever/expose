# Rebuild the font

In the repository, use the commands in [README.md](README.md). The released
ZIP also includes the compiler in `build-source/`; the four UFOs in `sources/`
are its only outline inputs.

From the extracted `ExposureSansOriginal-03` directory:

```sh
python3 -m venv .font-env
.font-env/bin/pip install -r build-source/requirements.txt
.font-env/bin/python build-source/source_checks.py
.font-env/bin/python build-source/build.py --source sources --out rebuilt
```

`toolchain.json` records the versions used for the delivered binaries.
Reproduction in that toolchain is checked byte for byte. A different version
of the font compiler or autohinter may produce different bytes.

Open the UFOs or designspaces in a UFO-capable font editor to change drawings,
anchors or spacing. Keep point and component ordering compatible within each
Regular/Bold pair. The compiler does not rewrite the sources. `--quick` skips
OTF exports and static TrueType hinting during iteration.

The complete validation and product-proof workflow uses the Expose repository,
including its Rust compositor, font harness, `scripts/fonts/exciting` helpers
and preserved Original 02 / V2 references. The ZIP includes those resulting
proofs and reports; the font compiler itself needs no reference typeface.

The source license is MIT. The isolated V2 comparison WOFF2 in
`comparisons/reference/` carries its own Inter OFL notice and is never a
compiler input.
