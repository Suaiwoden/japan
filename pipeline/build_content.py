#!/usr/bin/env python3
"""ことばの世界 内容构建流水线（MVP）。
读取 content/ 源数据 → 生成音频(Open JTalk 占位)+图片(PIL 占位插画) → content.db → manifest.json → core.knspack。
注意：MVP 音频为机械合成占位、图片为自制占位插画，均标注 placeholder，正式版需替换为审核过的真人音频/授权素材。
依赖：pyopenjtalk-plus, numpy, Pillow, ffmpeg(命令行)。
用法：.venv-ja/bin/python pipeline/build_content.py
"""
import csv, json, os, sqlite3, hashlib, zipfile, subprocess, wave, tempfile, shutil
import numpy as np
from PIL import Image, ImageDraw
import pyopenjtalk

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")
BUILD = os.path.join(ROOT, "pipeline", "build")
PACKDIR = os.path.join(BUILD, "core", "1.0.0")
AUDIO = os.path.join(PACKDIR, "audio")
IMG = os.path.join(PACKDIR, "images")
if os.path.exists(PACKDIR):
    shutil.rmtree(PACKDIR)
for d in (AUDIO, IMG, os.path.join(AUDIO, "words"), os.path.join(AUDIO, "sent")):
    os.makedirs(d, exist_ok=True)
SCHEMA = 1
LICENSES = {
    "placeholder-self": ("自制占位素材（MVP）", "self", 1, 1, 0),
    "openjtalk-mei": ("Open JTalk + Mei（占位音频）", "see LICENSE_mei", 1, 1, 1),
}

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def synth(text, out_ogg, speed=1.0):
    x, sr = pyopenjtalk.tts(text, speed=speed)
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as t:
        wavp = t.name
    with wave.open(wavp, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wavp,
                    "-c:a", "libopus", "-b:a", "32k", "-ar", "48000", "-ac", "1", out_ogg], check=True)
    os.unlink(wavp)

# ---------- 占位插画 ----------
def canvas(bg=(250, 246, 238)):
    im = Image.new("RGB", (512, 512), bg); return im, ImageDraw.Draw(im)

def circle(d, cx, cy, r, fill, outline=None, w=4):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=fill, outline=outline, width=w)

def draw_fruit(key, variant):
    im, d = canvas()
    cx, cy = 256, 280
    if key == "ringo":
        if variant == "cut":
            d.pieslice([120, 150, 392, 422], 0, 360, fill=(255, 240, 230))
            circle(d, cx, cy, 130, (255, 240, 230), outline=(200, 60, 50), w=8)
            for sx, sy in [(230, 270), (282, 270), (256, 320)]:
                d.ellipse([sx-8, sy-12, sx+8, sy+12], fill=(90, 60, 40))
        elif variant == "eaten":
            circle(d, cx, cy, 130, (210, 60, 50))
            circle(d, cx+95, cy-40, 60, (250, 246, 238))
        elif variant == "pile":
            for ox, oy in [(-90, 40), (90, 40), (0, -40)]:
                circle(d, cx+ox, cy+oy, 80, (210, 60, 50))
        else:
            circle(d, cx, cy, 130, (210, 60, 50))
            d.rectangle([cx-6, cy-160, cx+6, cy-120], fill=(110, 80, 50))
            d.ellipse([cx+10, cy-160, cx+70, cy-120], fill=(107, 142, 90))
            if variant == "held":
                d.rectangle([cx-150, cy+120, cx+150, cy+170], fill=(230, 200, 170))
    elif key == "mikan":
        circle(d, cx, cy, 125, (240, 150, 40))
        d.rectangle([cx-8, cy-150, cx+8, cy-120], fill=(110, 120, 60))
        if variant == "cut":
            for a in range(0, 360, 45):
                import math
                x2 = cx + 110*math.cos(math.radians(a)); y2 = cy + 110*math.sin(math.radians(a))
                d.line([cx, cy, x2, y2], fill=(255, 220, 150), width=5)
    elif key == "banana":
        d.arc([120, 140, 400, 420], 200, 340, fill=(240, 210, 70), width=70)
        if variant == "eaten":
            d.rectangle([300, 150, 420, 260], fill=(250, 246, 238))
    elif key == "ichigo":
        d.polygon([(cx, cy+130), (cx-110, cy-60), (cx+110, cy-60)], fill=(220, 50, 60))
        d.polygon([(cx-90, cy-60), (cx+90, cy-60), (cx, cy-120)], fill=(107, 142, 90))
        for sx in range(cx-70, cx+80, 35):
            for sy in range(cy-30, cy+90, 35):
                d.ellipse([sx-3, sy-5, sx+3, sy+5], fill=(255, 230, 150))
    elif key == "budou":
        pts = [(0, -90), (-60, -30), (60, -30), (-30, 30), (30, 30), (0, 90), (-90, 30), (90, 30)]
        for ox, oy in pts:
            circle(d, cx+ox, cy+oy, 45, (120, 70, 150))
        d.rectangle([cx-5, cy-160, cx+5, cy-120], fill=(110, 90, 60))
    elif key == "momo":
        circle(d, cx, cy, 125, (245, 170, 160))
        d.arc([cx-40, cy-120, cx+40, cy+120], 90, 270, fill=(220, 120, 120), width=6)
        d.ellipse([cx-10, cy-160, cx+60, cy-120], fill=(107, 142, 90))
    elif key == "nashi":
        circle(d, cx, cy+20, 120, (220, 200, 130))
        circle(d, cx, cy-90, 70, (220, 200, 130))
        d.rectangle([cx-5, cy-180, cx+5, cy-150], fill=(110, 90, 60))
    elif key == "suika":
        if variant == "cut":
            d.pieslice([110, 150, 402, 442], 180, 360, fill=(230, 70, 70))
            d.arc([110, 150, 402, 442], 180, 360, fill=(60, 130, 70), width=22)
            for sx, sy in [(200, 250), (256, 230), (312, 250), (230, 300), (282, 300)]:
                d.ellipse([sx-5, sy-8, sx+5, sy+8], fill=(40, 40, 40))
        else:
            circle(d, cx, cy, 135, (60, 130, 70))
            for ox in (-80, -30, 20, 70):
                d.arc([cx+ox-30, cy-135, cx+ox+30, cy+135], 270, 90, fill=(40, 90, 50), width=14)
    else:
        circle(d, cx, cy, 120, (180, 180, 180))
    if variant == "held" and key != "ringo":
        d.rectangle([cx-150, cy+140, cx+150, cy+185], fill=(230, 200, 170))
    if variant == "pile" and key != "ringo":
        pass
    return im

