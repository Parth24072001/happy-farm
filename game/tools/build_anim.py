#!/usr/bin/env python3
"""Render the APK's Spine animations into jitter-free sprite strips for the game.

Usage:  python3 game/tools/build_anim.py <repo root> game/index.html game/art/anim

Reuses the repo's render_spine_anims.py (same bone math), but keeps every frame of a
character on ONE canvas anchored at the skeleton root, with one scale shared by all of
that character's clips -- the pre-rendered frames in assets/scene/anims are each cropped
to their own bbox, which would make them jitter. Writes <id>_<state>.png strips
(frames side by side) and an ANIM manifest between /*@@ANIM*/ and /*@@ANIMEND*/.
"""
import sys, os, re, json, inspect, math
from PIL import Image

ROOT, HTML, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, ROOT)
import render_spine_anims as rsa                      # noqa: E402
from assemble_characters import parse_atlas, get_skins  # noqa: E402

# render_frame() crops each frame to its own bbox; derive a variant that returns the posed parts
src = inspect.getsource(rsa.render_frame)
tail = src.index('    if not pieces:')
exec('from __future__ import annotations\n' + src[:tail].replace('def render_frame(', 'def render_pieces(') + '    return pieces\n',
     rsa.__dict__)
render_pieces = rsa.render_pieces

html = open(HTML, encoding='utf-8').read()
DATA = json.loads(re.search(r'const DATA = (\{.*?\});\n/\*@@END\*/', html, re.S).group(1))
A = os.path.join(ROOT, 'assets')
os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT):
    if f.endswith('.png'): os.remove(os.path.join(OUT, f))

# game state -> APK clip, per rig family (pets: Big_*, farm animals: Hungry/Grow/Harvest, dogs/cats, the farmer)
FAMILIES = [
    ({'idle': 'Big_Idle_1', 'busy': 'Big_Sleep', 'ready': 'Big_Caress', 'walk': 'Big_Walk'}),
    ({'idle': 'Hungry', 'busy': 'Grow', 'ready': 'Harvest', 'walk': 'Walk'}),
    ({'idle': 'Idle', 'busy': 'Sleep', 'ready': 'Eat', 'walk': 'Walk'}),
    ({'idle': 'Idle', 'walk': 'Walk', 'ready': 'Cheer'}),
    ({'idle': 'Empty', 'busy': 'Go_1', 'ready': 'FullLoad'}),                      # delivery truck
    ({'idle': 'stay_empty', 'busy': 'move_go_south', 'ready': 'stay_harvest'}),     # cargo ship
]
targets = [(a['id'], a['src']) for a in DATA['animals']] + [(h['id'], h['src']) for h in DATA['houses']] + [('farmer', 'Girl'), ('truck', 'Truck'), ('ship', 'Theship')]

FPS, MAX_FRAMES, HEIGHT = 12.0, 16, 120   # ponytail: 16 frames @ 120px keeps strips small; raise for smoother clips
manifest = {}
for gid, name in targets:
    paths = [os.path.join(A, name + ext) for ext in ('.atlas', '.png', '.json')]
    if not all(os.path.exists(p) for p in paths): continue
    try:
        page = Image.open(paths[1]).convert('RGBA'); skel = json.load(open(paths[2], encoding='utf-8'))
        regions = parse_atlas(rsa.Path(paths[0]))
    except Exception as e:
        print('skip', name, e); continue
    anims = skel.get('animations') or {}
    fam = next((f for f in FAMILIES if all(v in anims for k, v in f.items() if k in ('idle', 'walk'))), None)
    if not fam: continue
    skins = get_skins(skel); order = [rsa.Bone(bd) for bd in skel.get('bones', [])]; bones = {b.name: b for b in order}
    clips = {}
    for state, clip in fam.items():
        if clip not in anims: continue
        anim = anims[clip]; dur = min(rsa.anim_duration(anim), 4.0)
        n = max(4, min(MAX_FRAMES, int(round(dur * FPS))))
        frames = []
        for i in range(n):   # loop-friendly sampling: never repeat the first pose at the end
            pcs = render_pieces(page, regions, skel, bones, order, skins, anim, i / n * dur, 2.4)
            if pcs: frames.append(pcs)
        if frames: clips[state] = (frames, dur)
    if 'idle' not in clips: continue
    # one canvas for every frame of every clip, anchored at the skeleton root -> no jitter, no size jumps
    pts = [(px - im.width / 2, px + im.width / 2, py - im.height / 2, py + im.height / 2)
           for fr, _ in clips.values() for pcs in fr for _, im, px, py in pcs]
    minx, maxx = min(p[0] for p in pts), max(p[1] for p in pts)
    miny, maxy = min(p[2] for p in pts), max(p[3] for p in pts)
    W, H = int(maxx - minx) + 4, int(maxy - miny) + 4
    if W > 1800 or H > 1800: continue
    k = HEIGHT / H; fw, fh = max(1, round(W * k)), HEIGHT
    entry = {'w': fw, 'h': fh, 'anims': {}}
    for state, (frames, dur) in clips.items():
        strip = Image.new('RGBA', (fw * len(frames), fh), (0, 0, 0, 0))
        for i, pcs in enumerate(frames):
            canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            for _, im, px, py in sorted(pcs, key=lambda p: p[0]):
                canvas.alpha_composite(im, (max(0, int(px - minx - im.width / 2) + 2), max(0, int(maxy - py - im.height / 2) + 2)))
            strip.alpha_composite(canvas.resize((fw, fh), Image.LANCZOS), (i * fw, 0))
        fn = f'{gid}_{state}.png'
        try: strip.quantize(colors=256, method=Image.FASTOCTREE).save(os.path.join(OUT, fn), optimize=True)
        except Exception: strip.save(os.path.join(OUT, fn), optimize=True)
        entry['anims'][state] = {'n': len(frames), 'd': round(dur, 3)}
    manifest[gid] = entry

block = '/*@@ANIM*/\nconst ANIM = ' + json.dumps(manifest, separators=(',', ':')) + ';\n/*@@ANIMEND*/'
if '/*@@ANIM*/' not in html: sys.exit('marker /*@@ANIM*/ not found')
html = re.sub(r'/\*@@ANIM\*/.*?/\*@@ANIMEND\*/', lambda m: block, html, flags=re.S)
open(HTML, 'w', encoding='utf-8').write(html)
size = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
print(f'animated: {len(manifest)} characters, {sum(len(e["anims"]) for e in manifest.values())} clips, {size/1e6:.1f} MB')
print('characters:', sorted(manifest))
