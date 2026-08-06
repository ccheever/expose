#!/usr/bin/env python3
"""Build the Core 100 preview page.

Binds every silhouette's (data-role, data-hue) pair to the shared paint kit and
emits a self-contained HTML page. This is the first view of the set with the
material actually applied — the review contact sheet uses flat colours.

@ref LLP 0095#the-material-system — the model authored geometry and role tags;
     every paint below comes from the kit, never from the glyph.
"""
import json, re, sys, html
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SIL  = ROOT / "assets/emoji/silhouettes"
MAN  = ROOT / "assets/emoji/manifest/emoji_manifest.json"

# Five-stop ramps, one per hue family. Saturation is non-decreasing from the
# light end to the dark end — the hard rule from LLP 0095. The yellow ramp is
# the one tuned in paint-kit-v1.svg; the rest extend it to the other families.
RAMPS = {
 "yellow":    ["FFE896","FFD65A","FCBC2F","F09E17","DD800B"],
 "amber":     ["FFDFA0","FFC461","F2A22B","DB8210","BC6708"],
 "orange":    ["FFC79A","FFA26A","F57B36","DB5C18","BA4610"],
 "red":       ["FF9AA2","FF6B7A","F5455C","D81E3C","B00D2C"],
 "pink":      ["FFC2DA","FF93BE","F5619B","D93A79","B62260"],
 "brown":     ["C29070","A8734F","8A5A32","6E4525","55341A"],
 # Hands default to YELLOW, not to a skin tone. Apple's unmodified hands are the
 # same yellow as its faces; peach and brown are what the Fitzpatrick modifiers
 # produce, not the base. Binding this role to a peach ramp by default was a
 # conflation between "the region tone modifiers remap" (which this is) and "the
 # colour it renders as unmodified" (which is yellow). @ref LLP 0095#hard-rules
 "skin":      ["FFE896","FFD65A","FCBC2F","F09E17","DD800B"],
 "green":     ["BDECB0","88D879","4FB84A","2E9636","1C7529"],
 "teal":      ["A9EDE4","6FD5C8","32B3A6","1B9187","0F7168"],
 "blue":      ["AEDBFF","74B9FF","3B8FF0","1E6BD1","1150A8"],
 "indigo":    ["BFC2F5","9095E8","5F63CE","4243A8","2E2E85"],
 "violet":    ["DCC0F5","BE93E8","9A5FD1","7B3EAF","5C2A88"],
 "white":     ["FFFFFF","FBF7F0","F0E9DC","DDD3C2","C4B8A4"],
 "black":     ["4E3828","3A2A1D","2A1D14","1C130D","120B07"],
 "warm-grey": ["D8CFC2","B8AC9B","948877","6E6353","4C4335"],
 "cool-grey": ["D3DBE0","AEBAC2","8593A0","62707C","46525C"],
}

# The five Fitzpatrick tones. A glyph never authors these — the build substitutes
# one for the `skin` ramp when a tone modifier is present on the sequence.
TONE_RAMPS = {
 "1F3FB": ["FFE0C4","F7CBA6","E8AE84","CE8D62","AE6C46"],
 "1F3FC": ["F5D2A8","E8B683","D69A63","B87C48","96602F"],
 "1F3FD": ["DDA97A","C68A58","AE7042","8E5730","70421F"],
 "1F3FE": ["A9713F","8E5A2E","754622","5A3418","422410"],
 "1F3FF": ["70472A","573620","412714","2E1B0E","1E1108"],
}

# Roles with a dedicated kit paint. Everything else takes its hue's ramp.
KIT_ROLE = {"ink":"k-ink", "cavity":"k-mouth", "teeth":"k-teeth", "tongue":"k-tongue", "glass":"k-tear"}
FLAT_ROLES = {"flat"}          # deliberately unlit — LLP 0095
STOPS = (0, 0.30, 0.60, 0.84, 1)


