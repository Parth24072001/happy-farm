#!/usr/bin/env python3
"""Pre-render Spine animations to PNG frame sequences (matches APK bone math)."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

from PIL import Image, ImageFile

ImageFile.LOAD_TRUNCATED_IMAGES = True

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUT = ASSETS / "scene" / "anims"

from assemble_characters import parse_atlas, crop_region, find_region, get_skins  # noqa: E402

SKIP_SLOT = re.compile(r"(effect|particle|^sd_|food2|tongue2|ceye|pacifier|ghost)", re.I)

CHARACTERS = [
    "Girl", "Girl_Blue", "Dog", "Cat", "Pig", "LittlePig", "YellowPig", "BalletPig",
    "HuaPig", "GentlemanPig", "FootballPigs", "WanDouPig",
    "AngoraRabbit", "WhiteRabbit", "PandaRabbit", "GrayRabbit", "BaGeRabbit", "MiniRabbit",
    "Barbiealpaca", "Brownalpaca", "Gentlemanalpaca", "Farmeralpaca", "Mickeyalpaca",
    "ChristmasHorse", "RainbowHorse", "Unicorn", "Shadowfax", "HipHopHorse",
    "Sheep", "Cow", "Goat", "Swan", "sevenDog", "SheepDog",
    "man", "Peddler", "Banker", "FootballBaby", "Kangaroo", "Turkey_Color",
]

# Prefer these anim names when present
PREFER_ANIMS = [
    "Idle", "Walk", "Run", "Cheer", "Wait", "Eat", "Sleep",
    "Big_Idle_1", "Big_Walk", "Big_Run", "Big_Eat", "Big_Sleep", "Big_Caress",
    "Little_Idle_1", "Little_Walk", "Little_Run",
    "Grow", "Hungry", "Harvest",
]


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_angle(a: float, b: float, t: float) -> float:
    d = b - a
    while d > 180:
        d -= 360
    while d < -180:
        d += 360
    return a + d * t


def sample_keys(keys: list, time: float, fields: list[str], angle_field: str | None = None):
    if not keys:
        return None
    if time <= keys[0]["time"]:
        return {f: keys[0].get(f, 0) for f in fields}
    i = 0
    while i < len(keys) - 1 and keys[i + 1]["time"] <= time:
        i += 1
    a = keys[i]
    b = keys[min(i + 1, len(keys) - 1)]
    if a.get("curve") == "stepped" or a["time"] == b["time"] or i == len(keys) - 1:
        return {f: a.get(f, 0) for f in fields}
    t = (time - a["time"]) / (b["time"] - a["time"])
    out = {}
    for f in fields:
        av = a.get(f, 0)
        bv = b.get(f, av)
        out[f] = lerp_angle(av, bv, t) if f == angle_field else lerp(av, bv, t)
    return out


def anim_duration(anim: dict) -> float:
    t = 0.0
    for timelines in (anim.get("bones") or {}).values():
        for keys in timelines.values():
            if keys:
                t = max(t, float(keys[-1].get("time", 0)))
    for timelines in (anim.get("slots") or {}).values():
        for keys in timelines.values():
            if keys:
                t = max(t, float(keys[-1].get("time", 0)))
    return max(t, 0.05)


def pick_anims(skel: dict, limit: int = 6) -> list[str]:
    names = list((skel.get("animations") or {}).keys())
    picked = [a for a in PREFER_ANIMS if a in names]
    for a in names:
        if a not in picked:
            picked.append(a)
        if len(picked) >= limit:
            break
    return picked[:limit]


class Bone:
    __slots__ = (
        "name", "parent", "setup_x", "setup_y", "setup_rot", "setup_sx", "setup_sy",
        "x", "y", "rotation", "scale_x", "scale_y",
        "a", "b", "c", "d", "wx", "wy", "wrot", "wsx", "wsy",
    )

    def __init__(self, bd: dict):
        self.name = bd["name"]
        self.parent = bd.get("parent")
        self.setup_x = float(bd.get("x", 0))
        self.setup_y = float(bd.get("y", 0))
        self.setup_rot = float(bd.get("rotation", 0))
        self.setup_sx = float(bd.get("scaleX", 1))
        self.setup_sy = float(bd.get("scaleY", 1))
        self.reset()

    def reset(self):
        self.x = self.setup_x
        self.y = self.setup_y
        self.rotation = self.setup_rot
        self.scale_x = self.setup_sx
        self.scale_y = self.setup_sy


def update_world(order: list[Bone], bones: dict[str, Bone]) -> None:
    for b in order:
        rad = math.radians(b.rotation)
        cos_r, sin_r = math.cos(rad), math.sin(rad)
        la = cos_r * b.scale_x
        lb = -sin_r * b.scale_y
        lc = sin_r * b.scale_x
        ld = cos_r * b.scale_y
        if not b.parent or b.parent not in bones:
            b.a, b.b, b.c, b.d = la, lb, lc, ld
            b.wx, b.wy = b.x, b.y
            b.wrot = b.rotation
            b.wsx, b.wsy = b.scale_x, b.scale_y
        else:
            p = bones[b.parent]
            b.a = p.a * la + p.b * lc
            b.b = p.a * lb + p.b * ld
            b.c = p.c * la + p.d * lc
            b.d = p.c * lb + p.d * ld
            b.wx = p.a * b.x + p.b * b.y + p.wx
            b.wy = p.c * b.x + p.d * b.y + p.wy
            b.wrot = p.wrot + b.rotation
            b.wsx = p.wsx * b.scale_x
            b.wsy = p.wsy * b.scale_y


def render_frame(
    page: Image.Image,
    regions: dict,
    skel: dict,
    bones: dict[str, Bone],
    order: list[Bone],
    skins: dict,
    anim: dict | None,
    time: float,
    scale: float,
) -> Image.Image | None:
    for b in order:
        b.reset()

    slot_att = {s["name"]: s.get("attachment") for s in skel["slots"]}
    for s in skel["slots"]:
        if not slot_att[s["name"]] and s["name"] in skins and skins[s["name"]]:
            slot_att[s["name"]] = next(iter(skins[s["name"]]))

    if anim:
        for bn, tls in (anim.get("bones") or {}).items():
            b = bones.get(bn)
            if not b:
                continue
            if "rotate" in tls:
                s = sample_keys(tls["rotate"], time, ["angle"], "angle")
                if s:
                    b.rotation = b.setup_rot + float(s["angle"])
            if "translate" in tls:
                s = sample_keys(tls["translate"], time, ["x", "y"])
                if s:
                    b.x = b.setup_x + float(s["x"])
                    b.y = b.setup_y + float(s["y"])
            if "scale" in tls:
                s = sample_keys(tls["scale"], time, ["x", "y"])
                if s:
                    b.scale_x = b.setup_sx * float(s.get("x") or 1)
                    b.scale_y = b.setup_sy * float(s.get("y") or 1)
        for sn, tls in (anim.get("slots") or {}).items():
            if "attachment" in tls:
                name = slot_att.get(sn)
                for k in tls["attachment"]:
                    if k["time"] <= time:
                        name = k.get("name")
                    else:
                        break
                slot_att[sn] = name

    update_world(order, bones)

    pieces: list[tuple[int, Image.Image, float, float]] = []
    for zi, s in enumerate(skel["slots"]):
        sn = s["name"]
        if SKIP_SLOT.search(sn):
            continue
        att_name = slot_att.get(sn)
        if not att_name:
            continue
        if SKIP_SLOT.search(str(att_name)):
            continue
        slot_atts = skins.get(sn, {})
        att = slot_atts.get(att_name)
        used = att_name
        if att is None:
            base = str(att_name).split("/")[-1]
            for k, v in slot_atts.items():
                if k == att_name or k.endswith("/" + base) or k == base:
                    att = v
                    used = k
                    break
        if not isinstance(att, dict) or "vertices" in att:
            continue
        reg = find_region(regions, used)
        if not reg:
            continue
        bone = bones.get(s["bone"])
        if not bone:
            continue
        im = crop_region(page, reg)
        aw = float(att.get("width", im.width))
        ah = float(att.get("height", im.height))
        asx = float(att.get("scaleX", 1))
        asy = float(att.get("scaleY", 1))
        arot = float(att.get("rotation", 0))
        ax = float(att.get("x", 0))
        ay = float(att.get("y", 0))
        wx = bone.a * ax + bone.b * ay + bone.wx
        wy = bone.c * ax + bone.d * ay + bone.wy
        wrot = bone.wrot + arot
        wsx = bone.wsx * asx
        wsy = bone.wsy * asy
        tw = max(1, int(abs(aw * wsx * scale)))
        th = max(1, int(abs(ah * wsy * scale)))
        im2 = im.resize((tw, th), Image.Resampling.NEAREST)
        if wsx < 0:
            im2 = im2.transpose(Image.FLIP_LEFT_RIGHT)
        if wsy < 0:
            im2 = im2.transpose(Image.FLIP_TOP_BOTTOM)
        if abs(wrot) > 0.01:
            im2 = im2.rotate(wrot, expand=True, resample=Image.Resampling.BICUBIC)
        pieces.append((zi, im2, wx * scale, wy * scale))

    if not pieces:
        return None
    minx = min(px - im.width / 2 for _, im, px, py in pieces)
    maxx = max(px + im.width / 2 for _, im, px, py in pieces)
    miny = min(py - im.height / 2 for _, im, px, py in pieces)
    maxy = max(py + im.height / 2 for _, im, px, py in pieces)
    pad = 6
    W = max(8, int(maxx - minx) + pad * 2)
    H = max(8, int(maxy - miny) + pad * 2)
    if W > 1600 or H > 1600:
        return None
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for _, im, px, py in pieces:
        x = int(px - minx - im.width / 2) + pad
        y = int(maxy - py - im.height / 2) + pad
        out.alpha_composite(im, (max(0, x), max(0, y)))
    bbox = out.getbbox()
    return out.crop(bbox) if bbox else None


def render_character(name: str, fps: float = 12.0, scale: float = 2.4, max_frames: int = 24) -> dict | None:
    atlas_p = ASSETS / f"{name}.atlas"
    png_p = ASSETS / f"{name}.png"
    json_p = ASSETS / f"{name}.json"
    if not (atlas_p.exists() and png_p.exists() and json_p.exists()):
        return None
    try:
        page = Image.open(png_p).convert("RGBA")
        skel = json.loads(json_p.read_text(encoding="utf-8"))
        regions = parse_atlas(atlas_p)
    except Exception as e:
        print("ERR load", name, e)
        return None

    skins = get_skins(skel)
    order = [Bone(bd) for bd in skel.get("bones", [])]
    bones = {b.name: b for b in order}
    anims = pick_anims(skel)
    char_dir = OUT / name
    char_dir.mkdir(parents=True, exist_ok=True)
    manifest = {"name": name, "anims": {}}

    for anim_name in anims:
        anim = skel["animations"][anim_name]
        dur = anim_duration(anim)
        n = min(max_frames, max(4, int(round(dur * fps)) + 1))
        # Cap very long Wait anims
        if dur > 4.0:
            n = min(n, int(4.0 * fps) + 1)
            dur = min(dur, 4.0)
        frames = []
        anim_dir = char_dir / anim_name
        anim_dir.mkdir(exist_ok=True)
        for i in range(n):
            t = (i / max(1, n - 1)) * dur if n > 1 else 0
            # loop-friendly: don't duplicate end=start for looping clips
            if i == n - 1 and anim_name not in ("Cheer", "Grow", "Little_Born"):
                t = (i / n) * dur
            img = render_frame(page, regions, skel, bones, order, skins, anim, t, scale)
            if img is None:
                continue
            fp = anim_dir / f"{i:03d}.png"
            img.save(fp)
            frames.append(f"assets/scene/anims/{name}/{anim_name}/{fp.name}")
        if frames:
            manifest["anims"][anim_name] = {
                "frames": frames,
                "fps": fps,
                "duration": dur,
            }
            print(f"  {name}/{anim_name}: {len(frames)} frames")
    if not manifest["anims"]:
        return None
    (char_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    catalog = []
    for name in CHARACTERS:
        print("==", name)
        m = render_character(name)
        if m:
            catalog.append({"name": name, "src": f"assets/scene/anims/{name}/manifest.json", "anims": list(m["anims"])})
        else:
            print("  MISS")
    (OUT / "catalog.json").write_text(json.dumps(catalog, indent=2), encoding="utf-8")

    # Player page
    html = """<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Happy Farm · Animated Characters</title>
