#!/usr/bin/env python3
"""Generate a browsable gallery of all recovered Happy Farm assets."""
import os
import html
import json
from collections import defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(ROOT, "assets")
OUT_PATH = os.path.join(ROOT, "aloot_farm_visual_preview.html")


def categorize(name: str) -> str:
    n = name.lower()
    if "tree" in n or "fruit" in n:
        return "Trees"
    if any(
        k in n
        for k in (
            "house",
            "barn",
            "bakery",
            "machine",
            "grill",
            "door",
            "building",
            "workshop",
            "homehouse",
            "chickhouse",
            "matehouse",
        )
    ):
        return "Buildings"
    if any(k in n for k in ("crop", "garden", "land", "hay", "stack", "farmland")):
        return "Crops / Land"
    if any(
        k in n
        for k in (
            "cow",
            "goat",
            "pig",
            "dog",
            "puppy",
            "pup",
            "cat",
            "rabbit",
            "sheep",
            "chicken",
            "chick",
            "duck",
            "swan",
            "horse",
            "alpaca",
            "puzzle",
            "animal",
            "girl",
            "npc",
            "ghost",
            "ballet",
            "football",
            "gentleman",
            "farmer",
        )
    ):
        return "Animals / Characters"
    if any(
        k in n
        for k in (
            "board",
            "fence",
            "fountain",
            "gift",
            "rail",
            "flag",
            "chair",
            "swing",
            "circus",
            "light",
            "decor",
        )
    ):
        return "Decor"
    if any(k in n for k in ("btn", "button", "icon", "dlg", "ui", "tab", "boss", "mission", "popup", "panel")):
        return "UI"
    return "Other"


