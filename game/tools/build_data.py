#!/usr/bin/env python3
"""Generate the game's DATA block from the APK's database.local.xml.

Usage:  python3 -I game/tools/build_data.py game/data/database.local.xml game/index.html

Rewrites everything between /*@@DATA*/ and /*@@END*/ in index.html.
Only recipes whose inputs are all producible in-game are kept (fixed-point),
so nothing in the UI is a dead end. Re-run after editing the XML or maps below.
"""
import sys, re, json, xml.etree.ElementTree as ET

xml_path, html_path = sys.argv[1], sys.argv[2]
raw = open(xml_path, encoding='utf-8').read()
raw = re.sub(r'<happyfarm:database[^>]*>', '<db>', raw).replace('</happyfarm:database>', '</db>')
root = ET.fromstring(raw)
ITEMS = {e.get('id'): e for e in root.iter('Item')}
BLDS = {e.get('id'): e for e in root.iter('Building')}
ANIMS = {e.get('id'): e for e in root.iter('Animal')}

def num(e, k, d=0):
    v = e.get(k)
    try: return int(float(v)) if v not in (None, '') else d
    except ValueError: return d
# APK fish have no English names (diaoyu = "fishing"); these labels are ours.
GID_FIX = {'diaoyu_fish1':'perch','diaoyu_fish2':'sunfish','diaoyu_fish3':'trout','diaoyu_fish4':'catfish',
  'diaoyu_fish5':'salmon','diaoyu_fish6':'minnow','Boss_fish1':'kingcarp','Boss_fish2':'goldenkoi','Bangzhu':'pearloyster'}
SPECIAL = {'100020': 'cash', '100021': 'coins'}   # recipe inputs paid in currency, not goods
def gid(xml_id):                      # stable game id from the item's name
    n = ITEMS[xml_id].get('name')
    return GID_FIX.get(n) or re.sub(r'[^a-z0-9]', '', n.lower())
def key_of(xml_id):
    return SPECIAL.get(xml_id) or (gid(xml_id) if xml_id in ITEMS else None)

# ---------- display names + icons (ponytail: emoji until real art is wired) ----------
NAME_FIX = {'Citruslimon':'Lemon','Coco':'Cocoa','Lupulus':'Hops','Mintgrass':'Mint','Cane':'Sugarcane',
  'teaLeaf':'Tea Leaf','DuoShi':'Toast Stack','PizzaTrue':'Deluxe Pizza','Nucleolusbread':'Nut Bread',
  'Diamondring':'Diamond Ring','ChocolateStrawBreey':'Choc Strawberry','freeRanAnifeed':'Pet Feed',
  'Whitealpacafibre':'Alpaca Fibre','Rabbithair':'Rabbit Hair','HorseHair':'Horse Hair','BloodBMW':'Akhal Horse',
  'Hanoverian':'Hanoverian Horse','Whitealpaca':'White Alpaca','Modernalpaca':'Modern Alpaca','GoatMilk':'Goat Milk',
  'Datesplumtarts':'Date Plum Tart','Walnutcake':'Walnut Cake','SharpPickaxes':'Pickaxe','BaconEgg':'Bacon & Egg',
  'Roastedham':'Roast Ham','Sugus':'Fruit Chews','Bangzhu':'Pearl Oyster','IcecreamMilk':'Ice-cream Milk',
  'BBQGrill':'BBQ Grill','JewelryFang':'Jewelry Workshop','Bait_machine':'Bait Machine',
  'diaoyu_fish1':'Perch','diaoyu_fish2':'Sunfish','diaoyu_fish3':'Trout','diaoyu_fish4':'Catfish','diaoyu_fish5':'Salmon',
  'diaoyu_fish6':'Minnow','Boss_fish1':'King Carp','Boss_fish2':'Golden Koi','fishWorkShop':'Fish Workshop',
  'SeafoodProcessingMachines':'Seafood Kitchen','NetProcessingMachine':'Net Maker','LittleNets':'Little Net',
  'OrdinaryNets':'Ordinary Net','LuxuryNets':'Luxury Net','BarbedWire':'Fish Hook','again':'Spin Ticket',
  'WSJ_Pumpkins1':'Pumpkin Pile','WSJ_Pumpkins2':"Jack-o'-Lanterns",'WSJ_Ghost':'Spooky Ghost','WSJ_Witch':'Witch',
  'ChristmasColorfulTree':'Christmas Tree','ChristmasColorfulTree1':'Christmas Tree (Red)','ChristmasColorfulTree2':'Christmas Tree (Gold)',
  'football_ball':'Football','football_rail':'Football Rail','color_football_lamp':'Football Lamp','football_flower':'Football Flowers',
  'football_popcorn':'Football Popcorn','brazil_beer':'Brazil Beer','football_fan_head':'Fan Head',
  'football_jersey':'Football Jersey','brazil_barbecue':'Brazil Barbecue','gear':'Gear','GreenTicket':'Green Ticket','BlueTicket':'Blue Ticket','PinkTicket':'Pink Ticket','GoldTicket':'Gold Ticket'}
BLD_ICON = {'Bakery':'🥖','FeedMill':'🏭','Dairy':'🧀','SugarMill':'🍬','PopcornPot':'🍿','BBQGrill':'🍖',
  'BeerMaker':'🍺','CageMaker':'🪤','PieOven':'🥧','Hive':'🐝','Loom':'🧶','CakeOven':'🎂','StapleMaker':'🥣',
  'PerfumeMaker':'🧴','CandyMaker':'🍭','Smelter':'🔥','SweetMaker':'🍮','IceCreamMaker':'🍦','Bait_machine':'🪱',
  'JewelryFang':'💍','FruitJuice':'🧃','RelaxRoom':'☕','ChocolateFountain':'🍫'}