<style>
:root{--bg:#1a2418;--panel:#243022;--line:#3a4d36;--text:#e8f0df;--muted:#9bb08a;--accent:#c6e89a}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(ellipse at 30% 10%,#2a3a28,transparent 50%),var(--bg);color:var(--text);font-family:Trebuchet MS,sans-serif;min-height:100vh}
header{padding:14px 18px;border-bottom:1px solid var(--line);background:rgba(31,44,31,.92);position:sticky;top:0;z-index:2}
h1{margin:0;font-size:20px} h1 small{display:block;margin-top:4px;font-size:12px;color:var(--muted);font-weight:400}
a{color:var(--accent)}
.wrap{display:grid;grid-template-columns:220px 1fr;min-height:calc(100vh - 70px)}
.side{border-right:1px solid var(--line);background:var(--panel);padding:12px;overflow:auto}
.side h2{margin:8px 0 6px;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
button{display:block;width:100%;text-align:left;margin:0 0 6px;padding:8px 10px;border:1px solid var(--line);border-radius:10px;background:#1c271a;color:var(--text);cursor:pointer;font:inherit}
button.active{border-color:var(--accent);background:#2c3d28;color:var(--accent)}
.stage{position:relative;display:flex;align-items:center;justify-content:center;background:linear-gradient(45deg,#222e20 25%,transparent 25%) 0 0/24px 24px,#172016}
#view{max-width:92%;max-height:82vh;image-rendering:auto;object-fit:contain}
.hud{position:absolute;left:16px;bottom:14px;background:rgba(20,28,18,.85);border:1px solid var(--line);border-radius:12px;padding:10px 12px;font-size:12px;color:var(--muted)}
.hud strong{color:var(--text)}
.note{margin-top:10px;padding:10px;border-radius:10px;background:#1c271a;border:1px solid var(--line);font-size:11px;color:var(--muted);line-height:1.45}
@media(max-width:760px){.wrap{grid-template-columns:1fr}.side{max-height:220px;border-right:0;border-bottom:1px solid var(--line)}}
</style></head><body>
<header><h1>Animated Characters <small>Pre-rendered from APK Spine bones/atlas (proper Walk/Run/Idle) · <a href="assembled_characters.html">Still gallery</a> · <a href="candy_day_farm.html">Farm</a></small></h1></header>
<div class="wrap">
<aside class="side">
<h2>Characters</h2><div id="chars"></div>
<h2>Animations</h2><div id="anims"></div>
<div class="note">Frames are baked with the same Spine 2.x bone math the game uses (shortest-path rotate, slot attachment swaps). Canvas live runtime was skipped because it kept warping parts.</div>
</aside>
<main class="stage"><img id="view" alt=""><div class="hud" id="hud">Loading…</div></main>
</div>
<script>
const CATALOG = """ + json.dumps(catalog) + """;
let cur = null, anim = null, frames = [], fps = 12, idx = 0, last = 0;
const charsEl = document.getElementById('chars');
const animsEl = document.getElementById('anims');
const view = document.getElementById('view');
const hud = document.getElementById('hud');

charsEl.innerHTML = CATALOG.map(c => `<button data-n="${c.name}">${c.name}</button>`).join('');
charsEl.onclick = e => {
  const b = e.target.closest('button'); if (!b) return;
  loadChar(b.dataset.n);
};

async function loadChar(name) {
  [...charsEl.querySelectorAll('button')].forEach(b => b.classList.toggle('active', b.dataset.n === name));
  hud.textContent = 'Loading ' + name + '…';
  const m = await fetch('assets/scene/anims/' + name + '/manifest.json').then(r => r.json());
  cur = m;
  const prefer = ['Idle','Big_Idle_1','Walk','Big_Walk','Run','Big_Run'];
  anim = prefer.find(a => m.anims[a]) || Object.keys(m.anims)[0];
  animsEl.innerHTML = Object.keys(m.anims).map(a => `<button data-a="${a}">${a}</button>`).join('');
  animsEl.onclick = e => {
    const b = e.target.closest('button'); if (!b) return;
    playAnim(b.dataset.a);
  };
  playAnim(anim);
}

function playAnim(name) {
  anim = name;
  const a = cur.anims[name];
  frames = a.frames; fps = a.fps || 12; idx = 0; last = performance.now();
  [...animsEl.querySelectorAll('button')].forEach(b => b.classList.toggle('active', b.dataset.a === name));
  hud.innerHTML = `<strong>${cur.name}</strong> · <strong>${name}</strong> · ${frames.length} frames @ ${fps}fps`;
  if (frames[0]) view.src = frames[0];
}

function tick(now) {
  requestAnimationFrame(tick);
  if (!frames.length) return;
  if (now - last >= 1000 / fps) {
    last = now;
    idx = (idx + 1) % frames.length;
    view.src = frames[idx];
  }
}
requestAnimationFrame(tick);
if (CATALOG.length) loadChar(CATALOG[0].name);
</script></body></html>"""
    (ROOT / "spine_character_player.html").write_text(html, encoding="utf-8")
    print(f"\nDone: {len(catalog)} characters → spine_character_player.html")


if __name__ == "__main__":
    main()
