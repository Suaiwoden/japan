#!/usr/bin/env python3
"""生成「くだもの」学习闭环的交互预览 HTML（镜像 Android 课程逻辑，内嵌真实音频/图片）。
这是预览版，便于在平板浏览器立即体验；正式交付仍是 Android APK。
用法：.venv-ja/bin/python pipeline/build_preview.py
"""
import base64, json, os, sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "pipeline", "build", "core", "1.0.0")
OUT = os.path.join(ROOT, "pipeline", "build", "kudamono-preview.html")

def b64(rel):
    with open(os.path.join(PACK, rel), "rb") as f:
        return base64.b64encode(f.read()).decode()

db = sqlite3.connect(os.path.join(PACK, "content.db"))
FRUITS = ["ja.word.ringo","ja.word.mikan","ja.word.banana","ja.word.ichigo",
          "ja.word.budou","ja.word.momo","ja.word.nashi","ja.word.suika"]

words = {}
for iid, ja, img in db.execute("SELECT item_id,ja,image_primary FROM item WHERE kind='word'"):
    key = iid.split(".")[-1]
    words[iid] = {"id": iid, "ja": ja, "img": b64(img),
                  "audio": b64(f"audio/words/{key}.ogg"),
                  "slow": b64(f"audio/words/{key}_slow.ogg")}

sents = []
for sid, ja in db.execute("SELECT item_id,ja FROM item WHERE kind='sentence' ORDER BY item_id"):
    key = sid.split(".")[-1]
    fruit = next((f for f in FRUITS if words[f]["ja"] in ja), None)
    if not fruit: continue
    sents.append({"id": sid, "ja": ja, "fruit": fruit, "audio": b64(f"audio/sent/{key}.ogg")})

data = {"words": words, "fruits": FRUITS, "sents": sents}
payload = json.dumps(data, ensure_ascii=False)