def draw_other(key, variant="main"):
    bg = {"main": (250, 246, 238), "alt": (238, 244, 235), "ctx": (244, 238, 244)}.get(variant, (250, 246, 238))
    im, d = canvas(bg)
    if key == "akai":
        d.rectangle([120, 120, 392, 392], fill=(210, 60, 50))
    elif key == "kiiroi":
        d.rectangle([120, 120, 392, 392], fill=(240, 210, 70))
    elif key == "amai":
        circle(d, 256, 256, 110, (255, 255, 255), outline=(200, 160, 200), w=8)
        d.arc([176, 176, 336, 336], 0, 300, fill=(230, 120, 180), width=18)
    elif key == "oishii":
        circle(d, 256, 256, 130, (255, 220, 120))
        circle(d, 210, 220, 16, (60, 60, 60)); circle(d, 302, 220, 16, (60, 60, 60))
        d.arc([196, 250, 316, 340], 10, 170, fill=(60, 60, 60), width=10)
    elif key == "taberu":
        circle(d, 256, 270, 120, (240, 200, 170))
        d.pieslice([196, 250, 316, 350], 0, 180, fill=(150, 60, 60))
        circle(d, 380, 180, 40, (210, 60, 50))
    elif key == "toru":
        d.rectangle([180, 250, 332, 360], fill=(230, 200, 170))
        circle(d, 256, 200, 60, (210, 60, 50))
    else:
        circle(d, 256, 256, 120, (180, 180, 180))
    return im

def draw_kana(key, variant="main"):
    from PIL import ImageFont
    bg = {"main": (250, 246, 238), "alt": (238, 244, 235), "ctx": (244, 238, 244)}.get(variant, (250, 246, 238))
    im, d = canvas(bg)
    char = key.split(".")[-1]
    # 口型示意
    mouths = {"a": (150, 110), "i": (170, 40), "u": (80, 70), "e": (130, 75), "o": (110, 110)}
    mw, mh = mouths.get(char, (120, 90))
    cx, cy = 256, 360
    d.ellipse([cx-mw, cy-mh, cx+mw, cy+mh], fill=(200, 120, 110), outline=(150, 80, 70), width=5)
    try:
        font = ImageFont.truetype(os.path.expanduser("~/.fonts/msyh.ttf"), 200)
        d.text((256, 150), char, font=font, fill=(58, 58, 50), anchor="mm")
    except Exception:
        pass
    return im

KANA_KEYS = {"ja.kana.a", "ja.kana.i", "ja.kana.u", "ja.kana.e", "ja.kana.o"}

