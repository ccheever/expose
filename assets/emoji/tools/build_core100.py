#!/usr/bin/env python3
"""
Build the Core 100 silhouettes.

@ref LLP 0095#the-face-kit - a face glyph is a declarative composition over the
shared feature library, not a drawing. The table below IS the set of faces: each
one is a head plus a handful of <use> references and at most one transform.

Non-face glyphs (hands, symbols, hearts) have no shared skeleton, so they follow
assets/emoji/prompts/silhouette-v1.md directly and carry their geometry inline.

Writes  assets/emoji/silhouettes/emoji_*.svg  and  index.json.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from silhouette_kit import EMOJI_DIR, SIL_DIR  # noqa: E402

MANIFEST = os.path.join(EMOJI_DIR, "manifest", "emoji_manifest.json")
OVERRIDES = os.path.join(EMOJI_DIR, "manifest", "semantic_brief_overrides.json")

# --- shared per-glyph transforms -------------------------------------------
# A face that carries an overlay outside the head circle must shrink, because
# 4..124 is the whole budget. These are the only scales used, so the set keeps
# just three head sizes rather than a hundred.
T_HAND = "translate(9,12) scale(0.86)"      # face-hand glyphs
T_HAND_HI = "translate(9,10) scale(0.86)"   # face-hand, hand rides lower
T_HALO = "translate(9.6,18.6) scale(0.85)"  # halo above
T_HORN = "translate(6.4,12.4) scale(0.9)"   # horns above
T_HEARTS = "translate(6,17) scale(0.86)"    # hearts orbiting
T_WIDE = "translate(14,2) scale(0.78)"      # hands at both sides
T_SHAKE = "translate(11.5,11.5) scale(0.82)"
T_STEAM = "translate(7.7,6) scale(0.88)"
T_CAT_EYE = "translate(0,11)"               # human eye set on the cat head

F = "face"   # inside the head transform
V = "free"   # glyph space


def g(*parts, tf=None, notes=""):
    return dict(parts=list(parts), tf=tf, notes=notes)


# (primitive, layer, own-transform)
GLYPHS = {

    # ---- 1..10 -------------------------------------------------------------
    "emoji_1f602": g(("head", F, None), ("eyes-arc-up-big", F, None),
                     ("mouth-open-laugh", F, None), ("tears-joy", F, None),
                     notes="Squeezed-shut arcs plus the full laugh cavity. The two "
                           "tears are the whole read at 16px."),
    "emoji_1f60d": g(("head", F, None), ("eyes-heart", F, None),
                     ("mouth-open-grin", F, None),
                     notes="Hearts replace the eye set entirely; mouth is the plain "
                           "toothed grin so the eyes carry all the meaning."),
    "emoji_1f970": g(("head", F, None), ("eyes-arc-up", F, None),
                     ("mouth-smile", F, None), ("blush", F, None),
                     ("hearts-float", V, None), tf=T_HEARTS,
                     notes="Head at 0.86 to clear three orbiting hearts. Blush "
                           "separates it from plain 1F60A."),
    "emoji_1f923": g(("head", F, None), ("eyes-arc-up-big", F, None),
                     ("mouth-open-laugh", F, None), ("tears-joy", F, None),
                     tf="rotate(-22 64 64)",
                     notes="Identical construction to 1F602, rotated. The tilt is "
                           "the only difference and it is exactly the difference "
                           "the brief asks for."),
    "emoji_1f62d": g(("head", F, None), ("brows-worried", F, None),
                     ("eyes-arc-up-big", F, None), ("mouth-open-weary", F, None),
                     ("tears-stream", F, None),
                     notes="Gushing streams rather than beads. Same eye set as "
                           "1F602 - the mouth and the tears do the separating."),
    "emoji_1f644": g(("head", F, None), ("eyes-roll", F, None),
                     ("mouth-flat", F, None),
                     notes="Pupils shoved to the top of the sclera; flat mouth "
                           "keeps it dismissive rather than distressed."),
    "emoji_1f605": g(("head", F, None), ("eyes-open", F, None),
                     ("mouth-open-grin", F, None), ("sweat-drop", V, None),
                     notes="1F600 plus one bead. Nervous relief, not heat - so no "
                           "brow change and no second drop."),
    "emoji_1f914": g(("head", F, None), ("brows-raised-one", F, None),
                     ("eyes-side", F, None), ("mouth-diagonal", F, None),
                     ("hand-chin", V, None), tf=T_HAND_HI,
                     notes="Side glance plus one raised brow; the chin hand is what "
                           "separates it from 1F928."),
    "emoji_1f622": g(("head", F, None), ("brows-worried", F, None),
                     ("eyes-open", F, None), ("mouth-frown-small", F, None),
                     ("tear-single", F, None),
                     notes="One tear, one small frown. Deliberately much quieter "
                           "than 1F62D."),
    "emoji_1f642": g(("head", F, None), ("eyes-open-small", F, None),
                     ("mouth-smile-small", F, None),
                     notes="The smallest eye and mouth in the set. Restraint is the "
                           "meaning."),

    # ---- 11..20 ------------------------------------------------------------
    "emoji_1f97a": g(("head", F, None), ("brows-worried", F, None),
                     ("eyes-pleading", F, None), ("mouth-frown-small", F, None),
                     notes="Oversized sclera and pupil sitting low; steep worried "
                           "brows. No tears - that is 1F979."),
    "emoji_1f62c": g(("head", F, None), ("eyes-open", F, None),
                     ("mouth-teeth-clench", F, None),
                     notes="The clench is a full-width two-row teeth block. Reads "
                           "as cringe, not as a grin, because it is rectangular."),
    "emoji_1f604": g(("head", F, None), ("eyes-arc-up", F, None),
                     ("mouth-open-grin", F, None),
                     notes="Same mouth as 1F600/1F603; smiling-eye arcs are the "
                           "difference, which is the Unicode distinction."),
    "emoji_1f603": g(("head", F, None), ("eyes-open-big", F, None),
                     ("mouth-open-grin", F, None), notes="Eye size is the only variable."),
    "emoji_1f601": g(("head", F, None), ("eyes-arc-up", F, None),
                     ("mouth-teeth-beam", F, None),
                     notes="Upper AND lower teeth with a dark gap - the beaming "
                           "grin, distinct from the single-row 1F604."),
    "emoji_1f60a": g(("head", F, None), ("eyes-arc-up", F, None),
                     ("mouth-smile", F, None), ("blush", F, None),
                     notes="Closed mouth plus blush; the warm one."),
    "emoji_1f619": g(("head", F, None), ("eyes-arc-up", F, None),
                     ("mouth-kiss", F, None), notes="Kiss pucker with smiling eyes."),
    "emoji_1f638": g(("head-cat", F, None), ("eyes-arc-up", F, T_CAT_EYE),
                     ("cat-nose", F, None), ("mouth-cat-open", F, None),
                     notes="Human eye set reused on the cat head via one translate. "
                           "Ears and muzzle are the only cat-specific geometry."),
    "emoji_1f63b": g(("head-cat", F, None), ("eyes-heart", F, T_CAT_EYE),
                     ("cat-nose", F, None), ("mouth-cat-open", F, None),
                     notes="The human heart-eye primitive dropped onto the cat head. "
                           "Nothing cat-specific was redrawn for it."),
    "emoji_1f61a": g(("head", F, None), ("eyes-lid-down", F, None),
                     ("mouth-kiss", F, None), ("blush", F, None),
                     notes="Lowered lids rather than happy arcs - separates it from "
                           "1F619."),
    "emoji_1f929": g(("head", F, None), ("eyes-star", F, None),
                     ("mouth-open-grin-tongue", F, None),
                     notes="Stars plus the tongue-showing grin: maximum energy."),

    # ---- 21..30 ------------------------------------------------------------
    "emoji_1fae2": g(("head", F, None), ("brows-raised", F, None),
                     ("eyes-wide", F, None), ("hand-over-mouth", V, None),
                     tf=T_HAND,
                     notes="Wide sclera and raised brows under the same hand 1F92D "
                           "uses; the eyes carry the startle."),
    "emoji_1f600": g(("head", F, None), ("eyes-open", F, None),
                     ("mouth-open-grin", F, None), notes="The base grin."),
    "emoji_1f606": g(("head", F, None), ("eyes-arc-up-big", F, None),
                     ("mouth-open-laugh", F, None),
                     notes="1F602 without the tears. Deep arcs and no teeth band."),
    "emoji_1f607": g(("head", F, None), ("eyes-open", F, None),
                     ("mouth-smile", F, None), ("halo", V, None), tf=T_HALO,
                     notes="Head drops to 0.85 so the ring clears the safe inset."),
    "emoji_263a_fe0f": g(("head", F, None), ("eyes-lid-down", F, None),
                         ("mouth-smile-small", F, None), ("blush", F, None),
                         notes="Contented rather than delighted - lowered lids and "
                               "the smallest smile. Its nearest neighbour is 1F60A "
                               "and the separation is thin."),
    "emoji_1f972": g(("head", F, None), ("eyes-arc-up", F, None),
                     ("mouth-smile", F, None), ("tear-single", F, None),
                     notes="A smiling face wearing 1F622's tear. Composition makes "
                           "the 'happy but crying' reading structural."),
    "emoji_1f917": g(("head", F, None), ("eyes-arc-up", F, None),
                     ("mouth-open-grin", F, None), ("hands-open", V, None),
                     tf=T_WIDE,
                     notes="Head at 0.78 so both hands sit outside the circle."),
    "emoji_1f63f": g(("head-cat", F, None), ("eyes-lid-down", F, T_CAT_EYE),
                     ("cat-nose", F, None), ("mouth-cat-frown", F, None),
                     ("tear-single", F, "translate(-2,16)"),
                     notes="Cat construction plus the human tear primitive."),
    "emoji_1f608": g(("head-violet", F, None), ("brows-angry", F, None),
                     ("eyes-open", F, None), ("mouth-smile-wide", F, None),
                     ("horns", V, None), tf=T_HORN,
                     notes="Violet head, angry brows, but a wide smile - mischief "
                           "rather than rage. 1F47F is the same rig with a frown."),
    "emoji_1f643": g(("head", F, None), ("eyes-open", F, None),
                     ("mouth-smile", F, None), tf="rotate(180 64 64)",
                     notes="The plain smile, inverted. The inversion is the joke, so "
                           "no other change."),

    # ---- 31..40 ------------------------------------------------------------
    "emoji_1fae0": g(("head-melt", F, None), ("eyes-melt", F, None),
                     ("mouth-melt", F, None),
                     notes="The only glyph with its own head silhouette and its own "
                           "eye and mouth. Nothing else in the set melts."),
    "emoji_1f609": g(("head", F, None), ("eyes-wink", F, None),
                     ("mouth-smile", F, None), notes="One eye closed."),
    "emoji_1f618": g(("head", F, None), ("eyes-wink", F, None),
                     ("mouth-kiss", F, None), ("heart-kiss", V, None),
                     notes="Wink plus pucker plus one heart leaving the mouth."),
    "emoji_1f617": g(("head", F, None), ("eyes-open", F, None),
                     ("mouth-kiss", F, None),
                     notes="Plain open eyes; the neutral member of the kiss family."),
    "emoji_1f63a": g(("head-cat", F, None), ("eyes-open", F, T_CAT_EYE),
                     ("cat-nose", F, None), ("mouth-cat-open", F, None),
                     notes="Cat with open eyes; 1F638 is the same with arcs."),
    "emoji_1f92d": g(("head", F, None), ("eyes-arc-up", F, None),
                     ("hand-over-mouth", V, None), tf=T_HAND,
                     notes="Smiling arcs behind the hand: a stifled laugh."),
    "emoji_1fae3": g(("head", F, None), ("eyes-wide", F, None),
                     ("hand-peek", V, None), tf=T_HAND,
                     notes="The hand runs diagonally so one eye clears its top edge."),
    "emoji_1f92b": g(("head", F, None), ("eyes-open", F, None),
                     ("hand-shush", V, None), tf=T_HAND_HI,
                     notes="Vertical finger over the lips. Weakest flat-colour read "
                           "in the set - the finger is yellow on yellow and only the "
                           "fist breaks the silhouette."),
    "emoji_1fae1": g(("head", F, None), ("eyes-open", F, None),
                     ("mouth-smile-small", F, None), ("hand-salute", V, None),
                     tf=T_HAND, notes="Flat hand at the brow, forearm exiting right."),
    "emoji_1f615": g(("head", F, None), ("eyes-open", F, None),
                     ("mouth-wavy", F, None),
                     notes="Wavy mouth, no brows. 1FAE4 gets the straight diagonal "
                           "instead so the pair stays distinguishable."),

    # ---- 41..50 ------------------------------------------------------------
    "emoji_1fae4": g(("head", F, None), ("brows-neutral", F, None),
                     ("eyes-open", F, None), ("mouth-diagonal", F, None),
                     notes="A single straight diagonal - the point of this codepoint."),
    "emoji_1f61f": g(("head", F, None), ("brows-worried", F, None),
                     ("eyes-open", F, None), ("mouth-frown-small", F, None),
                     notes="Worried brows are the whole difference from 1F641."),
    "emoji_1f641": g(("head", F, None), ("eyes-open-small", F, None),
                     ("mouth-frown-small", F, None),
                     notes="Mirror of 1F642 - small eyes, small frown, no brows."),
    "emoji_2639_fe0f": g(("head", F, None), ("eyes-open", F, None),
                         ("mouth-frown", F, None),
                         notes="Full-width frown; the loud version of 1F641."),
    "emoji_1f62e": g(("head", F, None), ("eyes-open", F, None),
                     ("mouth-open-o", F, None), notes="Round O, neutral brows."),
    "emoji_1f62f": g(("head", F, None), ("brows-raised", F, None),
                     ("eyes-open", F, None), ("mouth-open-o-small", F, None),
                     notes="Smaller O and raised brows: hushed, not shouting."),
    "emoji_1f632": g(("head", F, None), ("eyes-wide", F, None),
                     ("mouth-open-tall", F, None),
                     notes="Sclera showing plus a tall cavity."),
    "emoji_1f633": g(("head", F, None), ("brows-raised", F, None),
                     ("eyes-wide", F, None), ("mouth-frown-small", F, None),
                     ("blush", F, None),
                     notes="Blush is what makes this embarrassment and not anger."),
    "emoji_1faea": g(("head-distort", F, None), ("eyes-uneven", F, None),
                     ("mouth-wavy", F, None, ),
                     notes="Out-of-round head, mismatched eyes. The asymmetry is the "
                           "codepoint."),
    "emoji_1f979": g(("head", F, None), ("brows-worried", F, None),
                     ("eyes-pleading", F, None), ("tears-welling", F, None),
                     ("mouth-flat-short", F, None),
                     notes="1F97A plus tears pooling in the lower lids and a held "
                           "flat mouth - restraint, not release."),

    # ---- 51..60 ------------------------------------------------------------
    "emoji_1f626": g(("head", F, None), ("brows-worried", F, None),
                     ("eyes-open", F, None), ("mouth-open-frown", F, None),
                     notes="Narrow-at-top open mouth."),
    "emoji_1f627": g(("head", F, None), ("brows-worried", F, None),
                     ("eyes-wide", F, None), ("mouth-open-frown", F, None),
                     notes="1F626 with sclera showing - one step more alarmed."),
    "emoji_1f628": g(("head", F, None), ("brows-worried", F, None),
                     ("eyes-wide", F, None), ("mouth-scream", F, None),
                     notes="The long throat, borrowed from 1F631 without its hands. "
                           "1F627's pear-shaped mouth was too close to read apart at "
                           "16px, so fearful took the taller cavity."),
    "emoji_1f630": g(("head", F, None), ("brows-worried", F, None),
                     ("eyes-wide", F, None), ("mouth-open-frown", F, None),
                     ("sweat-drop", V, None),
                     notes="1F627 plus the bead. Anxiety is the sweat."),
    "emoji_1f625": g(("head", F, None), ("brows-worried", F, None),
                     ("eyes-lid-down", F, None), ("mouth-frown-small", F, None),
                     ("sweat-drop-left", V, None),
                     notes="Closed lids: the relief half of the brief."),
    "emoji_1f631": g(("head", F, None), ("eyes-wide", F, None),
                     ("mouth-scream", F, None), ("hands-cheeks", V, None),
                     tf=T_WIDE,
                     notes="Hands clamped to the cheeks, long throat. Uses a narrower "
                           "hand pair than 1F917 so the eyes stay clear."),
    "emoji_1f616": g(("head", F, None), ("eyes-scrunch", F, None),
                     ("mouth-wavy", F, None),
                     notes="Chevron eyes; 1F623 keeps the arcs so the two do not "
                           "collide."),
    "emoji_1f623": g(("head", F, None), ("brows-worried", F, None),
                     ("eyes-arc-up-big", F, None), ("mouth-frown-small", F, None),
                     notes="Squeezed shut and enduring it."),
    "emoji_1f61e": g(("head", F, None), ("brows-worried", F, None),
                     ("eyes-lid-down", F, None), ("mouth-frown-small", F, None),
                     notes="Same rig as 1F625 without the bead."),
    "emoji_1f613": g(("head", F, None), ("brows-worried", F, None),
                     ("eyes-lid-down", F, None), ("mouth-flat-short", F, None),
                     ("sweat-run", V, None),
                     notes="A running bead rather than a flying one, and a flat "
                           "mouth: downcast, not anxious."),

    # ---- 61..70 ------------------------------------------------------------
    "emoji_1f629": g(("head", F, None), ("brows-worried", F, None),
                     ("eyes-arc-up-big", F, None), ("mouth-open-weary", F, None),
                     notes="Wailing oval with tongue."),
    "emoji_1f62b": g(("head", F, None), ("brows-worried", F, None),
                     ("eyes-scrunch", F, None), ("mouth-teeth-clench", F, None),
                     notes="Chevron eyes and a strained teeth block - separates it "
                           "from 1F629, which every set struggles with."),
    "emoji_1f971": g(("head", F, None), ("brows-neutral", F, None),
                     ("eyes-lid-down", F, None), ("mouth-yawn", F, None),
                     notes="Tall throat with the tongue low in it."),
    "emoji_1f910": g(("head", F, None), ("eyes-open", F, None),
                     ("mouth-zipper", F, None),
                     notes="The only metal-role primitive on a face."),
    "emoji_1f928": g(("head", F, None), ("brows-raised-one", F, None),
                     ("eyes-side", F, None), ("mouth-flat", F, None),
                     notes="1F914 without the hand and with a flat mouth."),
    "emoji_1f610": g(("head", F, None), ("eyes-open", F, None),
                     ("mouth-flat", F, None), notes="Baseline neutral."),
    "emoji_1f611": g(("head", F, None), ("eyes-flat", F, None),
                     ("mouth-flat", F, None),
                     notes="Eyes become bars. Deliberate blankness, per the override "
                           "brief - not sleepiness."),
    "emoji_1f636": g(("head", F, None), ("eyes-open", F, None),
                     notes="Two elements. The absence is the glyph."),
    "emoji_1fae5": g(("head-dotted", F, None), ("eyes-dotted", F, None),
                     ("mouth-dotted", F, None),
                     notes="Dashes authored as filled arcs, not stroke-dasharray, so "
                           "nothing has to survive dash expansion in the font build."),
    "emoji_1f60f": g(("head", F, None), ("eyes-halflid", F, None),
                     ("mouth-smirk", F, None),
                     notes="Lids are head-hue occluders, so they read as skin rather "
                           "than as drawn lines."),

    # ---- 71..80 ------------------------------------------------------------
    "emoji_1f612": g(("head", F, None), ("eyes-halflid-side", F, None),
                     ("mouth-frown-small", F, None),
                     notes="Half lids plus a sideways glance; 1F60F keeps the pupils "
                           "centred and smirks."),
    "emoji_1f925": g(("head", F, None), ("eyes-open", F, None),
                     ("mouth-smile-small", F, "translate(0,12)"),
                     ("nose-long", V, None), tf="translate(16.6,14) scale(0.74)",
                     notes="Head at 0.74 so the nose clears the circle by ~16 units. "
                           "The nose is head-hue, so it reads only by silhouette; the "
                           "mouth drops 12 units to stay clear of it."),
    "emoji_1fae8": g(("head", F, None), ("eyes-wide", F, None),
                     ("mouth-wavy", F, None), ("motion-lines", V, None),
                     tf=T_SHAKE, notes="Head at 0.82 to leave room for the shake arcs."),
    "emoji_1f624": g(("head", F, None), ("brows-angry", F, None),
                     ("eyes-flat", F, None), ("nostrils", F, None),
                     ("mouth-frown-small", F, None), ("steam-nose", V, None),
                     tf=T_STEAM,
                     notes="The only face with nostrils, because it is the only one "
                           "where the nose is load-bearing."),
    "emoji_1f621": g(("head-red", F, None), ("brows-angry", F, None),
                     ("eyes-open", F, None), ("mouth-pout-open", F, None),
                     notes="Red head. Stewing rather than explosive, so the mouth is "
                           "a thick downturned arch, not a shout."),
    "emoji_1f620": g(("head", F, None), ("brows-angry", F, None),
                     ("eyes-open", F, None), ("mouth-frown", F, None),
                     notes="Stays yellow. Hue is what separates it from 1F621."),
    "emoji_1f92c": g(("head-red", F, None), ("brows-angry", F, None),
                     ("eyes-open", F, None), ("mouth-symbols", F, None),
                     notes="Grawlix band. At 16px it collapses to a dark bar, which "
                           "is still the right read."),
    "emoji_1f47f": g(("head-violet", F, None), ("brows-angry", F, None),
                     ("eyes-open", F, None), ("mouth-frown", F, None),
                     ("horns", V, None), tf=T_HORN,
                     notes="Same rig as 1F608; the mouth is the entire difference."),
    "emoji_1f480": g(("head-skull", F, None), ("skull-face", F, None),
                     notes="Bone body, ink sockets. Two elements of composition, six "
                           "of geometry."),
    "emoji_2620_fe0f": g(("bone", V, "translate(0,10) rotate(38 64 69)"),
                         ("bone", V, "translate(0,10) rotate(-38 64 69)"),
                         ("head-skull", V, "translate(28.8,3) scale(0.64)"),
                         ("skull-face", V, "translate(28.8,3) scale(0.64)"),
                         notes="One bone primitive, two rotations, skull at 0.68 above "
                               "the crossing. Bones and skull are both white-family, so "
                               "they separate by silhouette and by the occlusion rim, "
                               "not by hue."),

    # ---- 81..100: non-face, drawn directly to the silhouette-v1 contract ----
    "emoji_2764_fe0f": dict(raw='''  <path data-role="base" data-hue="red" d="M64 119 C40 101 11 80 7 51 C3 25 21 8 42 8 C54 8 62 16 64 25 C66 16 74 8 86 8 C107 8 125 25 121 51 C117 80 88 101 64 119 Z"/>''',
                            notes="One region. Hue does all the work; 1F90E and 1F90D "
                                  "are the same path in another family."),
    "emoji_1f90e": dict(raw='''  <path data-role="base" data-hue="brown" d="M64 119 C40 101 11 80 7 51 C3 25 21 8 42 8 C54 8 62 16 64 25 C66 16 74 8 86 8 C107 8 125 25 121 51 C117 80 88 101 64 119 Z"/>''',
                        notes="Identical geometry to 2764, brown family."),
    "emoji_1f90d": dict(raw='''  <path data-role="base" data-hue="white" d="M64 119 C40 101 11 80 7 51 C3 25 21 8 42 8 C54 8 62 16 64 25 C66 16 74 8 86 8 C107 8 125 25 121 51 C117 80 88 101 64 119 Z"/>''',
                        notes="Identical geometry to 2764, white family. The one heart "
                              "whose read depends entirely on the occlusion rim."),

    "emoji_1f44d": dict(raw='''  <path data-role="base" data-hue="skin" d="M22 70 C22 57 32 49 46 49 L88 49 C101 49 108 58 108 68 C108 75 103 80 96 82 C103 84 107 88 107 93 C107 98 103 102 96 104 C102 106 106 110 106 114 C106 119 99 123 89 123 L46 123 C32 123 22 113 22 100 Z"/>
  <path data-role="base" data-hue="skin" d="M45 68 L45 30 C45 15 52 6 61 6 C70 6 76 16 76 30 L76 68 Z"/>''',
                        notes="Thumb and fist as two same-hue regions; the three "
                              "scallops on the right edge are the folded fingers. All "
                              "skin, so the read is pure silhouette."),
    "emoji_1f44e": dict(raw='''  <g transform="translate(0,129) scale(1,-1)">
    <path data-role="base" data-hue="skin" d="M22 70 C22 57 32 49 46 49 L88 49 C101 49 108 58 108 68 C108 75 103 80 96 82 C103 84 107 88 107 93 C107 98 103 102 96 104 C102 106 106 110 106 114 C106 119 99 123 89 123 L46 123 C32 123 22 113 22 100 Z"/>
    <path data-role="base" data-hue="skin" d="M45 68 L45 30 C45 15 52 6 61 6 C70 6 76 16 76 30 L76 68 Z"/>
  </g>''',
                        notes="1F44D inverted about y. Making the pair a literal "
                              "reflection is a deliberate set-coherence call; Apple's "
                              "are not reflections."),
    "emoji_1f44b": dict(raw='''  <path data-role="base" data-hue="skin" d="M36 54 L36 32 C36 25 39.5 21 43.5 21 C47.5 21 51 25 51 32 L51 54 Z"/>
  <path data-role="base" data-hue="skin" d="M54 54 L54 24 C54 17 57.5 13 61.5 13 C65.5 13 69 17 69 24 L69 54 Z"/>
  <path data-role="base" data-hue="skin" d="M72 54 L72 26 C72 19 75.5 15 79.5 15 C83.5 15 87 19 87 26 L87 54 Z"/>
  <path data-role="base" data-hue="skin" d="M90 54 L90 36 C90 29 93.5 25 97.5 25 C101.5 25 105 29 105 36 L105 54 Z"/>
  <path data-role="base" data-hue="skin" d="M42 66 C36 62 24 66 18 74 C12 82 14 94 22 98 C31 102 41 98 45 90 C48 84 48 70 42 66 Z"/>
  <path data-role="base" data-hue="skin" d="M32 66 C32 54 41 46 56 46 L86 46 C100 46 108 56 108 70 L108 92 C108 110 94 122 76 122 L64 122 C45 122 32 110 32 92 Z"/>''',
                        notes="Four splayed fingers over a palm plus a thumb. Finger "
                              "gaps are 3 units and vanish at 16px, which is the "
                              "graceful-loss case: it becomes a mitten, still a wave."),
    "emoji_1f44c": dict(raw='''  <path data-role="base" data-hue="skin" data-fill-rule="evenodd" d="M36 62 A28 28 0 1 0 36.01 62 Z M36 76.5 A13.5 13.5 0 1 1 35.99 76.5 Z"/>
  <path data-role="base" data-hue="skin" d="M62 70 L66 26 C67 18 73 13 80 15 C87 17 90 24 89 32 L84 72 Z"/>
  <path data-role="base" data-hue="skin" d="M86 72 L94 30 C96 22 103 18 110 21 C117 24 119 31 117 39 L108 76 Z"/>
  <path data-role="base" data-hue="skin" d="M108 80 L116 52 C118 45 124 43 124 50 L124 74 C124 82 118 88 112 88 Z"/>
  <path data-role="base" data-hue="skin" d="M58 78 C58 68 66 62 78 62 L104 62 C116 62 122 70 122 82 L122 98 C122 114 110 124 94 124 L76 124 C64 124 58 114 58 102 Z"/>''',
                        notes="The thumb-index ring is a real hole (evenodd), so the "
                              "background shows through and the gesture survives at "
                              "16px. Three fanned fingers over a palm."),
    "emoji_1f91d": dict(raw='''  <path data-role="base" data-hue="skin" d="M4 124 L4 100 C4 91 13 86 22 91 L54 108 C61 112 62 124 54 124 Z"/>
  <path data-role="base" data-hue="skin" d="M124 124 L124 100 C124 91 115 86 106 91 L74 108 C67 112 66 124 74 124 Z"/>
  <path data-role="base" data-hue="skin" d="M62 26 L44 26 C33 26 26 35 26 46 C26 51 28 54 32 56 C28 58 26 62 26 66 C26 71 28 74 32 76 C28 78 26 82 26 86 C26 97 34 106 46 106 L62 106 Z"/>
  <path data-role="base" data-hue="skin" d="M66 26 L84 26 C95 26 102 35 102 46 C102 51 100 54 96 56 C100 58 102 62 102 66 C102 71 100 74 96 76 C100 78 102 82 102 86 C102 97 94 106 82 106 L66 106 Z"/>''',
                        notes="Two grip halves with a 4-unit background gap between "
                              "them and three finger scallops each; forearms exit at "
                              "the bottom corners. Rebuilt after the first version "
                              "read as a single mound."),
    "emoji_1f64f": dict(raw='''  <path data-role="base" data-hue="skin" d="M24 74 C15 78 8 90 9 101 C10 112 19 118 27 114 C35 110 36 94 32 82 C30 76 27 73 24 74 Z"/>
  <path data-role="base" data-hue="skin" d="M104 74 C113 78 120 90 119 101 C118 112 109 118 101 114 C93 110 92 94 96 82 C98 76 101 73 104 74 Z"/>
  <path data-role="base" data-hue="skin" d="M58 8 C49 8 41 22 33 44 C25 66 15 92 15 104 C15 116 25 124 37 124 L58 124 Z"/>
  <path data-role="base" data-hue="skin" d="M70 8 C79 8 87 22 95 44 C103 66 113 92 113 104 C113 116 103 124 91 124 L70 124 Z"/>''',
                        notes="Steeple with an 8-unit centre gap, plus a thumb lobe on "
                              "each outer edge. Without the thumbs the pair read as a "
                              "tent rather than as hands."),
    "emoji_1faf6": dict(raw='''  <path data-role="base" data-hue="skin" d="M64 116 C40 98 14 76 14 50 C14 44 15.5 39 19 35 C22 40 27.5 40 29.5 34.5 C32 29 37 28 40 32.5 C43 26 49 23 54 25.5 C59 28 62 34 64 42 L64 56 C58 46 52 42 45 42 C35 42 30 50 30 58 C30 76 50 92 64 102 Z"/>
  <path data-role="base" data-hue="skin" d="M64 116 C88 98 114 76 114 50 C114 44 112.5 39 109 35 C106 40 100.5 40 98.5 34.5 C96 29 91 28 88 32.5 C85 26 79 23 74 25.5 C69 28 66 34 64 42 L64 56 C70 46 76 42 83 42 C93 42 98 50 98 58 C98 76 78 92 64 102 Z"/>
  <path data-role="base" data-hue="skin" d="M34 74 C24 78 14 92 14 104 C14 116 24 124 36 122 C48 120 54 108 52 96 C50 84 44 70 34 74 Z"/>
  <path data-role="base" data-hue="skin" d="M94 74 C104 78 114 92 114 104 C114 116 104 124 92 122 C80 120 74 108 76 96 C78 84 84 70 94 74 Z"/>''',
                        notes="Two hands whose inner edges trace the heart, so the "
                              "heart is negative space. The 4-unit centre gap is what "
                              "keeps them reading as two hands and not one outline."),
    "emoji_1f4aa": dict(raw='''  <path data-role="base" data-hue="skin" d="M118 24 C118 12 107 4 93 4 C79 4 68 12 68 24 L68 58 C54 44 34 42 22 52 C10 62 5 76 6 90 L6 112 C6 119 11 124 18 124 L72 124 C98 124 118 105 118 80 C113 76 113 70 118 66 C113 62 113 56 118 52 C113 48 113 42 118 38 Z"/>''',
                        notes="One closed path: fist top right, forearm down, elbow at "
                              "the bottom, upper arm left, bicep dome on top. Three "
                              "indents on the right edge are the knuckles. The earlier "
                              "two-region version merged into an unreadable lump."),
    "emoji_1f440": dict(raw='''  <ellipse data-role="base-alt" data-hue="white" cx="36" cy="64" rx="29" ry="30"/>
  <ellipse data-role="base-alt" data-hue="white" cx="92" cy="64" rx="29" ry="30"/>
  <ellipse data-role="ink" data-hue="black" cx="29" cy="64" rx="12.5" ry="14"/>
  <ellipse data-role="ink" data-hue="black" cx="85" cy="64" rx="12.5" ry="14"/>''',
                        notes="White against ink is the widest contrast pair in the "
                              "set, so this survives 16px better than any hand. Irises "
                              "sit left: the glyph is used to mean 'looking'."),

    "emoji_1f4af": dict(raw='''  <path data-role="accent" data-hue="red" d="M12 38 L30 24 L40 24 L40 82 L24 82 L24 42 Z"/>
  <path data-role="accent" data-hue="red" data-fill-rule="evenodd" d="M63 24 A17 29 0 1 0 63.01 24 Z M63 36 A7 17 0 1 1 62.99 36 Z"/>
  <path data-role="accent" data-hue="red" data-fill-rule="evenodd" d="M105 24 A17 29 0 1 0 105.01 24 Z M105 36 A7 17 0 1 1 104.99 36 Z"/>
  <path data-role="accent" data-hue="red" d="M8 92 L122 92 L122 100 L8 100 Z"/>
  <path data-role="accent" data-hue="red" d="M8 106 L122 106 L122 114 L8 114 Z"/>''',
                        notes="Digits as real counters (evenodd) rather than filled "
                              "blobs, and a heavy double rule. Reads as '100' down to "
                              "about 20px and as a red mark below that."),
    "emoji_1f4a5": dict(raw='''  <path data-role="base" data-hue="red" d="M64 4 L74 34 L98 14 L92 44 L124 40 L102 62 L124 82 L94 84 L104 116 L78 94 L68 124 L58 96 L34 118 L36 88 L6 92 L26 66 L4 44 L34 44 L22 12 L50 32 Z"/>
  <path data-role="base-alt" data-hue="amber" d="M64 34 L69 51 L82 42 L79 58 L96 55 L85 67 L96 78 L80 79 L86 97 L74 85 L69 102 L64 87 L52 99 L53 82 L37 84 L48 69 L37 57 L53 57 L47 41 L59 52 Z"/>''',
                        notes="Two nested irregular bursts in distant families. The "
                              "amber core is what keeps it from reading as a red blob "
                              "at 16px."),
    "emoji_1f7e0": dict(raw='''  <circle data-role="flat" data-hue="orange" cx="64" cy="64" r="58"/>''',
                        notes="Deliberately flat per LLP 0095 - a lit sphere here "
                              "would read as a face with no features."),
    "emoji_1f7e1": dict(raw='''  <circle data-role="flat" data-hue="yellow" cx="64" cy="64" r="58"/>''',
                        notes="Flat. Identical geometry to the other three discs."),
    "emoji_1f7e2": dict(raw='''  <circle data-role="flat" data-hue="green" cx="64" cy="64" r="58"/>''',
                        notes="Flat."),
    "emoji_1f7e3": dict(raw='''  <circle data-role="flat" data-hue="violet" cx="64" cy="64" r="58"/>''',
                        notes="Flat."),
    "emoji_2705": dict(raw='''  <path data-role="base" data-hue="green" d="M28 6 L100 6 C114 6 122 14 122 28 L122 100 C122 114 114 122 100 122 L28 122 C14 122 6 114 6 100 L6 28 C6 14 14 6 28 6 Z"/>
  <path data-role="accent" data-hue="white" d="M50 98 L18 66 L32 52 L50 70 L96 24 L110 38 Z"/>''',
                        notes="Green plate, white mark - two large regions in distant "
                              "families, which is exactly what the 16px rule asks for."),
}


HEADER = ("""<?xml version="1.0" encoding="UTF-8"?>
<!-- {name}  {emoji}  U+{cp}
     {brief}
     {kind}
     @ref LLP 0095#the-face-kit -->
