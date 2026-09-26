# Standalone rebuild

Extract `ExposureSansOriginal-08.zip`, then run these commands from its
`ExposureSansOriginal-08` directory. Python 3.9.6 and the package versions in
`toolchain.json` produced the distributed binaries.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-rebuild.txt
.venv/bin/python build-source/source_checks.py
.venv/bin/python build-source/build.py --source sources --out rebuilt
```

The compiler reads the four UFOs and two designspaces in `sources/`. It
builds eight static TTF/OTF/WOFF2 styles and two variable TTF/WOFF2 files, and
copies the MIT license and editable source tree into `rebuilt/`. It never
redraws the masters from the derivation script. The checked-in portable
rebuild test compares all 28 binaries byte for byte.

The full validation and Expose rasterizer proof commands require the Expose
repository. Their complete reports and proof images are included in this
archive. `derive_from_07.py` and `revision_checks.py` also require the preserved
07 source directory (and `derive_from_07.py` the preserved 06 one for the footed
l); they document/audit provenance and are not compiler
dependencies. The usual rebuild needs no earlier font or third-party font
outlines.
