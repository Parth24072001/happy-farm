#!/usr/bin/env python3
"""Assemble Spine atlas 'chunks' into full character sprites (setup pose)."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

from PIL import Image, ImageFile

ImageFile.LOAD_TRUNCATED_IMAGES = True

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUT = ASSETS / "scene" / "characters"

# Focus on living characters / animals (skip trees, flags, pure buildings)
INCLUDE_KEYWORDS = (
    "girl", "dog", "cat", "cow", "goat", "sheep", "pig", "rabbit", "alpaca",
    "horse", "swan", "kangaroo", "turkey", "ghost", "witch", "zombie",
    "peddler", "banker", "man", "santa", "unicorn", "dolphin", "footballbaby",
    "ballet", "gentleman", "farmer", "mickey", "clown", "barbie", "brown",
    "christmas", "seven", "little", "yellow", "hua", "wandou", "panda",
    "mini", "gray", "white", "angora", "bage", "chuier", "elk", "rock",
    "shadowfax", "gypsy", "hiphop", "rainbow", "snow", "bloodbmw", "mischief",
)

SKIP_KEYWORDS = (
    "tree", "flag_", "maker", "mill", "oven", "bakery", "fountain", "truck",
    "storage", "house", "fence", "lamp", "machine", "smelter", "slot",
    "swing", "bush", "hive", "well", "pond", "room", "castle", "ship",
    "sled", "snowmobile", "trampoline", "clothes", "waterline", "flowwater",
    "crop", "effect", "tutorial", "matehouse", "greeting", "page", "vip",
    "chest", "ball", "football_ball", "fuli", "destroy", "schematic",
    "click", "light", "bonfire", "bbq", "perfume", "icecream", "sweet",
    "fruitjuice", "popcorn", "candy", "beer", "cage", "bait", "relax",
    "thanksgiving", "wishing", "jewelry", "sandcastle", "circusbuilding",
    "animalmate", "farmland", "pasture", "workshop", "fruitanimal",
    "freerange", "color_football", "the fly", "thefly", "mating",
)


def parse_atlas(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    page = None
    regions: dict = {}
    i = 0
    while i < len(text):
        line = text[i]
        if not line.strip():
            i += 1
            continue
        if not line.startswith(" ") and line.endswith(".png"):
            page = line.strip()
            i += 1
            continue
        if not line.startswith(" ") and page and ":" not in line:
            name = line.strip()
            props = {}
            i += 1
            while i < len(text) and text[i].startswith(" "):
                k, v = text[i].strip().split(":", 1)
                props[k.strip()] = v.strip()
                i += 1
            regions[name] = {
                "xy": tuple(map(int, props["xy"].split(","))),
                "size": tuple(map(int, props["size"].split(","))),
                "rotate": props.get("rotate", "false").lower() == "true",
            }
            continue
        i += 1
    return regions


def crop_region(page: Image.Image, region: dict) -> Image.Image:
    x, y = region["xy"]
    tw, th = region["size"]
    if region["rotate"]:
        im = page.crop((x, y, x + th, y + tw)).transpose(Image.ROTATE_270)
    else:
        im = page.crop((x, y, x + tw, y + th))
    return im.convert("RGBA")


def bone_world(bones: list[dict]) -> dict[str, tuple[float, float, float, float, float]]:
    world: dict[str, tuple[float, float, float, float, float]] = {}
    for b in bones:
        name = b["name"]
        lx = float(b.get("x", 0) or 0)
        ly = float(b.get("y", 0) or 0)
        lrot = float(b.get("rotation", 0) or 0)
        lsx = float(b.get("scaleX", 1) or 1)
        lsy = float(b.get("scaleY", 1) or 1)
        parent = b.get("parent")
        if not parent:
            world[name] = (lx, ly, lrot, lsx, lsy)
            continue
        px, py, prot, psx, psy = world[parent]
        rad = math.radians(prot)
        wx = px + (lx * psx) * math.cos(rad) - (ly * psy) * math.sin(rad)
        wy = py + (lx * psx) * math.sin(rad) + (ly * psy) * math.cos(rad)
        world[name] = (wx, wy, prot + lrot, psx * lsx, psy * lsy)
    return world


def paste_rotated(base: Image.Image, sprite: Image.Image, cx: float, cy: float, angle: float, sx: float = 1.0, sy: float = 1.0):
    w, h = sprite.size
    if abs(sx - 1) > 0.01 or abs(sy - 1) > 0.01 or sx < 0 or sy < 0:
        nw = max(1, int(abs(w * sx)))
        nh = max(1, int(abs(h * sy)))
        sprite = sprite.resize((nw, nh), Image.Resampling.NEAREST)
        if sx < 0:
            sprite = sprite.transpose(Image.FLIP_LEFT_RIGHT)
        if sy < 0:
            sprite = sprite.transpose(Image.FLIP_TOP_BOTTOM)
    rot = -angle
    if abs(rot) > 0.05:
        sprite = sprite.rotate(rot, expand=True, resample=Image.Resampling.BICUBIC)
    sw, sh = sprite.size
    x = int(cx - sw / 2)
    y = int(cy - sh / 2)
    # clip paste into canvas
    if x >= base.width or y >= base.height or x + sw <= 0 or y + sh <= 0:
        return
    base.alpha_composite(sprite, (x, y))


def choose_attachment(slot_name: str, atts: dict) -> str | None:
    prefer = {
        "Eyes": ["Eyes2", "Eyes1", "Eye2", "Eye1"],
        "Mouth": ["Mouth", "Mouth1"],
        "FootR": ["FootR"],
        "LegR": ["LegR"],
        "HandL": ["HandL"],
        "HandR": ["HandR"],
        "Body": ["Body", "Body1", "Body3"],
        "Head": ["Head"],
    }
    keys = list(atts.keys())
    region_keys = [k for k in keys if isinstance(atts[k], dict)]
    if not region_keys:
        return None
    if slot_name in prefer:
        for p in prefer[slot_name]:
            for k in region_keys:
                if k.endswith(p) or p in k.split("/")[-1]:
                    return k
    # skip mesh-only if possible
    for k in region_keys:
        t = atts[k].get("type")
        if t in (None, "region"):
            return k
    return region_keys[0]


def assemble_spine(base_name: str, scale: float = 2.0) -> Image.Image | None:
    atlas_path = ASSETS / f"{base_name}.atlas"
    json_path = ASSETS / f"{base_name}.json"
    png_path = ASSETS / f"{base_name}.png"
    if not (atlas_path.exists() and json_path.exists() and png_path.exists()):
        return None

    try:
        data = json.loads(json_path.read_text(encoding="utf-8", errors="ignore"))
    except Exception:
        return None
    if "bones" not in data or "slots" not in data or "skins" not in data:
        return None

    regions = parse_atlas(atlas_path)
    page = Image.open(png_path).convert("RGBA")
    world = bone_world(data["bones"])
    skins = data["skins"]
    if isinstance(skins, dict):
        skin = skins.get("default") or next(iter(skins.values()))
    else:
        # spine 3.8+ list form
        skin = None
        for s in skins:
            if s.get("name") == "default" or skin is None:
                skin = s.get("attachments", {})
        if skin is None:
            return None

    # Estimate canvas from bone extents
    xs = [w[0] for w in world.values()]
    ys = [w[1] for w in world.values()]
    if not xs:
        return None
    pad = 80
    minx, maxx = min(xs) - pad, max(xs) + pad
    miny, maxy = min(ys) - pad, max(ys) + pad
    width = max(120, int((maxx - minx) * scale) + 40)
    height = max(120, int((maxy - miny) * scale) + 40)
    # limit huge canvases
    width = min(width, 900)
    height = min(height, 900)
    out = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ox = width / 2 - ((minx + maxx) / 2) * scale
    oy = height - 20 + (-miny) * scale * 0  # y-up mapping below
    # Better origin: map world y-up to image y-down with bottom padding
    oy = height - 30 + maxy * scale  # world y=max near top? wait: higher world y should be higher on character = smaller image y
    # img_y = oy - world_y * scale, with oy chosen so content fits
    # set oy so that maxy maps near top padding
    oy = 30 + maxy * scale

    for slot in data["slots"]:
        sname = slot["name"]
        bone_name = slot.get("bone", sname)
        if bone_name not in world:
            continue
        # skin lookup: dict form slot -> attachments OR nested
        atts = None
        if sname in skin:
            atts = skin[sname]
        else:
            # spine 3.8 nested under slot names already
            continue
        if not isinstance(atts, dict):
            continue
        chosen = choose_attachment(sname, atts)
        if not chosen or chosen not in regions:
            # try with GirlPng/ style path inside attachment
            adata0 = atts.get(chosen) if chosen else None
            path = None
            if isinstance(adata0, dict):
                path = adata0.get("name") or adata0.get("path")
            if path and path in regions:
                chosen = path
            else:
                # fuzzy match by suffix
                suf = (chosen or "").split("/")[-1]
                match = next((r for r in regions if r.endswith(suf)), None)
                if not match:
                    continue
                chosen = match
        adata = atts.get(chosen) or atts[next(iter(atts))]
        if not isinstance(adata, dict):
            continue
        if chosen not in regions:
            # find region by last path segment
            suf = chosen.split("/")[-1]
            match = next((r for r in regions if r.split("/")[-1] == suf), None)
            if not match:
                continue
            chosen = match

        bx, by, brot, bsx, bsy = world[bone_name]
        ax = float(adata.get("x", 0) or 0)
        ay = float(adata.get("y", 0) or 0)
        arot = float(adata.get("rotation", 0) or 0)
        asx = float(adata.get("scaleX", 1) or 1)
        asy = float(adata.get("scaleY", 1) or 1)
        rad = math.radians(brot)
        wx = bx + (ax * bsx) * math.cos(rad) - (ay * bsy) * math.sin(rad)
        wy = by + (ax * bsx) * math.sin(rad) + (ay * bsy) * math.cos(rad)
        wrot = brot + arot
        cx = ox + wx * scale
        cy = oy - wy * scale
        sprite = crop_region(page, regions[chosen])
        paste_rotated(out, sprite, cx, cy, wrot, bsx * asx, bsy * asy)

    bbox = out.getbbox()
    if not bbox:
        return None
    return out.crop(bbox)


def assemble_fallback(base_name: str) -> Image.Image | None:
    """If spine pose fails, stack largest opaque regions into a contact figure."""
    atlas_path = ASSETS / f"{base_name}.atlas"
    png_path = ASSETS / f"{base_name}.png"
    if not atlas_path.exists() or not png_path.exists():
        return None
    regions = parse_atlas(atlas_path)
    page = Image.open(png_path).convert("RGBA")
    parts = []
    for name, reg in regions.items():
        im = crop_region(page, reg)
        # skip tiny scraps
        if im.width * im.height < 80:
            continue
        parts.append((im.width * im.height, name, im))
    if not parts:
        return None
    parts.sort(reverse=True)
    # take top parts and compose roughly vertically (head-ish largest near top)
    use = parts[:12]
    width = max(p[2].width for p in use) + 20
    height = sum(p[2].height for p in use) // 2 + 40
    height = max(height, 80)
    out = Image.new("RGBA", (width, min(height, 700)), (0, 0, 0, 0))
    y = 10
    for _, _, im in use:
        x = (width - im.width) // 2
        if y + im.height > out.height:
            break
        out.alpha_composite(im, (x, y))
        y += max(8, im.height // 3)
    bbox = out.getbbox()
    return out.crop(bbox) if bbox else None


def should_process(name: str) -> bool:
    low = name.lower()
    if any(s in low for s in SKIP_KEYWORDS):
        return False
    if any(k in low for k in INCLUDE_KEYWORDS):
        return True
    # also include short animal-like names
    return low in {"cat", "cow", "dog", "goat", "pig", "sheep", "swan", "man", "ghost", "girl"}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    names = []
    for f in sorted(ASSETS.glob("*.atlas")):
        base = f.stem
        if should_process(base):
            names.append(base)

    ok = 0
    fail = 0
    catalog = []
    for name in names:
        img = None
        try:
            img = assemble_spine(name, scale=2.2)
        except Exception as e:
            print("spine fail", name, e)
        if img is None or img.width < 8 or img.height < 8:
            try:
                img = assemble_fallback(name)
            except Exception as e:
                print("fallback fail", name, e)
                img = None
        if img is None:
            fail += 1
            print("MISS", name)
            continue
        # upscale tiny results
        if max(img.size) < 120:
            img = img.resize((img.width * 2, img.height * 2), Image.Resampling.NEAREST)
        out_path = OUT / f"{name}.png"
        img.save(out_path)
        catalog.append({"name": name, "src": f"assets/scene/characters/{name}.png", "w": img.width, "h": img.height})
        ok += 1
        print(f"OK {name:28s} {img.size[0]:4d}x{img.size[1]}")

    # special: also copy best farm girl reference as Girl_Assembled
    ref = ASSETS / "scene" / "farm_girl_2x.png"
    if ref.exists():
        Image.open(ref).convert("RGBA").save(OUT / "Girl_Gameplay.png")
        catalog.insert(0, {"name": "Girl_Gameplay", "src": "assets/scene/characters/Girl_Gameplay.png", "w": 474, "h": 600})

    (OUT / "catalog.json").write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    print(f"\nAssembled {ok} characters, {fail} failed. Output: {OUT}")


if __name__ == "__main__":
    main()
