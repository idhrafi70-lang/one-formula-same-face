#!/usr/bin/env python3
"""One Formula, Same Face: a reusable AI image recipe that locks one named
character's face, style, and light across any scene. Stdlib only, deterministic.
Run: python3 main.py  -> prints the full recipe, ready to paste into an image model.
"""
# The whole trick: split every prompt into LOCKED text (copied verbatim, never
# paraphrased) and SLOT text (the only words allowed to change per scene).
# Drift comes from rewording the face; verbatim repetition is the lock.

CHARACTER = {
    "name": "NARA-7",  # original fictional character, not a real person
    "face": ("oval face, warm tan skin, one small mole left of the nose, "
             "thick straight black brows, deep-set dark-brown almond eyes, "
             "short straight nose, full lips with a chipped front tooth, "
             "strong jaw, ears flat to the head"),
    "hair": "jet-black bob cut to the jaw, blunt fringe, one silver streak at the left temple",
    "build": "athletic build, 5'6\", upright posture, long fingers, no visible tattoos",
    "signature": "worn brass compass on a red cord, always at the throat",
}

STYLE_LOCK = ("painterly 2D storybook illustration, visible gouache brushstrokes, "
              "clean ink outlines, matte paper texture, no photorealism, no 3D render")
LIGHT_LOCK = ("single warm key light from camera-left at 45 degrees, soft shadows, "
              "cool teal fill at 30% intensity, gentle rim light on hair, "
              "golden-hour color temperature 4500K")
PALETTE_LOCK = "palette locked: deep teal, ochre, brick red, warm cream, charcoal; no neon, no pastel pink"

TEMPLATE = (
    "[CHARACTER] {name}: {face}; {hair}; {build}; {signature}. "
    "[STYLE] {style}. [LIGHT] {light}. [PALETTE] {palette}. "
    "[SCENE] {scene}. [ACTION] {action}. [WARDROBE] {wardrobe}. "
    "[CAMERA] {camera}. [MOOD] {mood}."
)
NEGATIVE = ("different face, changed hairstyle, extra mole, missing mole, blue eyes, "
            "long hair, photorealistic, 3D render, neon colors, harsh flash, "
            "extra fingers, warped hands, text, watermark, duplicate character")

SCENES = [
    ("Harbor at dawn", "standing on a wooden pier holding a lantern, gulls overhead",
     "mustard raincoat over a striped shirt, rolled trousers, bare feet",
     "medium shot, eye level, rule-of-thirds", "quiet wonder"),
    ("Night market", "laughing while juggling three oranges between food stalls",
     "brick-red apron over a cream blouse, sleeves rolled to the elbow",
     "waist-up shot, slight low angle, shallow depth of field", "joyful chaos"),
    ("Mountain shrine", "kneeling to light incense, eyes closed, wind in the fringe",
     "deep-teal traveling cloak, ochre scarf, worn leather boots",
     "wide shot, character left of frame, layered mist behind", "reverent calm"),
]

def build_prompt(scene, action, wardrobe, camera, mood):
    return TEMPLATE.format(name=CHARACTER["name"], face=CHARACTER["face"],
        hair=CHARACTER["hair"], build=CHARACTER["build"],
        signature=CHARACTER["signature"], style=STYLE_LOCK, light=LIGHT_LOCK,
        palette=PALETTE_LOCK, scene=scene, action=action, wardrobe=wardrobe,
        camera=camera, mood=mood)

def main():
    print("ONE FORMULA, SAME FACE - reusable AI image recipe")
    print("=" * 60)
    print("\n1) THE FORMULA (copy verbatim; only [SCENE]..[MOOD] slots change)")
    print(TEMPLATE)
    print("\nNegative prompt (always attached):")
    print(NEGATIVE)
    print("\n2) SAME CHARACTER, THREE SCENES (proof the lock holds)")
    for i, s in enumerate(SCENES, 1):
        print(f"\nScene {i} - {s[0]}:\n{build_prompt(*s)}")
    print("\n3) WORKFLOW (5 steps, same order every time)")
    for step in [
        "1. Generate ONE hero portrait from the formula; approve the face.",
        "2. Save it as the character reference (image prompt / face ID / LoRA trigger).",
        "3. For each new scene, paste the formula verbatim; fill only the 5 slots.",
        "4. Keep seed family, aspect ratio, and style strength fixed; vary seed last digit only.",
        "5. Score the render (below); regenerate only the failing slot, never rewrite the lock.",
    ]:
        print(" ", step)
    print("\n4) ANTI-DRIFT CHECKLIST (score each 0-2; ship at >=9/12, else regenerate)")
    for item in [
        "FACE: mole side, brow shape, eye color, chipped tooth all present and unchanged.",
        "HAIR: jaw-length bob + blunt fringe + silver streak on the LEFT temple.",
        "SIGNATURE: brass compass on red cord visible at the throat.",
        "LIGHT: warm key from camera-left, teal fill, soft shadows, 4500K warmth.",
        "PALETTE: only teal/ochre/brick-red/cream/charcoal; zero neon or pastel creep.",
        "STYLE: gouache strokes + ink outlines; no photorealism, no 3D-render gloss.",
    ]:
        print("  [ ]", item)
    print("\n5) DRIFT -> FIX (change one lever at a time)")
    for drift, fix in [
        ("Face morphs", "raise character-reference weight; shorten scene text; face block first"),
        ("Hair grows/changes", "repeat hair lock twice; add 'long hair' to negative"),
        ("Light flips side", "state 'camera-left' explicitly; remove scene words like 'sunset behind'"),
        ("Palette drifts neon", "name the 5 colors again; add the offending color to negative"),
        ("Style turns realistic", "raise style strength; keep 'no photorealism, no 3D render' in lock"),
        ("Signature vanishes", "move signature into [ACTION] too: 'compass swinging at her throat'"),
    ]:
        print(f"  {drift:<22} -> {fix}")
    print("\n6) SLOT RULES")
    print("  Locked blocks: never paraphrase, translate, or reorder - models key on exact tokens.")
    print("  Slots: one concrete noun phrase each; no new adjectives about face, hair, or light.")
    print("  New character? Swap only the CHARACTER dict; style/light/palette locks carry over.")
    print("\nReuse test: paste Scene 2 into any image model twice - same NARA-7, same light,")
    print("same palette, different moment. That repeatability is the recipe.")

if __name__ == "__main__":
    main()
