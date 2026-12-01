#!/usr/bin/env python3
"""Pick the real game art for every entity and write trimmed icons to game/art/.

Usage:  python3 game/tools/build_art.py assets game/index.html game/art

Sources (best first): explicit overrides -> sprite-sheet frames named by APK id
(shopSpeIcon, the surviving top strip of item_icons) -> assembled pet portraits
(assets/scene/characters) -> loose APK pngs matched by name -> repo scene art.
Spine atlas pages (a .png with a sibling .atlas) are parts, not pictures: skipped.
Writes the list of available keys between /*@@ART*/ and /*@@ARTEND*/ in index.html;
the game falls back to emoji for anything without art.
"""
import sys, os, re, json, zlib, struct
from PIL import Image

A, HTML, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
html = open(HTML, encoding='utf-8').read()
DATA = json.loads(re.search(r'const DATA = (\{.*?\});\n/\*@@END\*/', html, re.S).group(1))
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())

def ok_png(p):
    try:
        im = Image.open(p); im.load(); return im.convert('RGBA')
    except Exception:
        return None

# ---------- loose images, indexed by normalized name (+ common suffixes stripped) ----------
PAGES = set()
for f in os.listdir(A):
    if f.endswith('.atlas'):
        PAGES.update(l.strip() for l in open(os.path.join(A, f), encoding='utf-8', errors='ignore') if l.strip().endswith('.png'))
def usable(im):   # reject blank / near-empty images (UI masks, glows)
    if im is None: return None
    bb = im.getbbox()
    if not bb or (bb[2]-bb[0]) < 24 or (bb[3]-bb[1]) < 24: return None
    a = im.crop(bb).getchannel('A'); cov = sum(1 for v in a.getdata() if v > 40) / (a.width * a.height)
    return im if cov >= 0.08 else None
SUFFIX = re.compile(r'(_\d+_SW|_SW|-\d+|_float|_basemc|_frontmc|_\d+)$')
loose = {}   # key -> path
def index(dirpath, prio):
    for f in sorted(os.listdir(dirpath)):
        if not f.endswith('.png'): continue
        stem = f[:-4]
        if (dirpath == A and f in PAGES) or os.path.exists(os.path.join(dirpath, stem + '.atlas')): continue   # spine page
        keys = {norm(stem)}; s = stem
        while SUFFIX.search(s): s = SUFFIX.sub('', s); keys.add(norm(s))
        for k in keys:
            if k and (k not in loose or loose[k][1] > prio): loose[k] = (os.path.join(dirpath, f), prio)
index(os.path.join(A, 'scene'), 3)
index(A, 2)
index(os.path.join(A, 'scene', 'characters'), 1)   # assembled portraits beat loose parts

# ---------- sprite frames from TexturePacker plists ----------
def frames(plist):
    t = open(os.path.join(A, plist)).read(); out = {}
    for name, body in re.findall(r'<key>([^<]+\.png)</key>\s*<dict>(.*?)</dict>', t, re.S):
        fr = re.search(r'<key>frame</key>\s*<string>\{\{(\d+),(\d+)\},\{(\d+),(\d+)\}\}', body)
        if fr: out[name[:-4]] = tuple(map(int, fr.groups())) + (bool(re.search(r'<key>rotated</key>\s*<true/>', body)),)
    return out
