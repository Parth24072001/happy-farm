# Happy Farm prototype — status

A single-file HTML/JS farm game (`index.html`). All game logic runs in the client and saves to `localStorage`. Most numbers come from the APK's `data/database.local.xml` through `tools/build_data.py`.

- **Run it:** serve this folder (`python3 -m http.server`) and open `index.html`.
- **Self-test:** open `index.html#test`.
- **Mark of an assumption:** every value the APK didn't contain has a `ponytail:` comment in the code.

## Done

### Core farming
- [x] 31 crops and fruit trees, with real grow times, prices, XP and unlock levels
- [x] Fruit trees wither after their APK `harvest_cycle` (2 → 3 → 4 harvests per life); revive with 💎 or chop with a tool
- [x] 99 levels with real XP thresholds, per-level rewards and unlocks
- [x] Fields bought one at a time at the APK price (🪙10) while there's room
- [x] 💎 rush on crops, animals, recipes and nets at the APK's `speed_cash` / `speedpond_cash`, scaled by time left

### Animals
- [x] Species houses: Chick, Cow, Pig, Sheep, Goat and Swan houses with APK capacity and build tiers
- [x] Livestock limits and prices per level (`step_by`); feed all / collect all per house
- [x] Pet pens (pets only), pet house for dogs and cats
- [x] Zoo: charm levels, breeding pairs from the APK, crowns, crown exchange, collection books
- [x] One-per-farm shop limit for 12 animals (`singleOwnNum`); breeding can still make more

### Factories
- [x] 26 factories and 151 recipes from the APK (with batch sizes and per-recipe unlock levels)
- [x] Queue slots per factory (`input_max`); jobs run back to back
- [x] Extra slots for the 3 fish machines (`grid_price`, 8→50 💎)
- [x] Gear upgrades (`gear_cost`); fish machines upgrade on a timer (`levelup_time`)

### Orders and transport
- [x] Order board (truck): 3 regular orders
- [x] Special customer slot: luxury goods (`order_type` 1/3/5), football goods during the football event (type 6)
- [x] Ship: seafood cargo (`order_type` 7), sails for an hour and returns with a new load
- [x] Train: APK cargo amounts (`train_num` / `train_level`)
- [x] Truck and ship on the map with their APK Spine animations

### Fishing
- [x] Real fish, lures, boss fish, gear (line, reel, rod), nets and shellfish
- [x] 4 ponds; each rests after 10 casts (`cd_cnt` / `cd_time`) and can be woken with 💎

### Economy and shops
- [x] Barn and selling, roadside peddler (respects `peddlerChoose`)
- [x] 💎 → coins exchange at the per-level `cashtocoin` rate
- [x] 18 material bundles (`specialsell`) with a daily discounted deal (`disCash_cost`)
- [x] Tool shop, wishing well, lottery, daily box, circus

### Land and decoration
- [x] Obstacles (trees, stones, pools) cleared with the right tool
- [x] 28 land expansions (`LockedSpace`) at APK costs; land grows from 38×38 to the full 56×56 map
- [x] Decoration catalog: 57 APK decorations with prices, footprints and XP; collection statues as rewards
- [x] 🔥 hot items (`isHotItem`); pigs play on the Trampoline / Shakes Dolphin (`interaction`)
- [x] Seasonal events (Christmas, Halloween, Thanksgiving, football) by date, with event shops and milestones

### Progress and extras
- [x] 27 achievements, daily missions, 7-day login gift, jigsaw puzzles, monkey thief

### Map and UI
- [x] Isometric farm map with APK art, auto-layout, move mode (✋), zoom, forest edge on locked land
- [x] Sound effects and music from the APK
- [x] Mobile-style UI: HUD, side docks, bottom bar, shop drawer, windows

## Pending

### Needs a server (can't work properly in a single-player app)
- [ ] Neighbors: visiting, gift boxes, free gift box, thank-you letters
- [ ] Trade shop between players
- [ ] VIP system and the global activity board
- [ ] Account items: gift cards, red cards, the two-year anniversary key
- [ ] Cloud save, login, in-app purchases

### Art gaps
- [ ] 23 decorations have no usable art in the APK assets, so they're hidden from the shop. These include Corsair, Scarecrow, Bench, Street Lamp, Tire Swing, Chick Ball, Alpaca Statue, Silver Horse, Shakes Aircraft, Crystal Ball and Store Road/Wall.
- [ ] Chicken and sheep houses reuse the cow and goat paddock art
- [ ] Some goods show an emoji instead of an icon

### Differs from the APK (easy to switch)
- [ ] Pond unlock cost. The game uses fishing materials; the APK asks for 15 Seal, 15 Certificate, 15 Pickaxe and 50,000 coins per pond.

### Assumptions (values the APK kept server-side; search `ponytail:` in the code)
- [ ] Rewards for the special customer (1.5× + 1 💎), the ship (1.4× + 2 💎, 1-hour trip) and the truck trip (60 s)
- [ ] `levelup_time` read as minutes; `harvest_cycle` read as harvests per life; `singleOwnNum` read as a shop limit
- [ ] Premium decorations: +1% coins each, capped at +25%; event decorations: +1% each
- [ ] Factory upgrade effect: each level is 10% faster
- [ ] Drop rates: tools 10% per collect, event currency, puzzle pieces
- [ ] Prize odds for the lottery, daily box, wishing well and circus
- [ ] Monkey, peddler and circus timings; crops yield 2 per harvest; net catch sizes; fish weight spread
- [ ] Starting land size (38×38) and how expansions grow it
- [ ] Rush price shrinks with time left (APK gives only the full price)

### Next steps
- [ ] Convert to a mobile app (for example, wrap `index.html` with Capacitor or a WebView)
- [ ] Add a backend if the neighbor and trade features are wanted