def pretty(n):
    if n in NAME_FIX: return NAME_FIX[n]
    n = n.replace('_', ' ')
    n = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', n)
    n = re.sub(r'food$', ' Food', n)
    return n[:1].upper() + n[1:]

ICON = {'wheat':'🌾','corn':'🌽','carrot':'🥕','soybean':'🫛','cane':'🎋','lavender':'💜','pumpkin':'🎃','rose':'🌹',
  'lupulus':'🌿','capsicum':'🌶️','tomato':'🍅','strawberry':'🍓','mintgrass':'🌱','potato':'🥔','cactus':'🌵',
  'sunflower':'🌻','apple':'🍎','raspberry':'🫐','cherry':'🍒','blackberry':'🫐','citruslimon':'🍋','grape':'🍇',
  'coco':'🥥','plum':'🍑','walnuts':'🌰','dates':'🌴','pineapple':'🍍','pitaya':'🐉','coffeebeans':'☕',
  'mushroom':'🍄','tealeaf':'🍵','egg':'🥚','milk':'🥛','bacon':'🥓','wool':'🧶','feather':'🪶','goatmilk':'🍼',
  'ham':'🍖','whitealpacafibre':'🧵','rabbithair':'🐇','horsehair':'🐴','axe':'🪓','saw':'🪚','explosive':'🧨',
  'bomb':'💣','shovel':'⛏️','nail':'📌','screw':'🔩','plank':'🪵','wood':'🪵','bolt':'🔩','tape':'🩹','seal':'📜',
  'certificate':'📄','sharppickaxes':'⛏️','silverore':'🪨','goldore':'🟡','platinumore':'⚪','silverbar':'🥈',
  'goldbar':'🥇','platinumbar':'💿','chick':'🐤','cow':'🐄','pig':'🐖','sheep':'🐑','goat':'🐐','swan':'🦢',
  'yellowpig':'🐷','blackpig':'🐗','whiterabbit':'🐇','grayrabbit':'🐰','bloodbmw':'🐎','hanoverian':'🏇',
  'whitealpaca':'🦙','modernalpaca':'🦙','bread':'🍞','cookies':'🍪','popcorn':'🍿','pizza':'🍕','pizzatrue':'🍕',
  'hamburger':'🍔','cheese':'🧀','butter':'🧈','cream':'🍶','beer':'🍺','ale':'🍺','cocktail':'🍸','sweater':'🧥',
  'gloves':'🧤','scarf':'🧣','snowboots':'🥾','mask':'🎭','fan':'🪭','diamondring':'💍','chocolate':'🍫',
  'caramel':'🍮','tortillas':'🫓','baconegg':'🍳','cage':'🪤',
  'perch':'🐟','sunfish':'🐠','trout':'🐟','catfish':'🐡','salmon':'🐟','minnow':'🐟','kingcarp':'🦈','goldenkoi':'🎏',
  'scallop':'🐚','clams':'🦪','pearloyster':'🦪','crayfish':'🦞','crab':'🦀','tortoise':'🐢','sashimi':'🍣',
  'littlenets':'🥅','ordinarynets':'🥅','luxurynets':'🥅','barbedwire':'🪝','float':'🎈','rope':'🪢','pearl':'⚪',
  'greenticket':'🎫','blueticket':'🎟️','pinkticket':'🎫','goldticket':'🏅','again':'🎰','gear':'⚙️',
  'featherturkey':'🪶','swan':'🦢'}
BLD_ICON.update({'fishWorkShop':'🍣','SeafoodProcessingMachines':'🦞','NetProcessingMachine':'🥅'})
KEYWORD = [('crown','👑'),('juice','🧃'),('wine','🍷'),('perfume','🧴'),('honey','🍯'),('icecream','🍦'),('popsicle','🍦'),
  ('cream','🍦'),('candy','🍬'),('sugar','🍬'),('syrup','🍯'),('cake','🍰'),('cupcake','🧁'),('pie','🥧'),
  ('tart','🥧'),('bread','🍞'),('biscuit','🍪'),('scone','🥐'),('paste','🥣'),('jelly','🍮'),('yogurt','🥛'),
  ('quiche','🥧'),('popcorn','🍿'),('food','🥫'),('feed','🥫'),('brooch','📿'),('necklace','📿'),
  ('earing','💎'),('bracelet','📿'),('ring','💍'),('hat','🧢'),('bag','👜'),('shawl','🧣'),('lure','🪱'),
  ('macchiato','☕'),('mocha','☕'),('milk','🥛'),('tomato','🍅'),('potato','🥔'),('ham','🍖'),('meat','🍖'),
  ('envelope','✉️'),('chocolate','🍫'),('apple','🍎'),('strawbre','🍓')]
def icon(xml_id):
    g = gid(xml_id)
    if g in ICON: return ICON[g]
    for k, v in KEYWORD:
        if k in g: return v
    return '📦'

def grid(e, default=(4, 4)):   # APK footprint "5_4" -> [5, 4] (map cells)
    g = [int(x) for x in re.findall(r'\d+', e.get('grid') or '')] if e is not None else []
    return [g[0], g[1] if len(g) > 1 else g[0]] if g else list(default)
def maxsell(e): return num(e, 'maxsell_coin') or num(e, 'sell_coin') or 1