html = """<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>ことばの世界 · くだもの</title>
<style>
:root{--leaf:#6B8E5A;--paper:#FAF6EE;--ink:#3A3A32;--soft:#7A7A6C}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;font-family:"Hiragino Sans","Noto Sans JP",system-ui,sans-serif;background:var(--paper);color:var(--ink)}
#app{max-width:560px;margin:0 auto;padding:20px;min-height:100vh}
h1{font-size:28px;margin:8px 0}
.sub{color:var(--soft);font-size:14px}
.card{background:#fff;border-radius:16px;padding:20px;margin:16px 0;box-shadow:0 1px 4px rgba(0,0,0,.06)}
.btn{display:inline-block;background:var(--leaf);color:#fff;border:none;border-radius:12px;padding:14px 22px;font-size:16px;cursor:pointer;width:100%}
.btn.ghost{background:#fff;color:var(--leaf);border:2px solid var(--leaf)}
.row{display:flex;gap:12px}.row>*{flex:1}
img.pic{width:100%;border-radius:14px;background:#E8E2D4;display:block}
.word{font-size:34px;font-weight:700;text-align:center;margin:14px 0}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:16px 0}
.opt{background:#fff;border:3px solid transparent;border-radius:14px;padding:8px;cursor:pointer}
.opt img{width:100%;height:130px;object-fit:contain}
.opt.correct{border-color:var(--leaf)}.opt.dim{border-color:#D8D2C4}
.fb{font-size:20px;font-weight:700;margin:12px 0;min-height:28px}
.fb.ok{color:var(--leaf)}.fb.no{color:#B06A3A}
.top{display:flex;align-items:center;gap:12px;margin-bottom:12px}
.back{font-size:24px;color:var(--leaf);cursor:pointer}
.count{margin-left:auto;color:var(--soft);font-size:14px}
.center{text-align:center;padding-top:60px}
.lex{display:flex;align-items:center;gap:16px;background:#fff;border-radius:14px;padding:12px;margin:10px 0;cursor:pointer}
.lex img{width:64px;height:64px;object-fit:contain;border-radius:10px}
.lex .w{font-size:22px;font-weight:700}
.note{color:var(--soft);font-size:12px;margin-top:20px}
</style></head><body><div id="app"></div>
<script>
const DATA = __PAYLOAD__;
const W = DATA.words, FR = DATA.fruits, SE = DATA.sents;
const app = document.getElementById('app');
const store = {
  get learned(){return +(localStorage.getItem('kns_learned')||0)},
  set learned(v){localStorage.setItem('kns_learned',v)},
  get done(){return localStorage.getItem('kns_done')==='1'},
  set done(v){localStorage.setItem('kns_done',v?'1':'0')},
  reset(){localStorage.removeItem('kns_learned');localStorage.removeItem('kns_done')}
};
let audio = new Audio();
function play(b64,slow){audio.pause();audio.src='data:audio/ogg;base64,'+b64;audio.playbackRate=slow?0.75:1;audio.play().catch(()=>{});}
function shuffle(a){a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;}
function img(id){return 'data:image/webp;base64,'+W[id].img;}

let steps=[],idx=0,answered=null,score=0,slow=false,quizTotal=0;
function build(){
  steps=[{t:'intro'}];
  FR.forEach(f=>steps.push({t:'contact',id:f}));
  FR.forEach(f=>{const others=shuffle(FR.filter(x=>x!==f)).slice(0,3);steps.push({t:'quiz',prompt:f,correct:f,opts:shuffle(others.concat([f])),sent:false});});
  shuffle(SE).slice(0,6).forEach(s=>{const others=shuffle(FR.filter(x=>x!==s.fruit)).slice(0,3);steps.push({t:'quiz',prompt:s.id,correct:s.fruit,opts:shuffle(others.concat([s.fruit])),sent:true,ja:s.ja,audio:s.audio});});
  steps.push({t:'done'});
  quizTotal=steps.filter(s=>s.t==='quiz').length;
}
function render(){
  const s=steps[idx];
  if(!s){home();return;}
  if(s.t==='intro'){app.innerHTML=`<div class="top"><span class="back" onclick="home()">←</span><b>くだもの</b><span class="count">${idx+1}/${steps.length}</span></div>
    <div class="card"><h1>くだものや</h1><p class="sub">えを 見て、おとを きいて</p></div><button class="btn" onclick="next()">はじめる</button>`;}
  else if(s.t==='contact'){const w=W[s.id];app.innerHTML=`<div class="top"><span class="back" onclick="home()">←</span><b>くだもの</b><span class="count">${idx+1}/${steps.length}</span></div>
    <img class="pic" src="${img(s.id)}"><div class="word">${w.ja}</div>
    <div class="row"><button class="btn ghost" onclick="play(W['${s.id}'].audio,slow)">🔊 きく</button><button class="btn ghost" onclick="slow=!slow;render()">${slow?'ゆっくり ✓':'ゆっくり'}</button></div>
    <div style="height:20px"></div><button class="btn" onclick="next()">つぎへ</button>`;play(w.audio,slow);}
  else if(s.t==='quiz'){const ja=s.sent?s.ja:W[s.prompt].ja;const au=s.sent?s.audio:W[s.prompt].audio;
    let grid=s.opts.map(o=>`<div class="opt ${answered===null?'':(o===s.correct?'correct':'dim')}" onclick="answer('${o}')"><img src="${img(o)}"></div>`).join('');
    let fb=answered===true?'<div class="fb ok">⭕ せいかい！</div>':answered===false?'<div class="fb no">❌ おしい！もういちど きいて</div>':'<div class="fb sub">えを タップして こたえて</div>';
    app.innerHTML=`<div class="top"><span class="back" onclick="home()">←</span><b>くだもの</b><span class="count">${idx+1}/${steps.length}</span></div>
    <p class="sub">きいて、えを えらぼう</p><div class="row" style="align-items:center"><button class="btn ghost" style="flex:0 0 auto;width:auto" onclick="play('${au}',slow)">🔊 もういちど</button><span style="font-size:18px">${ja}</span></div>
    <div class="grid">${grid}</div>${fb}${answered!==null?'<button class="btn" onclick="next()">つぎへ</button>':''}`;
    if(answered===null)play(au,slow);}
  else if(s.t==='done'){finish();}
}
function answer(o){if(answered!==null)return;const s=steps[idx];answered=(o===s.correct);if(answered)score++;
  if(answered){store.learned=Math.max(store.learned, new Set(JSON.parse(localStorage.getItem('kns_set')||'[]')).add(s.correct).size);let set=new Set(JSON.parse(localStorage.getItem('kns_set')||'[]'));set.add(s.correct);localStorage.setItem('kns_set',JSON.stringify([...set]));store.learned=set.size;}
  render();}
function next(){answered=null;if(idx<steps.length-1){idx++;render();}else finish();}
function finish(){store.done=true;app.innerHTML=`<div class="center"><div style="font-size:56px">🎉</div><h1>よくできました！</h1><p class="sub">せいかい ${score}/${quizTotal}</p><p class="sub">まなんだ ことば: ${store.learned}</p><div style="height:24px"></div><button class="btn" onclick="home()">ホームへ</button></div>`;}
function start(){build();idx=0;score=0;answered=null;render();}
function lexicon(){let rows=Object.values(W).map(w=>`<div class="lex" onclick="play('${w.audio}',false)"><img src="data:image/webp;base64,${w.img}"><div><div class="w">${w.ja}</div><div class="sub">🔊 タップで きく</div></div></div>`).join('');
  app.innerHTML=`<div class="top"><span class="back" onclick="home()">←</span><b>ずかん</b></div>${rows}`;}
function settings(){app.innerHTML=`<div class="top"><span class="back" onclick="home()">←</span><b>せってい</b></div>
  <div class="card"><p>がくしゅうデータを リセット</p><button class="btn ghost" onclick="store.reset();localStorage.removeItem('kns_set');home()">リセットする</button></div>
  <p class="note">预览版 · 镜像 Android 课程逻辑 · 音频/图片为占位素材<br>学习界面日语沉浸；正式版为可安装 APK。</p>`;}
function home(){audio.pause();app.innerHTML=`<h1>ことばの世界</h1><p class="sub">おとと えで せかいを しろう</p>
  <div class="card"><h1 style="font-size:22px">くだもの</h1><p class="sub">${store.done?'もう一度学ぶ':'はじめて学ぶ'}</p><div style="height:12px"></div><button class="btn" onclick="start()">${store.done?'もういちど':'はじめる'}</button></div>
  <div class="row"><button class="btn ghost" onclick="lexicon()">ずかん</button><button class="btn ghost" onclick="settings()">せってい</button></div>
  <p class="sub" style="margin-top:20px">まなんだ ことば: ${store.learned}</p>`;}
home();
if(location.search.includes('selftest')){try{start();let g=0;while(steps[idx]&&steps[idx].t!=='done'&&g++<300){const s=steps[idx];if(s.t==='quiz')answer(s.correct);next();}finish();document.title='SELFTEST_OK score='+score+'/'+quizTotal+' learned='+store.learned;}catch(e){document.title='SELFTEST_ERR '+e.message;}}
</script></body></html>"""
html = html.replace("__PAYLOAD__", payload)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print("preview:", OUT, os.path.getsize(OUT), "bytes")