FRUIT_KEYS = {"ja.word.ringo": "ringo", "ja.word.mikan": "mikan", "ja.word.banana": "banana",
              "ja.word.ichigo": "ichigo", "ja.word.budou": "budou", "ja.word.momo": "momo",
              "ja.word.nashi": "nashi", "ja.word.suika": "suika"}
VARIANTS = ["whole", "cut", "pile", "held", "eaten"]

def main():
    items = list(csv.DictReader(open(os.path.join(CONTENT, "items.csv"), encoding="utf-8")))
    sents = list(csv.DictReader(open(os.path.join(CONTENT, "sentences.csv"), encoding="utf-8")))
    scenes = json.load(open(os.path.join(CONTENT, "scenes.json"), encoding="utf-8"))["scenes"]

    dbp = os.path.join(PACKDIR, "content.db")
    if os.path.exists(dbp): os.unlink(dbp)
    db = sqlite3.connect(dbp)
    db.executescript("""
    CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
    CREATE TABLE license(license_id TEXT PRIMARY KEY, name TEXT, url TEXT, allow_redistribute INT, allow_modify INT, attribution_required INT);
    CREATE TABLE item(item_id TEXT PRIMARY KEY, kind TEXT, ja TEXT, reading TEXT, pos TEXT, stage INT, domain TEXT, register TEXT, gloss_ja_simple TEXT, audio_primary TEXT, image_primary TEXT, license_id TEXT, status TEXT, unit TEXT);
    CREATE TABLE media(media_id TEXT PRIMARY KEY, type TEXT, path TEXT, sha256 TEXT, bytes INT, variant TEXT, license_id TEXT);
    CREATE TABLE item_media(item_id TEXT, media_id TEXT, role TEXT, variant TEXT, PRIMARY KEY(item_id, media_id, role));
    CREATE TABLE scene(scene_id TEXT PRIMARY KEY, title_ja TEXT, place_id TEXT, stage INT, bg TEXT);
    CREATE TABLE scene_turn(turn_id TEXT PRIMARY KEY, scene_id TEXT, turn_no INT, ja TEXT, reading TEXT, audio_media_id TEXT);
    CREATE TABLE relation(src_id TEXT, dst_id TEXT, rel_type TEXT, weight REAL, PRIMARY KEY(src_id, dst_id, rel_type));
    """)
    for lid, (name, url, rd, mod, att) in LICENSES.items():
        db.execute("INSERT INTO license VALUES(?,?,?,?,?,?)", (lid, name, url, rd, mod, att))
    db.execute("INSERT INTO meta VALUES('pack_id','core')")
    db.execute("INSERT INTO meta VALUES('schema_version',?)", (str(SCHEMA),))
    db.execute("INSERT INTO meta VALUES('note','MVP placeholder audio/images; replace before release')")

    media_rows = []
    def add_media(mid, mtype, path, variant, lic):
        full = os.path.join(PACKDIR, path)
        h = sha256(full); b = os.path.getsize(full)
        db.execute("INSERT INTO media VALUES(?,?,?,?,?,?,?)", (mid, mtype, path, h, b, variant, lic))
        return mid

    # 词条 + 音频 + 图片
    for it in items:
        iid = it["item_id"]
        key = iid.split(".")[-1]
        # 音频：正常 + 慢速
        a_norm = f"audio/words/{key}.ogg"; a_slow = f"audio/words/{key}_slow.ogg"
        synth(it["ja"], os.path.join(PACKDIR, a_norm), 1.0)
        synth(it["ja"], os.path.join(PACKDIR, a_slow), 0.75)
        m_norm = add_media(f"med.{key}.audio", "audio", a_norm, "normal", "openjtalk-mei")
        m_slow = add_media(f"med.{key}.audio_slow", "audio", a_slow, "slow", "openjtalk-mei")
        db.execute("INSERT INTO item_media VALUES(?,?,?,?)", (iid, m_norm, "audio_word", "normal"))
        db.execute("INSERT INTO item_media VALUES(?,?,?,?)", (iid, m_slow, "audio_word", "slow"))
        # 图片
        if iid in FRUIT_KEYS:
            variants = VARIANTS
        else:
            variants = ["main", "alt", "ctx"]
        img_primary = None
        for v in variants:
            if iid in FRUIT_KEYS:
                im = draw_fruit(FRUIT_KEYS[iid], v)
            elif iid in KANA_KEYS:
                im = draw_kana(iid, v)
            else:
                im = draw_other(key, v)
            rel = f"images/{key}_{v}.webp"
            im.save(os.path.join(PACKDIR, rel), "WEBP", quality=82)
            mid = add_media(f"med.{key}.{v}", "image", rel, v, "placeholder-self")
            db.execute("INSERT INTO item_media VALUES(?,?,?,?)", (iid, mid, "main" if img_primary is None else "alt", v))
            if img_primary is None: img_primary = rel
        db.execute("INSERT INTO item VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (iid, it["kind"], it["ja"], it["reading"], it["pos"], int(it["stage"]),
                    it["domain"], it["register"], it["gloss_ja_simple"], a_norm, img_primary,
                    "placeholder-self", "reviewed-placeholder", it["unit"]))

    # 句子（作为 sentence item）+ 音频 + 场景
    for s in sents:
        sid = s["sent_id"]; key = sid.split(".")[-1]
        a = f"audio/sent/{key}.ogg"
        synth(s["ja"], os.path.join(PACKDIR, a), 1.0)
        mid = add_media(f"med.{sid}.audio", "audio", a, "normal", "openjtalk-mei")
        db.execute("INSERT INTO item VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (sid, "sentence", s["ja"], s["reading"], "sentence", int(s["stage"]),
                    "dialog", s["register"], "", a, "", "openjtalk-mei", "reviewed-placeholder", s["unit"]))
        db.execute("INSERT INTO item_media VALUES(?,?,?,?)", (sid, mid, "audio_word", "normal"))
        for ref in s["items"].split(";"):
            if ref: db.execute("INSERT OR IGNORE INTO relation VALUES(?,?,?,?)", (sid, ref, "uses", 1.0))

    for sc in scenes:
        db.execute("INSERT INTO scene VALUES(?,?,?,?,?)",
                   (sc["scene_id"], sc["title_ja"], sc["place_id"], sc["stage"], sc["bg"]))
        for i, sid in enumerate(sc["turns"]):
            row = db.execute("SELECT ja,reading,audio_primary FROM item WHERE item_id=?", (sid,)).fetchone()
            amid = db.execute("SELECT media_id FROM item_media WHERE item_id=? AND role='audio_word'", (sid,)).fetchone()
            db.execute("INSERT INTO scene_turn VALUES(?,?,?,?,?,?)",
                       (f"{sc['scene_id']}.t{i}", sc["scene_id"], i, row[0], row[1], amid[0] if amid else None))

    # 关系：水果 is_a くだもの（用 ringo 代表类别锚点）+ 颜色/味道
    for fid in FRUIT_KEYS:
        db.execute("INSERT OR IGNORE INTO relation VALUES(?,?,?,?)", (fid, "ja.word.ringo", "related", 0.5))
    db.execute("INSERT OR IGNORE INTO relation VALUES('ja.word.ringo','ja.word.akai','characteristic',1.0)")
    db.execute("INSERT OR IGNORE INTO relation VALUES('ja.word.banana','ja.word.kiiroi','characteristic',1.0)")
    db.execute("INSERT OR IGNORE INTO relation VALUES('ja.word.mikan','ja.word.amai','characteristic',1.0)")

    db.commit()
    assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    n_item = db.execute("SELECT COUNT(*) FROM item").fetchone()[0]
    n_media = db.execute("SELECT COUNT(*) FROM media").fetchone()[0]
    db.close()

    # manifest
    files = []
    for root, _, fns in os.walk(PACKDIR):
        for fn in fns:
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, PACKDIR).replace(os.sep, "/")
            files.append({"path": rel, "bytes": os.path.getsize(full), "sha256": sha256(full)})
    manifest = {
        "schema": "knspack/v1", "pack_id": "core", "version": "1.0.0",
        "min_app_version": "0.0.1", "content_stage_min": 2, "content_stage_max": 3,
        "total_bytes": sum(f["bytes"] for f in files), "file_count": len(files),
        "files": files, "licenses": list(LICENSES.keys()),
        "note": "MVP placeholder content",
    }
    mp = os.path.join(PACKDIR, "manifest.json")
    json.dump(manifest, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # 打包
    packp = os.path.join(BUILD, "core.knspack")
    with zipfile.ZipFile(packp, "w", zipfile.ZIP_STORED) as z:
        for root, _, fns in os.walk(PACKDIR):
            for fn in fns:
                full = os.path.join(root, fn)
                z.write(full, os.path.relpath(full, PACKDIR))
    report = {"items": n_item, "media": n_media, "files": len(files),
              "pack_bytes": os.path.getsize(packp), "pack_sha256": sha256(packp),
              "pack": packp}
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    json.dump(report, open(os.path.join(ROOT, "reports", "build-core.json"), "w"), indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