# ---------- levels: levelupexp is the cumulative XP threshold ----------
# ponytail: read as cumulative (xp to next = thr[n]-thr[n-1]); per-level reading would make L20 ~5x slower.
levels = [None]; prev = 0
for e in sorted(root.iter('Level'), key=lambda e: int(e.get('id'))):
    thr = num(e, 'levelupexp'); coins = cash = 0; items = {}
    for part in (e.get('reward') or '').split(','):
        if ':' in part:
            k, q = part.split(':')
            if k == '100021': coins += int(q)
            elif k == '100020': cash += int(q)
    for part in (e.get('rewardItem') or '').split(','):
        if ':' in part:
            k, q = part.split(':')
            if k in ITEMS: items[gid(k)] = items.get(gid(k), 0) + int(q)
    levels.append({'xp': max(1, thr - prev), 'coins': coins, 'cash': cash, 'items': items, 'c2c': num(e, 'cashtocoin', 5)})
    prev = thr
levels[-1]['xp'] = 0  # max level

goods, producible = {}, set()
def add_good(xml_id, unlock=1, **extra):
    e = ITEMS[xml_id]; g = gid(xml_id)
    if g not in goods:
        goods[g] = {'x': xml_id, 'name': pretty(e.get('name')), 'ico': icon(xml_id), 'sell': maxsell(e),
                    'unlock': max(1, num(e, 'unlock_level', unlock) or unlock),
                    'weight': num(e, 'order_weight', 50)}
    goods[g].update(extra)
    if e.get('peddlerChoose') == '0': goods[g]['noPeddler'] = True
    return g

# ---------- crops (seeds) + fruit trees (perennial) ----------
crops = []
for xid, e in ITEMS.items():
    if e.get('type') != 'crop': continue
    tree = e.get('data_type') == 'fruit'
    grow = num(e, 'second_to_output') if tree else (num(e, 'grow_second') or num(e, 'second_to_output'))
    if not grow: continue  # e.g. Banana: no grow time -> not plantable
    g = add_good(xid)
    yld = (1 if tree else 2) * max(1, num(e, 'output_count', 1))  # ponytail: crops yield 2 per harvest
    tb = BLDS.get(e.get('map_item_id')) if tree else None
    chop = {'chop': gid(tb.get('input_id')), 'chopExp': num(tb, 'output_exp', 5)} if tb is not None and tb.get('input_id') in ITEMS else {}
    crops.append({**chop, 'id': g, 'name': goods[g]['name'], 'ico': goods[g]['ico'], 'cost': num(e, 'coin_cost'),
                  'grow': grow, 'exp': max(1, num(e, 'output_exp', 1)), 'unlock': goods[g]['unlock'],
                  'sell': goods[g]['sell'], 'yield': yld, 'tree': tree,
                  **({'cycle': [int(x) for x in tb.get('harvest_cycle').split(',')]} if tb is not None and tb.get('harvest_cycle') else {})})
    producible.add(g)
crops.sort(key=lambda c: (c['tree'], c['unlock'], c['cost']))

# ---------- animals: livestock, store pets, breed-only pets (zoo), crowns ----------
def aid(e): return re.sub(r'[^a-z0-9]', '', e.get('name').lower())
def cost_map(s):  # "100030:3,100026:2" -> {gid: qty}
    return {gid(k): int(q) for k, q in (p.split(':') for p in (s or '').split(',') if ':' in p) if k in ITEMS}
CROWN = {e.get('name')[:-len('_crown')]: xid for xid, e in ITEMS.items() if e.get('type') == 'crown'}
BREED_ICO = {'pig': '🐷', 'rabbit': '🐰', 'horse': '🐴', 'alpaca': '🦙', 'turkey': '🦃'}
animals, ANIM_GID = [], {}
for xid, e in ANIMS.items():
    st = e.get('in_store'); out = (e.get('output') or '').split(':')[0]; breed = (e.get('breed') or '').lower() or None
    if e.get('name').startswith('notOnline') or not out or out not in ITEMS: continue   # dog/cat -> pet houses
    if not breed and (st not in ('1', '2') or (st == '1' and e.get('pet') == '1')): continue
    feed = e.get('input_id')
    if feed not in ITEMS: continue
    p = add_good(out, num(e, 'unlock_level', 1)); producible.add(p)
    goods[p]['unlock'] = min(goods[p]['unlock'], max(1, num(e, 'unlock_level', 1)))  # earliest animal that makes it
    tickets = cost_map(e.get('ticket_cost')) if e.get('buy_method') == 'ticket' else {}
    exchange = {gid(k): int(q) for k, q in (p2.split(':') for p2 in (e.get('exchange') or '').split('|') if ':' in p2) if k in ITEMS}
    crown = gid(CROWN[e.get('name')]) if e.get('name') in CROWN else None
    if crown:
        add_good(CROWN[e.get('name')], 1, intermediate=True, weight=0); producible.add(crown)
    i = aid(e); ANIM_GID[xid] = i
    animals.append({'id': i, 'x': xid, 'src': e.get('name'), 'name': pretty(e.get('name')), 'ico': ICON.get(i) or BREED_ICO.get(breed, '🐾'),
                    'cost': 0 if tickets else num(e, 'coin_cost'), 'tickets': tickets,
                    'grow': num(e, 'grow_second'), 'exp': max(1, num(e, 'output_exp', 1)),
                    'unlock': max(1, num(e, 'unlock_level', 1)), 'feed': gid(feed), 'pet': bool(breed) or st == '2',
                    'breed': breed, 'buyable': st in ('1', '2') and num(e, 'coin_cost') < 1000000,
                    'exchange': exchange, 'charm': num(e, 'unlock_charmLevel'), 'care': max(1, num(e, 'care_value', 1)),
                    'needFeed': num(e, 'need_feed', 20) if breed else 0, 'crown': crown,
                    'sellCost': num(e, 'sell_cost') or num(e, 'coin_cost') // 2, 'mateLevel': num(e, 'mate_level'),
                    'produce': {'id': p, 'ico': goods[p]['ico'], 'name': goods[p]['name'], 'sell': goods[p]['sell']}})
