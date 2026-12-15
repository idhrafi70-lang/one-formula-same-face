#!/usr/bin/env python3
"""One Formula, Same Face v2: a reusable AI image recipe AND generator that
locks one named character's face, style, light, and palette across any scene.
Stdlib only, deterministic, no network, no API keys.

Run:  python3 main.py                      -> full recipe + 5 proof scenes
      python3 main.py --scene "rooftop garden at noon" --action "watering tomatoes"
      python3 main.py --name KAI-2 --face "round face, freckles, green eyes" \
                      --hair "copper undercut" --signature "blue bead bracelet"
          -> same formula, your character, ready-to-paste prompts per model
"""
# The whole trick: split every prompt into LOCKED text (copied verbatim, never
# paraphrased) and SLOT text (the only words allowed to change per scene).
# Drift comes from rewording the face; verbatim repetition is the lock.
# v2 adds: a CLI generator for any character, per-model adapters with exact
# weights, a seed protocol, a hashed character card, and a numeric ship gate.

import argparse
import hashlib
import json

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
    ("Train window, rain", "forehead near the glass, compass cupped in both hands, watching fields blur past",
     "cream turtleneck, charcoal coat folded on the seat beside her",
     "close-up three-quarter view, window light from camera-left", "wistful resolve"),
    ("Rooftop garden, noon", "standing on a crate to hang a paper lantern, city rooftops behind",
     "ochre overalls over a teal shirt, sleeves pushed up, bare feet on warm tiles",
     "full shot, slight high angle, strong diagonal composition", "bright triumph"),
]

# Per-model adapters: same locked text, translated into each tool's controls.
# Numbers are starting points that hold identity without freezing the scene.
ADAPTERS = [
    ("Generic / text-only models",
     "Paste the formula verbatim, face block FIRST (early tokens weigh most). "
     "Attach the negative prompt unchanged. Reuse the hero portrait as an image "
     "reference at strength 0.65-0.75; above 0.85 the pose stops changing."),
    ("Midjourney",
     "Append: --cref <hero-url> --cw 80 --sref <style-url> --sw 250 --seed 707 "
     "--ar 4:5 --style raw. cw 80 locks face+hair but lets wardrobe change; "
     "cw 100 also freezes the outfit. Never change --seed family mid-series."),
    ("SDXL / ComfyUI",
     "IP-Adapter FaceID Plus v2, weight 0.85, start_at 0.0 end_at 0.85; or "
     "InstantID ip_adapter_scale 0.8 + ControlNet pose 0.4. CFG 5.5, 30 steps, "
     "DPM++ 2M Karras. Face LoRA (if trained): strength 0.7, trigger = name."),
    ("Flux",
     "PuLID weight 0.9, start_step 0, end_step 10 of 25; or Redux image prompt "
     "strength 0.6 for style only. Guidance 3.5. Keep the locked text anyway: "
     "the adapter holds geometry, the text holds mole/tooth/signature details."),
]

SEED_PROTOCOL = [
    "Hero portrait: seed 707 (any fixed number; write it on the character card).",
    "Scenes: seeds 7070-7079, one per scene, same sampler/steps/size every time.",
    "Fixing a render: change ONLY the last seed digit; if 3 seeds fail, the slot text is wrong, not the seed.",
    "Series lock: aspect ratio, model version, and adapter weights are part of the formula - log them.",
]

def build_prompt(char, scene, action, wardrobe, camera, mood):
    return TEMPLATE.format(name=char["name"], face=char["face"],
        hair=char["hair"], build=char["build"],
        signature=char["signature"], style=STYLE_LOCK, light=LIGHT_LOCK,
        palette=PALETTE_LOCK, scene=scene, action=action, wardrobe=wardrobe,
        camera=camera, mood=mood)

def fingerprint(char):
    """Short hash of the locked blocks: if this changes, the face will drift."""
    locked = "|".join([char["name"], char["face"], char["hair"], char["build"],
                       char["signature"], STYLE_LOCK, LIGHT_LOCK, PALETTE_LOCK])
    return hashlib.sha256(locked.encode("utf-8")).hexdigest()[:12]

def character_card(char):
    return {
        "formula_version": 2,
        "character": char,
        "style_lock": STYLE_LOCK,
        "light_lock": LIGHT_LOCK,
        "palette_lock": PALETTE_LOCK,
        "negative": NEGATIVE,
        "hero_seed": 707,
        "scene_seeds": "7070-7079",
        "lock_fingerprint": fingerprint(char),
        "ship_gate": {"checklist_min": "9/12", "face_similarity_min": 0.82},
    }