def main() -> None:
    if not os.path.isdir(ASSET_DIR):
        raise SystemExit(f"Missing assets folder: {ASSET_DIR}")

    images = sorted(f for f in os.listdir(ASSET_DIR) if f.lower().endswith(".png"))
    sounds = sorted(f for f in os.listdir(ASSET_DIR) if f.lower().endswith(".ogg"))
    other = sorted(
        f
        for f in os.listdir(ASSET_DIR)
        if not f.lower().endswith((".png", ".ogg"))
        and not f.startswith(".")
    )

    by_cat: dict[str, list[str]] = defaultdict(list)
    for name in images:
        by_cat[categorize(name)].append(name)

    catalog = {
        "images": [
            {
                "name": name,
                "src": f"assets/{name}",
                "category": categorize(name),
                "size": os.path.getsize(os.path.join(ASSET_DIR, name)),
            }
            for name in images
        ],
        "sounds": [
            {
                "name": name,
                "src": f"assets/{name}",
                "size": os.path.getsize(os.path.join(ASSET_DIR, name)),
            }
            for name in sounds
        ],
        "other": other,
        "counts": {
            "images": len(images),
            "sounds": len(sounds),
            "other": len(other),
            "total": len(images) + len(sounds) + len(other),
        },
        "categories": {k: len(v) for k, v in sorted(by_cat.items(), key=lambda x: -len(x[1]))},
    }

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Happy Farm — All Recovered Assets</title>
<style>
:root {{
  --bg:#1a2418; --panel:#243022; --ink:#e8f0df; --muted:#9bb08a;
  --accent:#8ec65a; --line:#3a4d36; --chip:#31452c;
}}
* {{ box-sizing:border-box }}
body {{
  margin:0; min-height:100vh; color:var(--ink);
  background:
    radial-gradient(ellipse at 20% 0, #2d4630 0%, transparent 45%),
    radial-gradient(ellipse at 90% 10%, #3a5230 0%, transparent 40%),
    linear-gradient(180deg, #162015, #1f2a1c 40%, #141c13);
  font-family:"Trebuchet MS", "Segoe UI", sans-serif;
}}
header {{
  position:sticky; top:0; z-index:20; backdrop-filter:blur(10px);
  background:#182218ee; border-bottom:1px solid var(--line);
  padding:14px 18px; display:flex; flex-wrap:wrap; gap:12px; align-items:center; justify-content:space-between;
}}
h1 {{ margin:0; font-size:clamp(18px,2.4vw,28px); letter-spacing:.4px }}
h1 small {{ display:block; font-size:11px; color:var(--muted); font-weight:700; letter-spacing:1.5px; margin-top:2px }}
.stats {{ display:flex; flex-wrap:wrap; gap:8px }}
.stat {{
  background:var(--chip); border:1px solid var(--line); border-radius:999px;
  padding:6px 12px; font-size:12px; font-weight:800; color:var(--muted);
}}
.stat b {{ color:var(--accent); margin-left:4px }}
.toolbar {{
  padding:14px 18px 6px; display:flex; flex-wrap:wrap; gap:10px; align-items:center;
}}
input[type=search] {{
  flex:1 1 240px; min-width:180px; max-width:420px;
  background:#121a11; border:1px solid var(--line); color:var(--ink);
  border-radius:12px; padding:10px 14px; font-size:14px; outline:none;
}}
input[type=search]:focus {{ border-color:var(--accent) }}
.filters {{ display:flex; flex-wrap:wrap; gap:7px }}
.filter {{
  border:1px solid var(--line); background:var(--panel); color:var(--muted);
  border-radius:999px; padding:7px 12px; font-size:12px; font-weight:800; cursor:pointer;
}}
.filter.active, .filter:hover {{ background:#375232; color:#dff5c8; border-color:#5d8a4d }}
main {{ padding:10px 18px 40px }}
section {{ margin-top:22px }}
section h2 {{
  margin:0 0 12px; font-size:15px; letter-spacing:1px; color:var(--muted); text-transform:uppercase;
}}
.grid {{
  display:grid; grid-template-columns:repeat(auto-fill,minmax(140px,1fr)); gap:12px;
}}
.card {{
  background:var(--panel); border:1px solid var(--line); border-radius:14px;
  overflow:hidden; display:flex; flex-direction:column; min-height:170px;
}}
.card .thumb {{
  height:120px; display:flex; align-items:center; justify-content:center;
  background:
    linear-gradient(45deg,#2a3828 25%,transparent 25%) 0 0/16px 16px,
    linear-gradient(-45deg,#2a3828 25%,transparent 25%) 0 0/16px 16px,
    #1c271a;
  padding:10px;
}}
.card img {{
  max-width:100%; max-height:100%; object-fit:contain; image-rendering:auto;
}}
.card .meta {{
  padding:8px 10px 10px; font-size:11px; line-height:1.35; color:var(--muted);
  border-top:1px solid var(--line); word-break:break-all;
}}
.card .meta strong {{ display:block; color:var(--ink); margin-bottom:3px; font-size:12px }}
.sound {{
  background:var(--panel); border:1px solid var(--line); border-radius:14px;
  padding:12px; display:flex; flex-direction:column; gap:8px;
}}
.sound strong {{ font-size:13px; word-break:break-all }}
.sound audio {{ width:100% }}
.sound-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); gap:12px }}
.other-list {{
  columns:2 280px; gap:18px; font-size:12px; color:var(--muted); line-height:1.7;
}}
.empty {{ color:var(--muted); padding:24px 0; font-size:14px }}
.note {{
  margin:8px 18px 0; padding:10px 12px; border-radius:12px;
  background:#2a3424; border:1px solid var(--line); color:var(--muted); font-size:12px;
}}
@media (max-width:700px) {{
  .other-list {{ columns:1 }}
  .grid {{ grid-template-columns:repeat(auto-fill,minmax(110px,1fr)); gap:8px }}
}}
</style>
</head>
<body>
<header>
  <h1>Happy Farm Assets<small>RECOVERED FROM APK / ZIP</small></h1>
  <div class="stats">
    <div class="stat">Images<b id="imgCount">0</b></div>
    <div class="stat">Sounds<b id="sndCount">0</b></div>
    <div class="stat">Other files<b id="othCount">0</b></div>
    <div class="stat">Showing<b id="showCount">0</b></div>
  </div>
</header>
<p class="note">Browse every recovered PNG and OGG from the partial asset dump. The APK archive itself looks incomplete/corrupt for full re-extraction, so this gallery shows what was recovered in <code>assets/</code>.</p>
<div class="toolbar">
  <input type="search" id="search" placeholder="Search assets… e.g. Cow, Tree, Gift">
  <div class="filters" id="filters"></div>
</div>
<main>
  <section>
    <h2>Images</h2>
    <div class="grid" id="imageGrid"></div>
    <div class="empty" id="imageEmpty" hidden>No images match your filter.</div>
  </section>
  <section>
    <h2>Sounds</h2>
    <div class="sound-grid" id="soundGrid"></div>
    <div class="empty" id="soundEmpty" hidden>No sounds match your filter.</div>
  </section>
  <section>
    <h2>Other recovered files</h2>
    <div class="other-list" id="otherList"></div>
  </section>
</main>
<script>
const CATALOG = {json.dumps(catalog)};
const imageGrid = document.getElementById('imageGrid');
const soundGrid = document.getElementById('soundGrid');
const otherList = document.getElementById('otherList');
const filtersEl = document.getElementById('filters');
const searchEl = document.getElementById('search');
let activeCat = 'All';

document.getElementById('imgCount').textContent = CATALOG.counts.images;
document.getElementById('sndCount').textContent = CATALOG.counts.sounds;
document.getElementById('othCount').textContent = CATALOG.counts.other;

const cats = ['All', ...Object.keys(CATALOG.categories)];
cats.forEach(cat => {{
  const btn = document.createElement('button');
  btn.className = 'filter' + (cat === 'All' ? ' active' : '');
  const count = cat === 'All' ? CATALOG.counts.images : CATALOG.categories[cat];
  btn.textContent = cat === 'All' ? `All (${{count}})` : `${{cat}} (${{count}})`;
  btn.onclick = () => {{
    activeCat = cat;
    [...filtersEl.children].forEach(b => b.classList.toggle('active', b === btn));
    render();
  }};
  filtersEl.appendChild(btn);
}});

function fmt(bytes) {{
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024*1024) return (bytes/1024).toFixed(1) + ' KB';
  return (bytes/1024/1024).toFixed(2) + ' MB';
}}

function render() {{
  const q = searchEl.value.trim().toLowerCase();
  const imgs = CATALOG.images.filter(it => {{
    const catOk = activeCat === 'All' || it.category === activeCat;
    const qOk = !q || it.name.toLowerCase().includes(q) || it.category.toLowerCase().includes(q);
    return catOk && qOk;
  }});
  const snds = CATALOG.sounds.filter(it => !q || it.name.toLowerCase().includes(q));

  imageGrid.innerHTML = imgs.map(it => `
    <article class="card" title="${{it.name}}">
      <div class="thumb"><img loading="lazy" src="${{it.src}}" alt="${{it.name}}"></div>
      <div class="meta"><strong>${{it.name}}</strong>${{it.category}} · ${{fmt(it.size)}}</div>
    </article>`).join('');
  document.getElementById('imageEmpty').hidden = imgs.length > 0;

  soundGrid.innerHTML = snds.map(it => `
    <article class="sound">
      <strong>${{it.name}}</strong>
      <span style="color:var(--muted);font-size:11px">${{fmt(it.size)}}</span>
      <audio controls preload="none" src="${{it.src}}"></audio>
    </article>`).join('');
  document.getElementById('soundEmpty').hidden = snds.length > 0;

  otherList.innerHTML = CATALOG.other
    .filter(name => !q || name.toLowerCase().includes(q))
    .map(name => `<div>${{name}}</div>`).join('') || '<div>No other files match.</div>';

  document.getElementById('showCount').textContent = imgs.length + snds.length;
}}

searchEl.addEventListener('input', render);
render();
</script>
</body>
</html>
"""

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(doc)

    print(f"Created gallery: {OUT_PATH}")
    print(
        f"Indexed {catalog['counts']['images']} images, "
        f"{catalog['counts']['sounds']} sounds, "
        f"{catalog['counts']['other']} other files "
        f"({catalog['counts']['total']} total)."
    )
    for cat, count in catalog["categories"].items():
        print(f"  {cat}: {count}")


if __name__ == "__main__":
    main()