animals.sort(key=lambda a: (a['pet'], not a['buyable'], a['unlock'], a['cost']))

# ---------- livestock houses: species pastures with capacity, built in tiers ----------
# Animal step_by "6,5,50|15,10,600|28,15,2200": from Lv6 own up to 5 (next one costs 50), from Lv15 up to 10 (600)...
# Building step_by "6,1,20|15,2,200|28,3,10000": from Lv6 build house #1 (20 coins), Lv15 house #2 (200)...
def tiers(sv, keys):
    return [dict(zip(keys, map(int, t.split(',')))) for t in (sv or '').split('|') if t.count(',') == 2]
PAST_ART = {'chick': 'cow', 'cow': 'cow', 'pig': 'pig', 'sheep': 'goat', 'goat': 'goat', 'swan': 'swan'}  # sheep/chick art missing in APK
pastures, livestock = {}, {}
for b in BLDS.values():
    if b.get('type') != 'pasture' or b.get('input_id') not in ANIMS: continue
    a = ANIMS[b.get('input_id')]; aid_ = re.sub(r'[^a-z0-9]', '', a.get('name').lower())
    pid = re.sub(r'[^a-z0-9]', '', b.get('name').lower())
    g = grid(b, (7, 7))
    pastures[pid] = {'name': pretty(b.get('name').replace('House', ' House')), 'animal': aid_, 'cap': num(b, 'input_max', 5),
                     'grid': [max(4, round(g[0] * .7)), max(4, round(g[1] * .7))],   # ponytail: 70% of the APK footprint
                     'unlock': num(b, 'unlock_level', 1), 'tiers': tiers(b.get('step_by'), ('lvl', 'count', 'cost')),
                     'exp': num(b, 'output_exp', 2), 'art': PAST_ART.get(aid_, 'cow')}
    livestock[aid_] = {'house': pid, 'tiers': tiers(a.get('step_by'), ('lvl', 'max', 'price'))}

# ---------- breeding: real AnimalRate pairings -> weighted babies ----------
mating = {}
for e in root.iter('AnimalRate'):
    k = e.get('key') or ''
    if ':' not in k: continue
    a, b = k.split(':')
    if a not in ANIM_GID or b not in ANIM_GID: continue
    out = [[ANIM_GID[c], int(w)] for c, _, w in (p.split(':') for p in e.get('output').split('|')) if c in ANIM_GID]
    if out: mating[ANIM_GID[a] + ':' + ANIM_GID[b]] = {'time': num(e, 'time', 1200), 'cash': num(e, 'speed_cash', 3), 'out': out}

# ---------- pet houses: dog/cat-type pets (no product; feed -> XP), bought with tickets ----------
houses = []
for xid, e in ANIMS.items():
    if e.get('pet') == '1' and not e.get('output') and not e.get('breed') and e.get('input_id') in ITEMS:
        houses.append({'id': aid(e), 'x': xid, 'src': e.get('name'), 'name': pretty(e.get('name')), 'ico': '🐕' if 'Dog' in e.get('name') else '🐈',
                       'unlock': num(e, 'unlock_level', 1), 'feed': gid(e.get('input_id')), 'grow': num(e, 'grow_second'),
                       'exp': num(e, 'output_exp', 10), 'coins': num(e, 'coin_cost'), 'tickets': cost_map(e.get('ticket_cost'))})
houses.sort(key=lambda h: h['unlock'])

# ---------- charm: Level.charmValue is a cumulative threshold per charm level ----------
charm = []
for e in sorted(root.iter('Level'), key=lambda e: int(e.get('id'))):
    v = num(e, 'charmValue')
    if not charm or v > charm[-1]: charm.append(v)

# ---------- tools & materials: random drops, also buyable with cash ----------
TOOL_IDS = {'100010':'tool','100011':'tool','100012':'tool','100013':'tool','100016':'tool',
            '100004':'build','100005':'build','100006':'build','100007':'build','100008':'build','100009':'build',
            '100031':'expand','100032':'expand','100033':'expand','100041':'gear',
            '100030':'ticket','100026':'ticket','100027':'ticket','100028':'ticket','100024':'ticket'}
tools = {}
for xid, kind in TOOL_IDS.items():
    g = add_good(xid, intermediate=True, weight=0); producible.add(g)
    tools[g] = {'kind': kind, 'cash': max(1, num(ITEMS[xid], 'cash_cost', 5))}

# ---------- mine: Ore building digs ores with explosive/bomb/shovel ----------
ORE_IDS = ['341001', '341002', '341003']
ores = [add_good(x, 24) for x in ORE_IDS]; producible.update(ores)
mine = {'unlock': num(BLDS['230025'], 'unlock_level', 24), 'ores': ores,
        'weights': [60, 30, 10], 'tools': {gid('100012'): 1, gid('100013'): 2, gid('100016'): 3}}  # ponytail: ores per tool

# ---------- fishing: rod fish, shellfish (nets), fishing materials, gear ----------
for k, v in SPECIAL.items():   # pseudo-goods so recipes can cost cash/coins
    goods[v] = {'name': 'Cash' if v == 'cash' else 'Coins', 'ico': '💎' if v == 'cash' else '🪙', 'sell': 0,
                'unlock': 1, 'weight': 0, 'intermediate': True}
    producible.add(v)
rod_fish = []
for xid, e in ITEMS.items():
    if e.get('data_type') == 'fish':
        g = add_good(xid, 30); producible.add(g)
        rod_fish.append({'id': g, 'boss': e.get('boss') == '1', 'kg': float(e.get('base_weight') or 1),
                         'exp': max(1, num(e, 'output_exp', 3))})