def defs():
    """The paint kit: shared light, plus one radial ramp per hue family."""
    out = []
    for hue, ramp in RAMPS.items():
        stops = "".join('<stop offset="%s" stop-color="#%s"/>' % (o, c)
                        for o, c in zip(STOPS, ramp))
        out.append('<radialGradient id="h-%s" cx="0.36" cy="0.27" r="0.83">%s</radialGradient>' % (hue, stops))
        # Per-hue occlusion: rim darkening in the hue's own deep tone, not black.
        out.append('<radialGradient id="o-%s" cx="0.44" cy="0.40" r="0.64">'
                   '<stop offset="0.66" stop-color="#%s" stop-opacity="0"/>'
                   '<stop offset="0.90" stop-color="#%s" stop-opacity="0.18"/>'
                   '<stop offset="1" stop-color="#%s" stop-opacity="0.45"/></radialGradient>'
                   % (hue, ramp[4], ramp[4], ramp[4]))
    out += [
      '<radialGradient id="k-bounce" cx="0.50" cy="0.99" r="0.58">'
      '<stop offset="0" stop-color="#FFF0BE" stop-opacity="0.55"/>'
      '<stop offset="0.45" stop-color="#FFD976" stop-opacity="0.14"/>'
      '<stop offset="1" stop-color="#FFD976" stop-opacity="0"/></radialGradient>',
      '<radialGradient id="k-gloss">'
      '<stop offset="0" stop-color="#FFF" stop-opacity="0.46"/>'
      '<stop offset="0.40" stop-color="#FFF" stop-opacity="0.17"/>'
      '<stop offset="0.78" stop-color="#FFF" stop-opacity="0.03"/>'
      '<stop offset="1" stop-color="#FFF" stop-opacity="0"/></radialGradient>',
      '<linearGradient id="k-ink" gradientUnits="userSpaceOnUse" x1="0" y1="38" x2="0" y2="96">'
      '<stop offset="0" stop-color="#4E3828"/><stop offset="1" stop-color="#221610"/></linearGradient>',
      '<linearGradient id="k-mouth" gradientUnits="userSpaceOnUse" x1="0" y1="68" x2="0" y2="110">'
      '<stop offset="0" stop-color="#4E1417"/><stop offset="1" stop-color="#822F2B"/></linearGradient>',
      '<linearGradient id="k-teeth" gradientUnits="userSpaceOnUse" x1="0" y1="64" x2="0" y2="88">'
      '<stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#E7D6C4"/></linearGradient>',
      '<radialGradient id="k-tongue" gradientUnits="userSpaceOnUse" cx="58" cy="96" r="34">'
      '<stop offset="0" stop-color="#F0808A"/><stop offset="0.5" stop-color="#DC5364"/>'
      '<stop offset="1" stop-color="#B8324A"/></radialGradient>',
      '<linearGradient id="k-tear" x1="0.15" y1="0" x2="0.8" y2="1">'
      '<stop offset="0" stop-color="#B6ECFB"/><stop offset="0.5" stop-color="#5FC0EA"/>'
      '<stop offset="1" stop-color="#2A8FD2"/></linearGradient>',
      '<clipPath id="k-head"><circle cx="64" cy="64" r="60"/></clipPath>',
    ]
    return "<defs>%s</defs>" % "".join(out)


ATTR = re.compile(r'data-(role|hue|fill-rule)="([a-z-]+)"')
BIG_CIRCLE = re.compile(r'<circle[^>]*\br="6[0-9](\.\d+)?"')