""")


def build():
    man = json.load(open(MANIFEST))
    ov = json.load(open(OVERRIDES))
    recs = {r["id"]: r for r in man["records"]
            if r.get("priority_tier") == "core-100"}
    assert len(recs) == 100, len(recs)
    missing = set(recs) - set(GLYPHS)
    extra = set(GLYPHS) - set(recs)
    assert not missing, "missing: %s" % sorted(missing)
    assert not extra, "extra: %s" % sorted(extra)

    index = {"schema": "exposure-emoji/silhouette-index/1",
             "kit": "face-kit.svg",
             "note": ("Face glyphs are compositions: <use href=\"#id\"> resolves "
                      "against face-kit.svg, which the build inlines (the SVG "
                      "analogue of COLRv1 PaintColrGlyph). They are not standalone "
                      "renderable files by design. Non-face glyphs are self-contained."),
             "glyphs": []}

    for gid in sorted(recs, key=lambda k: recs[k]["priority_rank"]):
        r = recs[gid]
        spec = GLYPHS[gid]
        cp = r["unicode_sequence"]
        brief = ov.get(cp.split(" ")[0], r["semantic_brief"])
        if "raw" in spec:
            body = spec["raw"]
            prims = []
            kind = "standalone silhouette (silhouette-v1 contract)"
        else:
            face = [p for p in spec["parts"] if p[1] == F]
            free = [p for p in spec["parts"] if p[1] == V]
            lines = []
            if face:
                pad = "  "
                if spec.get("tf"):
                    lines.append('  <g transform="%s">' % spec["tf"])
                    pad = "    "
                for nm, _, t in face:
                    tt = ' transform="%s"' % t if t else ""
                    lines.append('%s<use href="#%s"%s/>' % (pad, nm, tt))
                if spec.get("tf"):
                    lines.append("  </g>")
            for nm, _, t in free:
                tt = ' transform="%s"' % t if t else ""
                lines.append('  <use href="#%s"%s/>' % (nm, tt))
            body = "\n".join(lines)
            prims = [p[0] for p in spec["parts"]]
            kind = "composition over face-kit.svg"

        head = HEADER.format(name=r["short_name"], emoji=r["emoji"], cp=cp,
                             brief=brief, kind=kind)
        svg = (head + '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128"'
               ' data-codepoint="%s" data-id="%s">\n%s\n</svg>\n' % (cp, gid, body))
        open(os.path.join(SIL_DIR, gid + ".svg"), "w").write(svg)

        index["glyphs"].append({
            "id": gid,
            "rank": r["priority_rank"],
            "construction": "composed" if prims else "standalone",
            "primitives": prims,
            "transform": spec.get("tf") if prims else None,
            "notes": spec["notes"],
        })

    json.dump(index, open(os.path.join(SIL_DIR, "index.json"), "w"), indent=1)
    print("wrote %d glyphs + index.json" % len(recs))


if __name__ == "__main__":
    build()