shellfish = []
for xid, e in ITEMS.items():
    if e.get('data_type') == 'fish_net':
        g = add_good(xid, 30); producible.add(g)
        shellfish.append({'id': g, 'weight': num(e, 'order_weight') or 10, 'exp': max(1, num(e, 'output_exp', 5))})
fish_mats = {}
for xid, e in ITEMS.items():
    if e.get('data_type') == 'fish_material':
        g = add_good(xid, 30, intermediate=True, weight=0); producible.add(g)
        fish_mats[g] = {key_of(k): int(q) for k, q in (p.split(':') for p in (e.get('bait_rate') or '').split(',') if ':' in p)}
gear = {'line': [], 'reel': [], 'rod': []}
for xid, e in sorted(ITEMS.items()):
    dt = {'fish_line': 'line', 'fish_reel': 'reel', 'fish_rod': 'rod'}.get(e.get('data_type'))
    if dt: gear[dt].append({'cash': num(e, 'cash_cost'), 'uses': num(e, 'number', 10),
                            'rate': num(e, 'add_base_rate'), 'time': num(e, 'add_time_rate'),
                            'kg': num(e, 'add_base_weight_rate')})

# ---------- factories: fixed-point over producible inputs ----------
SKIP_BLD = {'Train', 'Ore'}  # train/mine have their own systems
INTERMEDIATE_BLD = {'FeedMill', 'Bait_machine', 'NetProcessingMachine'}  # feed, lures, nets are consumables
def parse_inputs(s):
    s = s or ''
    if '|' in s:   # alternatives: any ONE option (e.g. Sashimi from any fish)
        opts = []
        for part in s.split('|'):
            k, q = part.split(':'); key = key_of(k)
            if key is None: return None
            opts.append({key: int(q)})
        return {'any': opts}
    ins = {}
    for part in s.split(','):
        if ':' not in part: continue
        k, q = part.split(':'); key = key_of(k)
        if key is None: return None
        ins[key] = ins.get(key, 0) + int(q)
    return {'in': ins}
cands = []
for b in BLDS.values():
    if b.get('type') not in ('workshop', 'fishWorkShop') or b.get('name') in SKIP_BLD: continue
    for rid in (b.get('input_id') or '').split(','):
        e = ITEMS.get(rid)
        if e is None: continue
        spec = parse_inputs(e.get('input_id'))
        if spec is not None: cands.append((b, rid, spec))
def makeable(spec):
    if 'any' in spec: return any(all(k in producible for k in o) for o in spec['any'])
    return all(k in producible for k in spec['in'])
kept, changed = [], True
while changed:
    changed = False
    for c in cands:
        if c in kept: continue
        if makeable(c[2]):
            kept.append(c); producible.add(gid(c[1])); changed = True
factories = {}
for b, rid, spec in kept:
    e = ITEMS[rid]; fid = re.sub(r'[^a-z0-9]', '', b.get('name').lower())
    f = factories.setdefault(fid, {'x': b.get('id'), 'src': b.get('name'), 'name': pretty(b.get('name')), 'ico': BLD_ICON.get(b.get('name'), icon(rid)),
                                   'unlock': num(b, 'unlock_level', 1),
                                   'intermediate': b.get('name') in INTERMEDIATE_BLD, 'recipes': [],
                                   'gears': [int(x) for x in (b.get('gear_cost') or '').split(',') if x.strip()],
                                   'grid': grid(b)})
    ins = spec.get('in', {})
    g = add_good(rid, f['unlock'])
    if f['intermediate']: goods[g]['intermediate'] = True
    unlock = max(f['unlock'], num(e, 'unlock_level', 1))
    goods[g]['unlock'] = max(goods[g]['unlock'], unlock)   # a good is only orderable once you can make it
    f['recipes'].append({'id': g, 'name': goods[g]['name'], 'ico': goods[g]['ico'], 'in': ins,
                         'time': max(60, num(e, 'second_to_output', 600)), 'exp': max(1, num(e, 'output_exp', 1)),
                         'unlock': unlock, 'qty': max(1, num(e, 'make_num_onetime', 1)),
                         'sell': goods[g]['sell'], **({'any': spec['any']} if 'any' in spec else {})})
for f in factories.values(): f['recipes'].sort(key=lambda r: r['unlock'])
factories = dict(sorted(factories.items(), key=lambda kv: kv[1]['unlock']))
for g in goods: goods[g]['producible'] = g in producible
for g, v in goods.items():  # orders pay 25% over market (ponytail: real order_coin < maxsell)
    v['order'] = round(v['sell'] * 1.25)