def main():
    ap = argparse.ArgumentParser(description="One Formula, Same Face v2")
    ap.add_argument("--name", help="character name (default NARA-7)")
    ap.add_argument("--face", help="locked face description")
    ap.add_argument("--hair", help="locked hair description")
    ap.add_argument("--build", help="locked build description")
    ap.add_argument("--signature", help="locked signature item")
    ap.add_argument("--scene", help="one custom scene; prints its prompt + adapters")
    ap.add_argument("--action", default="standing, looking at camera")
    ap.add_argument("--wardrobe", default="everyday clothes")
    ap.add_argument("--camera", default="medium shot, eye level")
    ap.add_argument("--mood", default="calm confidence")
    args = ap.parse_args()

    char = dict(CHARACTER)
    for key in ("name", "face", "hair", "build", "signature"):
        if getattr(args, key):
            char[key] = getattr(args, key)

    print("ONE FORMULA, SAME FACE v2 - reusable AI image recipe + generator")
    print("=" * 66)
    print(f"Character: {char['name']}   Lock fingerprint: {fingerprint(char)}")
    print("(If the fingerprint changes, you edited a locked block and the face WILL drift.)")

    print("\n1) THE FORMULA (copy verbatim; only [SCENE]..[MOOD] slots change)")
    print(TEMPLATE)
    print("\nNegative prompt (always attached):")
    print(NEGATIVE)

    if args.scene:
        print(f"\n2) YOUR SCENE - {args.scene}")
        print(build_prompt(char, args.scene, args.action, args.wardrobe,
                           args.camera, args.mood))
    else:
        print("\n2) SAME CHARACTER, FIVE SCENES (proof the lock holds)")
        for i, s in enumerate(SCENES, 1):
            print(f"\nScene {i} - {s[0]}:\n{build_prompt(char, *s)}")

    print("\n3) MODEL ADAPTERS (same lock, each tool's controls, exact weights)")
    for name, how in ADAPTERS:
        print(f"\n  {name}:\n    {how}")

    print("\n4) WORKFLOW (5 steps, same order every time)")
    for step in [
        "1. Generate ONE hero portrait from the formula; approve the face.",
        "2. Save it as the character reference (image prompt / face ID / LoRA trigger).",
        "3. For each new scene, paste the formula verbatim; fill only the 5 slots.",
        "4. Keep seed family, aspect ratio, and style strength fixed; vary seed last digit only.",
        "5. Score the render (below); regenerate only the failing slot, never rewrite the lock.",
    ]:
        print(" ", step)

    print("\n5) SEED PROTOCOL")
    for line in SEED_PROTOCOL:
        print("  -", line)

    print("\n6) ANTI-DRIFT CHECKLIST (score each 0-2; ship at >=9/12, else regenerate)")
    for item in [
        "FACE: mole side, brow shape, eye color, chipped tooth all present and unchanged.",
        "HAIR: jaw-length bob + blunt fringe + silver streak on the LEFT temple.",
        "SIGNATURE: brass compass on red cord visible at the throat.",
        "LIGHT: warm key from camera-left, teal fill, soft shadows, 4500K warmth.",
        "PALETTE: only teal/ochre/brick-red/cream/charcoal; zero neon or pastel creep.",
        "STYLE: gouache strokes + ink outlines; no photorealism, no 3D-render gloss.",
    ]:
        print("  [ ]", item)
    print("  Numeric gate: face-embedding similarity vs hero >= 0.82 ships; "
          "0.75-0.82 raise adapter weight +0.05; below 0.75 regenerate, do not patch.")

    print("\n7) DRIFT -> FIX (change one lever at a time)")
    for drift, fix in [
        ("Face morphs", "raise character-reference weight; shorten scene text; face block first"),
        ("Hair grows/changes", "repeat hair lock twice; add 'long hair' to negative"),
        ("Light flips side", "state 'camera-left' explicitly; remove scene words like 'sunset behind'"),
        ("Palette drifts neon", "name the 5 colors again; add the offending color to negative"),
        ("Style turns realistic", "raise style strength; keep 'no photorealism, no 3D render' in lock"),
        ("Signature vanishes", "move signature into [ACTION] too: 'compass swinging at her throat'"),
        ("Pose copies hero", "lower reference strength 0.1; put a strong verb first in [ACTION]"),
        ("Second character appears", "add 'solo, single character' to [SCENE]; keep duplicate in negative"),
    ]:
        print(f"  {drift:<24} -> {fix}")

    print("\n8) SLOT RULES")
    print("  Locked blocks: never paraphrase, translate, or reorder - models key on exact tokens.")
    print("  Slots: one concrete noun phrase each; no new adjectives about face, hair, or light.")
    print("  New character? Swap only the character fields (--name/--face/--hair/--signature);")
    print("  style/light/palette locks carry over, and the fingerprint proves nothing else moved.")

    print("\n9) CHARACTER CARD (save this JSON with your project; it IS the formula)")
    print(json.dumps(character_card(char), indent=2, ensure_ascii=False))

    print("\nReuse test: run with --scene twice, different scenes - same face, same light,")
    print("same palette, different moment. That repeatability is the recipe.")

if __name__ == "__main__":
    main()
