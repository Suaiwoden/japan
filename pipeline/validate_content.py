#!/usr/bin/env python3
"""内容自检：素材完整性 / 每词多图多音 / 引用有效 / 学习字段无中文 / manifest 哈希一致。"""
import json, os, re, sqlite3, sys, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "pipeline", "build", "core", "1.0.0")
db = sqlite3.connect(os.path.join(PACK, "content.db"))
errors, warns = [], []
CJK = re.compile(r"[\u4e00-\u9fff]")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(65536), b""): h.update(c)
    return h.hexdigest()

# manifest 校验
man = json.load(open(os.path.join(PACK, "manifest.json"), encoding="utf-8"))
for f in man["files"]:
    full = os.path.join(PACK, f["path"])
    if not os.path.exists(full): errors.append(f"missing file {f['path']}"); continue
    if sha(full) != f["sha256"]: errors.append(f"sha mismatch {f['path']}")

# 每词素材
for iid, ja in db.execute("SELECT item_id,ja FROM item WHERE kind='word'"):
    imgs = db.execute("SELECT COUNT(*) FROM item_media im JOIN media m ON im.media_id=m.media_id WHERE im.item_id=? AND m.type='image'", (iid,)).fetchone()[0]
    auds = db.execute("SELECT COUNT(*) FROM item_media im JOIN media m ON im.media_id=m.media_id WHERE im.item_id=? AND m.type='audio'", (iid,)).fetchone()[0]
    if imgs < 3: errors.append(f"{iid} images={imgs} (<3)")
    if auds < 2: errors.append(f"{iid} audio={auds} (<2)")

# 句子引用有效
for sid, in db.execute("SELECT item_id FROM item WHERE kind='sentence'"):
    for dst, in db.execute("SELECT dst_id FROM relation WHERE src_id=? AND rel_type='uses'", (sid,)):
        if not db.execute("SELECT 1 FROM item WHERE item_id=?", (dst,)).fetchone():
            errors.append(f"{sid} references missing {dst}")

# 学习字段无中文（ja/reading/gloss）
for iid, ja, reading, gloss in db.execute("SELECT item_id,ja,reading,gloss_ja_simple FROM item"):
    for field, val in (("ja", ja), ("reading", reading), ("gloss", gloss)):
        if val and CJK.search(val): errors.append(f"{iid}.{field} contains CJK: {val}")

print(f"items={db.execute('SELECT COUNT(*) FROM item').fetchone()[0]} "
      f"media={db.execute('SELECT COUNT(*) FROM media').fetchone()[0]} "
      f"files={len(man['files'])}")
if errors:
    print("FAIL:"); [print("  -", e) for e in errors]; sys.exit(1)
print("PASS: content validation ok")