# ---------- seasonal events: date windows, event currency, exclusive shop, event recipes ----------
# The APK's event schedule came from its server; the windows below are ours (ponytail), everything
# sold/crafted is the APK's own event content.
EVENT_DEF = [  # id, name, currency item, (start, end) as MM-DD, decor name regex, event pets, event recipe items
    ('christmas', 'Christmas', '810008', ('12-01', '01-06'), r'^(Christmas|Snow)', ['ChristmasHorse', 'SnowHorse'], []),
    ('halloween', 'Halloween', '810003', ('10-01', '11-05'), r'^(WSJ_|Ghost$)', ['ZombiePig', 'HalloweenPig'], []),
    ('thanksgiving', 'Thanksgiving', '100036', ('11-06', '11-30'), r'^(Turkey|SilveryTurkey)', ['Turkey_Color'], []),
    ('football', 'Football Cup', '100040', ('06-01', '07-31'), r'(?i)football', ['FootballPigs'],
     ['430001', '430002', '430003', '430004', '430005']),
]
CUR_ICO = {'christmas': '🔔', 'halloween': '🧪', 'thanksgiving': '🎫', 'football': '⚽'}
CUR_NAME = {'christmas': 'Christmas Bell', 'halloween': 'Witch Potion', 'thanksgiving': 'Gift Card', 'football': 'Football'}
events, event_recipes = {}, []
for eid, name, cur, win, rx, pets, prods in EVENT_DEF:
    c = add_good(cur, 1, intermediate=True, weight=0); producible.add(c)
    goods[c].update(ico=CUR_ICO[eid], name=CUR_NAME[eid])
    shop, seen_ids = [], set()
    for b in BLDS.values():
        n = b.get('name')
        if b.get('type') != 'decoration' or not re.search(rx, n): continue
        did = 'evd' + re.sub(r'[^a-z0-9]', '', n.lower())
        if did in seen_ids: continue
        seen_ids.add(did); cost = num(b, 'cash_cost')
        price = max(5, -(-cost // 3)) if cost else max(5, num(b, 'coin_cost') // 30 or 10)   # ponytail: cash -> currency
        shop.append({'id': did, 'src': n, 'name': pretty(n), 'kind': 'decor', 'price': price, 'grid': grid(b, (2, 2)),
                     'bonus': 0.01, 'ico': '🎄' if eid == 'christmas' else '🎃' if eid == 'halloween' else '🦃' if eid == 'thanksgiving' else '🏆'})
    shop.sort(key=lambda x: x['price'])
    for pn in pets:
        shop.append({'id': re.sub(r'[^a-z0-9]', '', pn.lower()), 'src': pn, 'kind': 'pet', 'price': 60 if 'Pig' in pn or 'Turkey' in pn else 80})
    events[eid] = {'name': name, 'currency': c, 'start': win[0], 'end': win[1], 'shop': shop,
                   'milestones': [{'at': 20, 'cash': 3, 'tickets': {}}, {'at': 60, 'cash': 0, 'tickets': {'greenticket': 2}},
                                  {'at': 150, 'cash': 10, 'tickets': {'goldticket': 1}}]}   # ponytail: rewards are ours
    event_recipes += [(eid, x) for x in prods]
for eid, x in event_recipes:
    e = ITEMS.get(x); b = BLDS.get(e.get('map_item_id')) if e is not None else None
    fid = re.sub(r'[^a-z0-9]', '', b.get('name').lower()) if b is not None else None
    spec = parse_inputs(e.get('input_id')) if e is not None else None
    if fid not in factories or spec is None or not makeable(spec): continue
    g = add_good(x, factories[fid]['unlock'], weight=0); producible.add(g)    # weight 0: never in normal orders
    unlock = max(factories[fid]['unlock'], num(e, 'unlock_level', 1)); goods[g]['unlock'] = unlock
    factories[fid]['recipes'].append({'id': g, 'name': goods[g]['name'], 'ico': goods[g]['ico'], 'in': spec['in'],
        'time': max(60, num(e, 'second_to_output', 600)), 'exp': max(1, num(e, 'output_exp', 2)), 'unlock': unlock,
        'qty': 1, 'sell': goods[g]['sell'], 'event': eid})
for f in factories.values(): f['recipes'].sort(key=lambda r: r['unlock'])

# ---------- fishing bundle: lures (catch odds), nets (soak time), ponds ----------
lures, nets = {}, {}
for xid, e in ITEMS.items():
    g = gid(xid)
    if e.get('data_type') == 'fish_bait' and g in producible:
        lures[g] = {key_of(k): int(q) for k, q in (p.split(':') for p in (e.get('add_chance') or '').split('|') if ':' in p)}
    if e.get('data_type') == 'fish_baitnet' and g in producible:
        nets[g] = {'time': num(e, 'grow_second', 36000), 'rush': max(1, num(e, 'speedpond_cash', 3))}
for n, g in enumerate(sorted(nets, key=lambda g: goods[g]['sell'] + nets[g]['time'])):
    nets[g]['catch'] = {'littlenets': 1, 'ordinarynets': 2, 'luxurynets': 3}.get(g, 1)  # ponytail: catch size not in data
mats = sorted(fish_mats)
fishing = {'unlock': num(BLDS['240008'], 'unlock_level', 30), 'fish': rod_fish, 'shellfish': shellfish,
           'lures': lures, 'nets': nets, 'mats': fish_mats, 'gear': gear,
           # ponytail: pond unlock costs aren't in the data; 4 ponds = the 'expfish' achievement's top stage
           'ponds': [{}, {m: 2 for m in mats}, {m: 5 for m in mats}, {m: 10 for m in mats}],
           # pond i rests cd_time seconds after cd_cnt casts; speed_cash skips the rest
           'cool': [{'time': num(b, 'cd_time', 600), 'casts': num(b, 'cd_cnt', 10), 'cash': num(b, 'speed_cash', 2)}
                    for _, b in sorted((k, b) for k, b in BLDS.items() if b.get('data_type') == 'fish_area')],
           'castTime': 300, 'baseChance': 70}   # ponytail: base wait 5 min, 70% hook rate before line bonus

# ---------- obstacles (garbage) + land expansion (LockedSpace) ----------
placed = {}
for e in root.iter('PlayerGarbageItem'): placed[e.get('itemid')] = placed.get(e.get('itemid'), 0) + 1
obstacles, expansion = [], []
for e in root.iter('Garbage'):
    if e.get('name', '').startswith('LockedSpace'):
        cost = {}
        for part in (e.get('input_id') or '').split(','):
            k, q = part.split(':')
            cost['coins' if k == 'coin' else gid(k)] = int(q)
        g = grid(e, (5, 5)); expansion.append({'cost': cost, 'area': g[0] * g[1]})
    elif e.get('input_id') in ITEMS:
        exp = int((e.get('clean_output') or 'exp:1').split(':')[1])
        obstacles.append({'id': e.get('name').lower(), 'name': pretty(e.get('name')), 'tool': gid(e.get('input_id')),
                          'exp': exp, 'weight': placed.get(e.get('id'), 1),
                          'ico': '🌲' if 'Tree' in e.get('name') else '🪨' if 'Stone' in e.get('name') else
                                 '🦴' if 'Bone' in e.get('name') else '💧' if 'Pool' in e.get('name') else '🌿'})
for e in root.iter('PlayerActivityGarbageItem'): placed[e.get('itemid')] = placed.get(e.get('itemid'), 0) + 1
for e in root.iter('ActivityGarbage'):
    out = e.get('output_id')
    if e.get('input_id') not in ITEMS or out not in ITEMS: continue
    obstacles.append({'id': e.get('name').lower(), 'name': 'Mushroom Log', 'tool': gid(e.get('input_id')),
                      'exp': int((e.get('clean_output') or 'exp:4').split(':')[1]), 'weight': max(2, placed.get(e.get('id'), 0) * 4),
                      'ico': '🍄', 'out': gid(out)})
expansion = sorted(expansion, key=lambda c: c['cost'].get('coins', 0))   # all 29 LockedSpace plots, cheapest first

# ---------- wishing well: throw tools/materials in for a random prize ----------
well = {'unlock': num(BLDS['240004'], 'unlock_level', 19),
        'items': [gid(x) for x in (BLDS['240004'].get('input_id') or '').split(',') if x in ITEMS and gid(x) in goods]}

# ---------- daily missions (real task list; friend/social tasks dropped) ----------
CMD = {'building/FarmlandPlant': 'plant', 'building/Buy': 'plant', 'building/WorkshopAdd': 'craft',
       'order/OrderFinish': 'order', 'order/OrderGetReward': 'loadAll', 'doMate': 'doMate',
       'LotteryCmd': 'lottery', 'RewardBoxCmd': 'box',
       'building/GarbageTreeDestroy,building/FruitDestroy,MushroomCmd': 'clearTree', 'FruitRevive': 'revive'}
missions = []
for e in root.iter('Mission'):
    t = CMD.get(e.get('cmd')); lvl = num(e, 'levelMin')
    if not t or lvl > 99: continue           # levelMin=100 rows are switched off in the APK
    cond, item = e.get('condition'), None
    if e.get('cmd') == 'building/Buy':      # buy a fruit tree: condition is the tree's map id
        item = next((gid(x) for x, i in ITEMS.items() if i.get('map_item_id') == cond and i.get('type') == 'crop'), None)
        if not item: continue
    elif t in ('plant', 'craft'):
        item = gid(cond) if cond in ITEMS else None
        if not item or item not in producible: continue
    missions.append({'id': e.get('id'), 'type': t, 'item': item, 'n': num(e, 'complete', 1), 'level': max(1, lvl)})
mission_skip = 10   # use_cost="100020:-10" on every mission: 10 points to swap a task

# ---------- collections (handbooks): own every pet / catch every fish in a stage ----------
books = []
for e in root.iter('Achievement'):
    if not e.get('stage1'): continue
    stages = []
    for sk, rk in (('stage1', 'reward1'), ('stage2', 'reward2')):
        ids = [ANIM_GID.get(x) or (gid(x) if x in ITEMS else None) for x in (e.get(sk) or '').split(',') if x]
        ids = [x for x in ids if x and (x in goods or any(a['id'] == x for a in animals))]
        if not ids: continue
        rw = {'exp': 0, 'coins': 0, 'cash': 0, 'decor': []}
        for part in re.split('[;,]', e.get(rk) or ''):
            if ':' not in part: continue
            k, q = part.split(':')
            if k in BLDS and BLDS[k].get('type') == 'decoration': rw['decor'].append('dc' + k)
            elif k == 'exp': rw['exp'] += int(q)
            elif k == 'coin': rw['coins'] += int(q)
            elif k == 'points': rw['cash'] += int(q)
        stages.append({'ids': ids, 'reward': rw})
    if stages:
        base = pretty(e.get('name').rstrip('0123456789')) + ' Collection'
        n = sum(1 for b in books if b['title'].startswith(base)) + 1
        books.append({'id': e.get('id'), 'title': base + ('' if n == 1 else ' ' + 'I' * n), 'stages': stages})

# ---------- decoration catalog: everything the APK sells for coins/cash + statues won from collections ----------
event_names = {it['src'] for ev in events.values() for it in ev['shop']}
reward_decor = {d for b in books for st in b['stages'] for d in st['reward']['decor']}
decor = {}
for xid, b in BLDS.items():
    if b.get('type') != 'decoration' or b.get('name') in event_names: continue
    if b.get('name') in ('SeedStorage', 'MaterialStorage'): continue   # typed decoration in the APK, but they're the barn/silo
    coins, cash = num(b, 'coin_cost'), num(b, 'cash_cost'); did = 'dc' + xid
    if not (coins or cash) and did not in reward_decor: continue
    if b.get('ticket_cost') and not (coins or cash): continue
    g = grid(b, (1, 1))
    decor[did] = {'src': b.get('base_cache_key') or b.get('name'), 'name': pretty(b.get('name')), 'coins': coins, 'cash': cash,
                  'exp': num(b, 'output_exp'), 'unlock': num(b, 'unlock_level', 1), 'grid': [min(g[0], 6), min(g[1], 6)],
                  'reward': did in reward_decor and not (coins or cash)}

# ---------- achievements (only the action types this game emits) ----------
SUPPORTED = {'collect','order','make','earn','doSale','loadAll','oreOrder','buyPet','expand','fish',
             'updateFishWeight','updateFishDay','updateBossFish','expfish','doMate','charmExp','catchMonkey','deal'}
achievements = []
for e in root.iter('Achievement'):
    t = e.get('actionType')
    if t not in SUPPORTED or not e.get('stages'): continue
    item = (e.get('actionItem') or '').strip()
    if t == 'doMate': item = ''                 # APK puts a placeholder "crop" here
    if item and item != 'crop':
        key = re.sub(r'[^a-z0-9]', '', item.lower())
        match = key if key in goods else next((g for g in goods if g.endswith(key)), None)
        if not match: continue
        item = match
    rewards = []
    for st in e.get('rewards').split(';'):
        r = dict(p.split(':') for p in st.split(','))
        rewards.append({'exp': int(r.get('exp', 0)), 'cash': int(r.get('points', 0))})
    achievements.append({'id': e.get('id'), 'type': t, 'item': item or None,
                         'stages': [int(x) for x in e.get('stages').split(',')], 'rewards': rewards})

# ---------- per-item 💎 rush prices, factory queue slots, train cargo, 💎→coin, bundle shop ----------
for c in crops: c['rush'] = max(1, num(ITEMS[goods[c['id']]['x']], 'speed_cash', 2))
for a in animals: a['rush'] = max(1, num(ANIMS[a['x']], 'speed_cash', 3))
for f in factories.values():
    f['slots'] = max(1, num(BLDS[f['x']], 'input_max', 1))
    for r in f['recipes']: r['rush'] = max(1, num(ITEMS[goods[r['id']]['x']], 'speed_cash', 3))
    gp, lt = BLDS[f['x']].get('grid_price'), BLDS[f['x']].get('levelup_time')
    if gp: f['slotPrice'] = [int(x) for x in gp.split(',')]                  # 💎 for each extra queue slot
    if lt: f['upTime'] = [int(x) * 60 for x in lt.split(',')]               # ponytail: levelup_time read as minutes
HOT = {b.get('name') for b in BLDS.values() if b.get('isHotItem') == '1'}
PLAY = {b.get('name'): b.get('interaction') for b in BLDS.values() if b.get('interaction')}
for a in animals:
    if ANIMS[a['x']].get('singleOwnNum') == '1': a['one'] = True                # only one per farm
for d in decor.values():
    if d['src'] in HOT: d['hot'] = True
    if d['src'] in PLAY: d['play'] = PLAY[d['src']]                            # 'pig' / 'allAnimal' come and play on it
for ev in events.values():
    for it in ev['shop']:
        if it['src'] in HOT: it['hot'] = True
for g in goods.values():
    e = ITEMS.get(g.get('x'))
    if e is not None and e.get('train_num'): g['train'] = [num(e, 'train_num'), num(e, 'train_level', 1)]
    if e is not None and e.get('order_type'): g['otype'] = num(e, 'order_type')   # 1/3/5 luxury, 6 football, 7 seafood
bundles = []
for xid, b in BLDS.items():
    if b.get('type') != 'specialsell': continue
    items = {}
    for part in (b.get('sellinfo') or '').split(','):
        k, q = part.split(':'); key = key_of(k)
        if key is None or (key not in goods and key != 'coins'): items = None; break
        items[key] = items.get(key, 0) + int(q)
    if items: bundles.append({'id': 'b' + xid, 'items': items, 'cash': num(b, 'cash_cost'), 'deal': num(b, 'disCash_cost')})
plot_cost = num(BLDS['220001'], 'coin_cost', 10)

DATA = {'levels': levels, 'crops': crops, 'animals': animals, 'factories': factories, 'goods': goods,
        'tools': tools, 'mine': mine, 'obstacles': obstacles, 'expansion': expansion, 'achievements': achievements,
        'fishing': fishing, 'mating': mating, 'houses': houses, 'charm': charm, 'well': well,
        'missions': missions, 'missionSkip': mission_skip, 'books': books, 'events': events,
        'pastures': pastures, 'livestock': livestock, 'decor': decor,
        'bundles': bundles, 'plotCost': plot_cost,
        'puzzles': [{'x': x, 'pet': ANIM_GID.get(x), 'name': pretty(ANIMS[x].get('name'))} for x in ('10036', '10037', '10045', '10049') if x in ANIMS],
        'map': {'plot': grid(BLDS.get('220001'), (3, 3)), 'house': grid(BLDS.get('230038'), (4, 4)),
                'mine': grid(BLDS.get('230025'), (3, 6)), 'well': [5, 5], 'pond': [5, 5], 'lottery': [3, 3],
                'home': [6, 6], 'pen': [3, 3]}}   # ponytail: well/pond shrunk from 9x9; pen = one animal
block = '/*@@DATA*/\nconst DATA = ' + json.dumps(DATA, ensure_ascii=False, separators=(',', ':')) + ';\n/*@@END*/'
html = open(html_path, encoding='utf-8').read()
if '/*@@DATA*/' not in html: sys.exit('marker /*@@DATA*/ not found in ' + html_path)
html = re.sub(r'/\*@@DATA\*/.*?/\*@@END\*/', lambda m: block, html, flags=re.S)
open(html_path, 'w', encoding='utf-8').write(html)
print(f"levels={len(levels)-1} crops={len(crops)} animals={len(animals)} factories={len(factories)} "
      f"recipes={sum(len(f['recipes']) for f in factories.values())} goods={len(goods)} "
      f"obstacles={len(obstacles)} expansions={len(expansion)} achievements={len(achievements)}")
