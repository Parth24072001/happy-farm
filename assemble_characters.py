#!/usr/bin/env python3
"""Assemble Spine atlas chunk characters into full standing sprites using bone poses."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

from PIL import Image, ImageFile

ImageFile.LOAD_TRUNCATED_IMAGES = True

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUT = ASSETS / "scene" / "characters"

CHARACTER_NAMES = [
    "Girl", "Girl_Blue", "Dog", "Cat", "Cow", "Goat", "Sheep", "SheepDog", "sevenDog",
    "Pig", "LittlePig", "YellowPig", "HuaPig", "WanDouPig", "BalletPig", "GentlemanPig",
    "FootballPigs", "AngoraRabbit", "BaGeRabbit", "ChuiErRabbit", "GrayRabbit",
    "MiniRabbit", "PandaRabbit", "WhiteRabbit", "Barbiealpaca", "Brownalpaca",
    "Gentlemanalpaca", "Farmeralpaca", "ElkAlpaca", "Mickeyalpaca", "Rockalpaca",
    "ChristmasHorse", "GypsysHorse", "HipHopHorse", "RainbowHorse", "Shadowfax",
    "SnowHorse", "Unicorn", "Swan", "Kangaroo", "Ghost", "Peddler", "Banker",
    "FootballBaby", "man", "Man_UI", "ChristmasSantaClaus", "WSJ_Witch",
    "WSJ_Ghost", "WSJ_CZombie", "WSJ_GZombie", "WSJ_ZZombie",
    "Turkey_Black", "Turkey_Color", "Turkey_Gray", "Turkey_Red", "Turkey_White",
    "BloodBMW", "Mischief", "Shakes_Dolphin",
]

SKIP_NAME_RE = re.compile(r"(effect|particle|sd_|food2|tongue2|ceye)", re.I)


def parse_atlas(path: Path) -> dict[str, dict]:
    text = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    page = None
    regions: dict[str, dict] = {}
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
            props: dict[str, str] = {}
            i += 1
            while i < len(text) and text[i].startswith(" "):
                k, v = text[i].strip().split(":", 1)
                props[k.strip()] = v.strip()
                i += 1
            regions[name] = {
                "xy": tuple(map(int, props["xy"].split(","))),
                "size": tuple(map(int, props["size"].split(","))),
                "rotate": props.get("rotate", "false").lower() == "true",
                "page": page,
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


def find_region(regions: dict[str, dict], attachment_name: str) -> dict | None:
    if attachment_name in regions:
        return regions[attachment_name]
    base = attachment_name.split("/")[-1]
    if base in regions:
        return regions[base]
    for k, v in regions.items():
        if k.endswith("/" + base) or k.endswith(base):
            return v
    return None


class Bone:
    __slots__ = (
        "name", "parent", "x", "y", "rotation", "scale_x", "scale_y",
        "world_x", "world_y", "a", "b", "c", "d", "world_rotation",
        "world_scale_x", "world_scale_y",
    )

    def __init__(self, data: dict):
        self.name = data["name"]
        self.parent = data.get("parent")
        self.x = float(data.get("x", 0))
        self.y = float(data.get("y", 0))
        self.rotation = float(data.get("rotation", 0))
        self.scale_x = float(data.get("scaleX", 1))
        self.scale_y = float(data.get("scaleY", 1))
        self.world_x = self.world_y = 0.0
        self.a = self.d = 1.0
        self.b = self.c = 0.0
        self.world_rotation = 0.0
        self.world_scale_x = self.world_scale_y = 1.0


def compute_world_bones(bones_data: list[dict]) -> dict[str, Bone]:
    bones: dict[str, Bone] = {}
    order: list[Bone] = []
    for bd in bones_data:
        b = Bone(bd)
        bones[b.name] = b
        order.append(b)

    for b in order:
        rad = math.radians(b.rotation)
        cos_r, sin_r = math.cos(rad), math.sin(rad)
        la = cos_r * b.scale_x
        lb = -sin_r * b.scale_y
        lc = sin_r * b.scale_x
        ld = cos_r * b.scale_y

        if b.parent is None or b.parent not in bones:
            b.a, b.b, b.c, b.d = la, lb, lc, ld
            b.world_x, b.world_y = b.x, b.y
            b.world_rotation = b.rotation
            b.world_scale_x, b.world_scale_y = b.scale_x, b.scale_y
        else:
            p = bones[b.parent]
            b.a = p.a * la + p.b * lc
            b.b = p.a * lb + p.b * ld
            b.c = p.c * la + p.d * lc
            b.d = p.c * lb + p.d * ld
            b.world_x = p.a * b.x + p.b * b.y + p.world_x
            b.world_y = p.c * b.x + p.d * b.y + p.world_y
            b.world_rotation = p.world_rotation + b.rotation
            b.world_scale_x = p.world_scale_x * b.scale_x
            b.world_scale_y = p.world_scale_y * b.scale_y
    return bones


def get_skins(skel: dict) -> dict:
    skins = skel.get("skins", {})
    if isinstance(skins, dict):
        return skins.get("default") or next(iter(skins.values()), {})
    if isinstance(skins, list):
        for s in skins:
            if s.get("name") == "default":
                return s.get("attachments", {})
        return skins[0].get("attachments", {}) if skins else {}
    return {}


def assemble_spine(base: str, scale: float = 2.2) -> Image.Image | None:
    atlas_path = ASSETS / f"{base}.atlas"
    png_path = ASSETS / f"{base}.png"
    json_path = ASSETS / f"{base}.json"
    if not atlas_path.exists() or not png_path.exists() or not json_path.exists():
        return None

    try:
        page = Image.open(png_path).convert("RGBA")
        skel = json.loads(json_path.read_text(encoding="utf-8"))
    except Exception:
        return None

    regions = parse_atlas(atlas_path)
    bones = compute_world_bones(skel.get("bones", []))
    skins = get_skins(skel)
    slots = skel.get("slots", [])
    if not bones or not slots:
        return None

    # Collect placed pieces as (z, image, world_x, world_y) in spine space (Y up)
    pieces: list[tuple[int, Image.Image, float, float]] = []

    for zi, slot in enumerate(slots):
        slot_name = slot["name"]
        bone_name = slot.get("bone")
        if bone_name not in bones:
            continue
        if SKIP_NAME_RE.search(slot_name):
            continue

        slot_atts = skins.get(slot_name) or {}
        att_name = slot.get("attachment")
        att = None
        if att_name and att_name in slot_atts:
            att = slot_atts[att_name]
        elif att_name:
            for k, v in slot_atts.items():
                if k == att_name or k.endswith("/" + att_name.split("/")[-1]):
                    att = v
                    att_name = k
                    break
        if att is None and slot_atts:
            # Many farm animals omit default slot.attachment — use first skin entry
            att_name, att = next(iter(slot_atts.items()))
        if not att_name or not isinstance(att, dict):
            continue
        if SKIP_NAME_RE.search(att_name):
            continue

        reg = find_region(regions, att_name)
        if reg is None:
            continue

        im = crop_region(page, reg)
        aw = float(att.get("width", im.width))
        ah = float(att.get("height", im.height))
        asx = float(att.get("scaleX", 1))
        asy = float(att.get("scaleY", 1))
        arot = float(att.get("rotation", 0))
        ax = float(att.get("x", 0))
        ay = float(att.get("y", 0))

        bone = bones[bone_name]
        wx = bone.a * ax + bone.b * ay + bone.world_x
        wy = bone.c * ax + bone.d * ay + bone.world_y
        wrot = bone.world_rotation + arot
        wsx = bone.world_scale_x * asx
        wsy = bone.world_scale_y * asy

        tw = max(1, int(abs(aw * wsx * scale)))
        th = max(1, int(abs(ah * wsy * scale)))
        im = im.resize((tw, th), Image.Resampling.NEAREST)
        if wsx < 0:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        if wsy < 0:
            im = im.transpose(Image.FLIP_TOP_BOTTOM)
        if abs(wrot) > 0.01:
            im = im.rotate(wrot, expand=True, resample=Image.Resampling.BICUBIC)

        pieces.append((zi, im, wx * scale, wy * scale))

    if not pieces:
        return None

    # Bounds in spine space (Y up)
    min_x = min(px - im.width / 2 for _, im, px, py in pieces)
    max_x = max(px + im.width / 2 for _, im, px, py in pieces)
    min_y = min(py - im.height / 2 for _, im, px, py in pieces)
    max_y = max(py + im.height / 2 for _, im, px, py in pieces)
    pad = 8
    W = int(max_x - min_x) + pad * 2
    H = int(max_y - min_y) + pad * 2
    if W < 8 or H < 8 or W > 2000 or H > 2000:
        return None

    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for _, im, px, py in pieces:
        # Flip Y for PIL (spine Y-up → image Y-down)
        x = int(px - min_x - im.width / 2) + pad
        y = int(max_y - py - im.height / 2) + pad
        out.alpha_composite(im, (max(0, x), max(0, y)))

    bbox = out.getbbox()
    if not bbox:
        return None
    return out.crop(bbox)


def assemble_fallback(base: str, scale: float = 2.0) -> Image.Image | None:
    """Tight pack of largest atlas regions when no Spine JSON."""
    atlas = ASSETS / f"{base}.atlas"
    png = ASSETS / f"{base}.png"
    if not atlas.exists() or not png.exists():
        return None
    try:
        page = Image.open(png).convert("RGBA")
    except Exception:
        return None
    regions = parse_atlas(atlas)
    parts = []
    for name, reg in regions.items():
        if SKIP_NAME_RE.search(name):
            continue
        im = crop_region(page, reg)
        if im.width * im.height < 80:
            continue
        parts.append(im)
    if not parts:
        return None
    parts.sort(key=lambda i: i.width * i.height, reverse=True)
    # Vertical stack overlapping: body-ish largest near center
    W, H = 260, 340
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cx, cy = W // 2, H // 2 + 20
    offsets = [
        (0, 0, 1.0),
        (0, -55, 0.95),
        (-28, 40, 0.7),
        (28, 40, 0.7),
        (-40, -10, 0.55),
        (40, -10, 0.55),
        (0, 70, 0.5),
        (-18, 85, 0.45),
        (18, 85, 0.45),
        (50, 20, 0.5),
    ]
    for i, im in enumerate(parts[:10]):
        ox, oy, s = offsets[i] if i < len(offsets) else (0, i * 8, 0.4)
        nw = max(1, int(im.width * scale * s))
        nh = max(1, int(im.height * scale * s))
        im2 = im.resize((nw, nh), Image.Resampling.NEAREST)
        x = cx + ox - nw // 2
        y = cy + oy - nh // 2
        out.alpha_composite(im2, (max(0, x), max(0, y)))
    bbox = out.getbbox()
    return out.crop(bbox) if bbox else None


def copy_full_sprites() -> list[dict]:
    catalog = []
    patterns = [
        "GoldRabbit_1_SW.png", "SilverRabbit_1_SW.png", "SilveryPig_1_SW.png",
        "PigStatue_1_SW.png", "GoldHorse_1_SW.png", "chestDogSad.png",
        "missionNPC.png", "cry_monkey.png", "10036puzzle.png", "10037puzzle.png",
        "10045puzzle.png", "10049puzzle.png",
    ]
    for name in patterns:
        src = ASSETS / name
        if not src.exists():
            continue
        im = Image.open(src).convert("RGBA")
        out = OUT / f"Full_{src.stem}.png"
        im.save(out)
        catalog.append({
            "name": f"Full_{src.stem}",
            "src": f"assets/scene/characters/{out.name}",
            "w": im.width, "h": im.height, "kind": "full",
        })
    g = ASSETS / "scene" / "farm_girl_2x.png"
    if g.exists():
        im = Image.open(g).convert("RGBA")
        im.save(OUT / "Girl_Gameplay.png")
        catalog.insert(0, {
            "name": "Girl_Gameplay",
            "src": "assets/scene/characters/Girl_Gameplay.png",
            "w": im.width, "h": im.height, "kind": "full",
        })
    # puppy anim frame as dog reference
    pup = ASSETS / "scene" / "puppy_anim"
    if pup.exists():
        frames = sorted(pup.glob("*.png"))
        if frames:
            im = Image.open(frames[0]).convert("RGBA")
            im.save(OUT / "Dog_Gameplay.png")
            catalog.insert(1, {
                "name": "Dog_Gameplay",
                "src": "assets/scene/characters/Dog_Gameplay.png",
                "w": im.width, "h": im.height, "kind": "full",
            })
    return catalog


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    catalog = copy_full_sprites()
    ok = fail = 0
    for name in CHARACTER_NAMES:
        img = None
        kind = "assembled"
        try:
            img = assemble_spine(name)
            if img is None:
                img = assemble_fallback(name)
                kind = "fallback"
        except Exception as e:
            print("ERR", name, e)
            img = None
        if img is None:
            fail += 1
            print("MISS", name)
            continue
        if max(img.size) < 80:
            img = img.resize((img.width * 2, img.height * 2), Image.Resampling.NEAREST)
        path = OUT / f"{name}.png"
        img.save(path)
        catalog.append({
            "name": name,
            "src": f"assets/scene/characters/{name}.png",
            "w": img.width, "h": img.height, "kind": kind,
        })
        ok += 1
        print(f"OK {name:28s} {img.size[0]:4d}x{img.size[1]}  [{kind}]")

    (OUT / "catalog.json").write_text(json.dumps(catalog, indent=2), encoding="utf-8")

    cards = "\n".join(
        f'<article class="card"><div class="thumb"><img loading="lazy" src="{c["src"]}" alt="{c["name"]}"></div>'
        f'<div class="meta"><strong>{c["name"]}</strong>{c.get("kind","")} · {c["w"]}×{c["h"]}</div></article>'
        for c in catalog
    )
    html = f"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Assembled Characters</title>
<style>
body{{margin:0;background:#182218;color:#e8f0df;font-family:Trebuchet MS,sans-serif}}
header{{padding:16px 18px;background:#1f2c1f;border-bottom:1px solid #3a4d36;position:sticky;top:0;z-index:2}}
h1{{margin:0;font-size:22px}} h1 small{{display:block;font-size:12px;color:#9bb08a;margin-top:4px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px;padding:16px}}
.card{{background:#243022;border:1px solid #3a4d36;border-radius:14px;overflow:hidden}}
.thumb{{height:170px;display:flex;align-items:center;justify-content:center;background:
 linear-gradient(45deg,#2a3828 25%,transparent 25%) 0 0/16px 16px,#1c271a;padding:8px}}
.thumb img{{max-width:100%;max-height:100%;object-fit:contain;image-rendering:auto}}
.meta{{padding:8px 10px;font-size:11px;color:#9bb08a;border-top:1px solid #3a4d36}}
.meta strong{{display:block;color:#e8f0df;margin-bottom:3px;font-size:12px;word-break:break-all}}
a{{color:#c6e89a}}
</style></head><body>
<header><h1>Assembled Characters <small>{len(catalog)} built from Spine chunks · <a href="candy_day_farm.html">Farm</a> · <a href="aloot_farm_visual_preview.html">Raw assets</a></small></h1></header>
<main class="grid">{cards}</main>
</body></html>"""
    (ROOT / "assembled_characters.html").write_text(html, encoding="utf-8")
    print(f"\nDone: {ok} assembled, {fail} missed, {len(catalog)} total in gallery")
    print("Open assembled_characters.html")


if __name__ == "__main__":
    main()