def ccz_rgba(path, w, h):
    """Decode a .pvr.ccz (zlib'd PVRv2 RGBA8888). Returns the rows that survived the damaged download."""
    d = open(path, 'rb').read(); o = zlib.decompressobj(); raw = bytearray(); pos = 16
    hole = d.find(bytes(4096), 16)               # broken download zero-filled 256KB chunks
    if hole > 0: d = d[:hole]
    try:
        while pos < len(d): raw += o.decompress(d[pos:pos + 4096]); pos += 4096
    except zlib.error: pass
    rows = min(h, (len(raw) - 52) // (w * 4))
    if rows < h: rows = max(0, rows - 8)          # margin: zlib emits a little garbage before it notices
    return Image.frombytes('RGBA', (w, rows), bytes(raw[52:52 + rows * w * 4])), rows
def cut(sheet, rows, fr):
    x, y, w, h, rot = fr
    if rot: w, h = h, w
    if y + h > rows: return None
    im = sheet.crop((x, y, x + w, y + h))
    return im.rotate(90, expand=True) if rot else im
sheets = {}
for plist, tex, size in [('shopSpeIcon.plist', 'shopSpeIcon.pvr.ccz', None), ('item_icons.plist', 'item_icons.pvr.ccz', None),
                         ('seed.plist', 'seed.png', None)]:
    fr = frames(plist)
    if tex.endswith('.ccz'):
        w, h = map(int, re.search(r'<key>size</key>\s*<string>\{(\d+),(\d+)\}', open(os.path.join(A, plist)).read()).groups())
        sheet, rows = ccz_rgba(os.path.join(A, tex), w, h)
    else:
        sheet = ok_png(os.path.join(A, tex)); rows = sheet.size[1]
    sheets[plist] = {k: im for k, im in ((k, cut(sheet, rows, f)) for k, f in fr.items()) if im is not None}
spe, icons, seeds = sheets['shopSpeIcon.plist'], sheets['item_icons.plist'], sheets['seed.plist']

# ---------- explicit picks where names don't line up ----------
FISH_SRC = {'perch': 'diaoyu_fish1-1', 'sunfish': 'diaoyu_fish2-1', 'trout': 'diaoyu_fish3-1', 'catfish': 'diaoyu_fish4-1',
            'salmon': 'diaoyu_fish5-1', 'minnow': 'diaoyu_fish6-1', 'kingcarp': 'Boss_fish1-1', 'goldenkoi': 'Boss_fish2-1'}
TREE_ALIAS = {'tealeaf': 'tea', 'walnuts': 'walnut', 'coffeebeans': 'coffee', 'citruslimon': 'citruslimon', 'dates': 'date'}
EXPLICIT = {  # key -> loose image stem
    **FISH_SRC, 'greenticket': 'TicketBtnSp',
    # UI + feature art
    'ui_coin': 'recharge_coin0', 'ui_cash': 'recharge_cash0', 'ui_xp': 'star', 'mine': 'Mine_Open_1_SW', 'well': 'WishWell',
    'lottery': 'SlotMachine_1_SW', 'box': 'GiftBox_1_SW', 'pond': 'WishingPond', 'house': 'DogHouse_1_SW',
    # decorations (game's own DECOR ids -> real decoration art)
    'fountain': 'FountainPool', 'flowerbed': 'FlowerPot_1_SW', 'gnome': 'WheelbarrowFlower_1_SW', 'statue': 'PigStatue_1_SW',
    # events
    'ev_christmas': 'ChristmasSantaClaus_1_SW', 'ev_football': 'FootballStatue_1_SW', 'ev_halloween': 'WSJ_Witch',
    'ev_thanksgiving': 'TurkeyStatue_1_SW',
    # small features: monkey, peddler, circus box, withered tree, revive, login calendar
    'monkey': 'monkey', 'peddler': 'Peddler', 'peddlercart': 'PeddlersBox_1_SW', 'circusbox': 'Circusboxdis',
    'wither': 'Wither_SW', 'revive': 'fruitrevive', 'login': 'SevenRewardBg',
    # map scenery (decorative only)
    'sc_tree': 'specialTree', 'sc_bush': 'tree', 'sc_bush2': 'apple_tree', 'sc_hay': 'YellowHaystack_1_SW',
    'sc_hay2': 'GreenHaystack_1_SW', 'sc_hay3': 'FreshHay_1_SW', 'sc_mailbox': 'MailBox_1_SW', 'sc_board': 'Board_1_SW',
    'sc_barrow': 'WheelbarrowFlower_1_SW', 'sc_pot': 'FlowerPot_1_SW', 'sc_stone': 'SmallStone_1_SW', 'sc_garden': 'garden',
}
def loose_img(stem):
    for d in (A, os.path.join(A, 'scene', 'characters'), os.path.join(A, 'scene')):
        p = os.path.join(d, stem + '.png')
        if os.path.exists(p) and not (d == A and stem + '.png' in PAGES) and not os.path.exists(os.path.join(d, stem + '.atlas')):
            im = ok_png(p)
            if im: return im
    return None
def by_name(*keys):
    for k in keys:
        if k in loose:
            im = ok_png(loose[k][0])
            if im: return im
    return None
def tree(cid, stage):
    alias = TREE_ALIAS.get(cid, cid)
    pat = re.compile(rf'^{alias}[a-z]*tree_{stage}$' if stage != 'base' else rf'^{alias}[a-z]*tree$', re.I)
    for f in sorted(os.listdir(A)):
        if f.endswith('.png') and pat.match(f[:-4]):
            im = ok_png(os.path.join(A, f))
            if im: return im
    return None

# ---------- resolve every entity ----------
want = {}   # key -> image
def put(key, im):
    im = usable(im)
    if im is not None and key not in want: want[key] = im
for key, stem in EXPLICIT.items(): put(key, loose_img(stem))
for g, v in DATA['goods'].items():
    x = v.get('x')
    if x and x + '_spe' in spe: put(g, spe[x + '_spe'])
    elif x and x in icons: put(g, icons[x])
    if g not in ('mask', 'float', 'fan', 'paste', 'cage'): put(g, by_name(g))
CHAR = os.path.join(A, 'scene', 'characters')
for a in DATA['animals']:
    p = os.path.join(CHAR, a['src'] + '.png')
    if os.path.exists(p): put(a['id'], ok_png(p))
for h in DATA['houses']:
    put(h['id'], by_name(norm(h['src']), h['id'])); put(h['id'], icons.get(h['x']))
for fid, f in DATA['factories'].items():
    put(fid, icons.get(f['x']))
for o in DATA['obstacles']:
    put(o['id'], by_name(o['id']))

# Animated buildings/pets ship as Spine data (json + atlas of parts). Reuse the repo's
# assembler (assemble_characters.py) to pose them into one picture.
sys.path.insert(0, os.path.dirname(os.path.abspath(A)))
try:
    import assemble_characters as _ac
    # drop the APK's level badge (gold crown) baked into building animations
    _ac.SKIP_NAME_RE = re.compile(r'(effect|particle|sd_|food2|tongue2|ceye|crown|jixiang)', re.I)
    from assemble_characters import assemble_spine
except Exception as e:
    assemble_spine = None; print('spine assembler unavailable:', e)
if assemble_spine:
    todo = [(f['src'], fid) for fid, f in DATA['factories'].items()] + [(a['src'], a['id']) for a in DATA['animals']]
    todo += [(stem.split('-')[0], key) for key, stem in EXPLICIT.items()] + \
            [(n, g) for g, n in (('littlenets','LittleNets'),('ordinarynets','OrdinaryNets'),('luxurynets','LuxuryNets'))]
    for src, key in todo:
        if key not in want and os.path.exists(os.path.join(A, src + '.json')):
            try: put(key, assemble_spine(src))
            except Exception as e: print('spine failed', src, e)
for fid, f in DATA['factories'].items():   # last resort: repo scene art
    put(fid, by_name(norm(f['src']), fid))
if assemble_spine and os.path.exists(os.path.join(A, 'CircusBuilding.json')):
    try: put('circus', assemble_spine('CircusBuilding'))
    except Exception as e: print('spine failed CircusBuilding', e)

# seasonal events: decorations (flat *_1_SW art, else assembled spine) + currency icons
CUR_SRC = {'christmasbells': 'christIcon1', 'giftcard': 'thanksLetterGiftCard'}
for eid, ev in DATA.get('events', {}).items():
    cur = ev['currency']
    if cur in CUR_SRC: put(cur, loose_img(CUR_SRC[cur]))
    for src, key in [(it['src'], it['id']) for it in ev['shop'] if it['kind'] == 'decor'] + [('football_ball', 'football')]:
        put(key, loose_img(src + '_1_SW') or loose_img(src))
        if key not in want and assemble_spine and os.path.exists(os.path.join(A, src + '.json')):
            try: put(key, assemble_spine(src))
            except Exception as e: print('spine failed', src, e)
for c in DATA['crops']:
    if c['tree']:
        put(c['id'], tree(c['id'], '3_fruit_3') or tree(c['id'], 'base'))
        put(c['id'] + '_young', tree(c['id'], '1_fruit_0') or tree(c['id'], 'base'))
        put(c['id'] + '_wither', tree(c['id'], 'Wither_SW'))
for pz in DATA.get('puzzles', []):   # jigsaw pictures, kept large for the puzzle board
    put('puzzle_' + pz['x'], loose_img(pz['x'] + 'puzzle'))


# ---------- write trimmed, size-capped icons ----------
MAX = 128
for f in os.listdir(OUT):
    if f.endswith('.png'): os.remove(os.path.join(OUT, f))
for key, im in want.items():
    bb = im.getbbox()
    if bb: im = im.crop(bb)
    im.thumbnail((MAX, MAX), Image.LANCZOS)
    im.save(os.path.join(OUT, key + '.png'), optimize=True)
# ---------- big versions for the farm map (buildings, decor, features, ground) ----------
MAP_OUT = os.path.join(OUT, 'map'); os.makedirs(MAP_OUT, exist_ok=True)
for f in os.listdir(MAP_OUT):
    if f.endswith('.png'): os.remove(os.path.join(MAP_OUT, f))
map_src = dict(want)
map_src['home'] = usable(loose_img('HomeHouse_1_SW'))
map_src['plotland'] = usable(loose_img('CropLand_1_SW'))
map_keys = set(DATA['factories']) | {d for d in ('fountain', 'flowerbed', 'gnome', 'statue')} | \
           {it['id'] for ev in DATA.get('events', {}).values() for it in ev['shop'] if it['kind'] == 'decor'} | \
           {'mine', 'well', 'lottery', 'pond', 'house', 'home', 'plotland', 'circus', 'peddlercart'} | \
           {k for k in EXPLICIT if k.startswith('sc_')} | \
           {'puzzle_' + pz['x'] for pz in DATA.get('puzzles', [])}
map_written = []
for key in sorted(map_keys):
    im = map_src.get(key)
    if im is None: continue
    bb = im.getbbox()
    if bb: im = im.crop(bb)
    im.thumbnail((320, 320), Image.LANCZOS); im.save(os.path.join(MAP_OUT, key + '.png'), optimize=True)
    map_written.append('map/' + key)
# species paddocks: ground layer + front fence, same width & bottom -> never trimmed (they must stay aligned)
for art_key, stem in (('cow', 'Cow_House'), ('goat', 'Goat_House'), ('pig', 'Pig_House'), ('swan', 'Swan_House')):
    for layer in ('base', 'front'):
        im = loose_img(f'{stem}_{layer}mc')
        if im is None: continue
        im = im.copy(); im.thumbnail((360, 360), Image.LANCZOS)
        im.save(os.path.join(MAP_OUT, f'past_{art_key}_{layer}.png'), optimize=True); map_written.append(f'map/past_{art_key}_{layer}')
# decoration catalog (+ collection statues): flat *_1_SW art, plain png, or assembled spine; palette PNGs to stay small
for did, d in DATA.get('decor', {}).items():
    im = usable(loose_img(d['src'] + '_1_SW') or loose_img(d['src']))
    if im is None and assemble_spine and os.path.exists(os.path.join(A, d['src'] + '.json')):
        try: im = usable(assemble_spine(d['src']))
        except Exception: im = None
    if im is None: continue
    bb = im.getbbox(); im = im.crop(bb) if bb else im; im.thumbnail((240, 240), Image.LANCZOS)
    try: im.quantize(colors=256, method=Image.FASTOCTREE).save(os.path.join(MAP_OUT, did + '.png'), optimize=True)
    except Exception: im.save(os.path.join(MAP_OUT, did + '.png'), optimize=True)
    map_written.append('map/' + did)
grass = ok_png(os.path.join(A, 'newgrass.png'))        # tiling texture: keep as-is
if grass: grass.save(os.path.join(MAP_OUT, 'grass.png'), optimize=True); map_written.append('map/grass')
print('map art:', len(map_written))

keys = sorted(want) + sorted(map_written)
block = '/*@@ART*/\nconst ART = new Set(' + json.dumps(keys) + ');\n/*@@ARTEND*/'
if '/*@@ART*/' not in html: sys.exit('marker /*@@ART*/ not found')
html = re.sub(r'/\*@@ART\*/.*?/\*@@ARTEND\*/', lambda m: block, html, flags=re.S)
open(HTML, 'w', encoding='utf-8').write(html)

def cover(ids): return f"{sum(1 for i in ids if i in want)}/{len(ids)}"
print('art written:', len(keys), '| goods', cover(DATA['goods']), '| animals', cover([a['id'] for a in DATA['animals']]),
      '| factories', cover(DATA['factories']), '| houses', cover([h['id'] for h in DATA['houses']]),
      '| obstacles', cover([o['id'] for o in DATA['obstacles']]),
      '| crops', cover([c['id'] for c in DATA['crops']]),
      '| ui/feature', cover([k for k in EXPLICIT if not k in FISH_SRC]))
print('missing factories:', [f for f in DATA['factories'] if f not in want])
print('missing animals:', [a['id'] for a in DATA['animals'] if a['id'] not in want])