def paint(el, lit):
    """Rewrite one element's data-role/data-hue into an actual fill."""
    a = dict(ATTR.findall(el))
    role, hue = a.get("role", "base"), a.get("hue", "yellow")
    ramp = RAMPS.get(hue, RAMPS["yellow"])
    if not lit:
        fill = "#" + ramp[2]
    elif role in FLAT_ROLES:
        fill = "#" + ramp[2]
    elif role in KIT_ROLE and hue not in ("white",):
        fill = "url(#%s)" % KIT_ROLE[role]
    else:
        fill = "url(#h-%s)" % hue
    el = re.sub(r'\s*data-(role|hue)="[a-z-]+"', "", el)
    el = el.replace('data-fill-rule="evenodd"', 'fill-rule="evenodd"')
    el = re.sub(r'\s*data-fill-rule="[a-z]+"', "", el)
    if 'data-expand="stroke"' in el:
        el = el.replace('data-expand="stroke"', 'fill="none"')
        el = re.sub(r'(<\w+)', r'\1 stroke="%s"' % fill, el, count=1)
    else:
        el = re.sub(r'(<\w+)', r'\1 fill="%s"' % fill, el, count=1)
    # A full-size base circle is the head: give it the kit's bounce, rim and sheen.
    if lit and role in ("base", "base-alt") and BIG_CIRCLE.search(el):
        el += ('<circle cx="64" cy="64" r="60" fill="url(#k-bounce)"/>'
               '<circle cx="64" cy="64" r="60" fill="url(#o-%s)"/>'
               '<g clip-path="url(#k-head)"><ellipse cx="46" cy="35" rx="31" ry="20" '
               'transform="rotate(-20 46 35)" fill="url(#k-gloss)"/></g>' % hue)
    return el


def load_kit(kitdir=SIL):
    """Extract every top-level <g id="..."> body, tracking depth so nested
    groups (heart eyes, the skull) do not terminate the match early."""
    src = (kitdir / "face-kit.svg").read_text()
    kit, tag = {}, re.compile(r'<(/?)g\b[^>]*?(/?)>')
    for start in re.finditer(r'<g\b[^>]*?\bid="([^"]+)"[^>]*?>', src):
        name, depth, pos = start.group(1), 1, start.end()
        for m in tag.finditer(src, start.end()):
            if m.group(2) == "/":      # self-closing <g …/>
                continue
            depth += -1 if m.group(1) else 1
            if depth == 0:
                kit[name] = src[pos:m.start()]
                break
    return kit


def body(svg_src, kit, lit):
    """Inline <use> refs, then paint every element."""
    inner = re.search(r"<svg[^>]*>(.*)</svg>", svg_src, re.S).group(1)
    inner = re.sub(r'<!--.*?-->', '', inner, flags=re.S)
    def expand(m):
        el = m.group(0)
        ref = re.search(r'href="[^"#]*#([^"]+)"', el)
        frag = kit.get(ref.group(1), "") if ref else ""
        # A <use> may carry a transform; keep it by wrapping the expanded body.
        tf = re.search(r'transform="([^"]+)"', el)
        return '<g transform="%s">%s</g>' % (tf.group(1), frag) if tf else frag
    for _ in range(5):
        if "<use" not in inner:
            break
        inner = re.sub(r'<use\b[^>]*/>', expand, inner)
    return re.sub(r'<(circle|ellipse|rect|path|polygon)\b[^>]*/>',
                  lambda m: paint(m.group(0), lit), inner)


def find(d, rec):
    """Glyph filenames differ per producer: emoji_1f602.svg vs 1f602.svg vs
    2764-fe0f.svg. Try each convention."""
    cp = rec["unicode_sequence"].lower().replace(" ", "_")
    for name in (rec["id"], cp, cp.replace("_", "-")):
        f = d / (name + ".svg")
        if f.exists():
            return f
    return None


def main(srcdir=SIL):
    recs = {r["id"]: r for r in json.load(open(MAN))["records"]}
    core = sorted([r for r in recs.values() if r.get("priority_tier") == "core-100"],
                  key=lambda r: r.get("priority_rank") or 0)
    kit = load_kit(srcdir)
    glyphs = []
    for r in core:
        f = find(srcdir, r)
        if f is None:
            print("missing", r["id"], file=sys.stderr); continue
        src = f.read_text()
        glyphs.append({
            "id": r["id"], "rank": r.get("priority_rank"), "name": r["short_name"],
            "cp": r["unicode_sequence"], "char": r["emoji"],
            "brief": r.get("semantic_brief", ""), "group": r["group"],
            "composed": "<use" in src,
            "lit": body(src, kit, True), "flat": body(src, kit, False),
        })
    print("built %d glyphs, %d primitives in kit" % (len(glyphs), len(kit)), file=sys.stderr)
    return glyphs, defs()


if __name__ == "__main__":
    g, d = main()
    json.dump({"glyphs": g, "defs": d}, open(sys.argv[1], "w"))
