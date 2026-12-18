#!/usr/bin/env python3
"""生成多单元（くだもの/おと）+ 复习 的交互预览 HTML，镜像 Android 课程逻辑。"""
import base64, json, os, sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "pipeline", "build", "core", "1.0.0")
OUT = os.path.join(ROOT, "pipeline", "build", "kudamono-preview.html")

def b64(rel):
    with open(os.path.join(PACK, rel), "rb") as f:
        return base64.b64encode(f.read()).decode()

db = sqlite3.connect(os.path.join(PACK, "content.db"))
words = {}
for iid, ja, img, unit in db.execute("SELECT item_id,ja,image_primary,unit FROM item WHERE kind='word'"):
    key = iid.split(".")[-1]
    words[iid] = {"id": iid, "ja": ja, "unit": unit, "img": b64(img),
                  "audio": b64(f"audio/words/{key}.ogg"), "slow": b64(f"audio/words/{key}_slow.ogg")}
sents = []
FR = [k for k, v in words.items() if v["unit"] == "kudamono" and k.startswith("ja.word.") and k not in
      ("ja.word.oishii", "ja.word.akai", "ja.word.kiiroi", "ja.word.amai")]
for sid, ja in db.execute("SELECT item_id,ja FROM item WHERE kind='sentence' ORDER BY item_id"):
    key = sid.split(".")[-1]
    fruit = next((f for f in FR if words[f]["ja"] in ja), None)
    if not fruit: continue
    sents.append({"id": sid, "ja": ja, "fruit": fruit, "audio": b64(f"audio/sent/{key}.ogg")})
data = {"words": words, "fruits": FR, "vowels": ["ja.kana.a","ja.kana.i","ja.kana.u","ja.kana.e","ja.kana.o"], "sents": sents}
payload = json.dumps(data, ensure_ascii=False)

html = r"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>ことばの世界</title>
<style>
:root{--leaf:#6B8E5A;--paper:#FAF6EE;--ink:#3A3A32;--soft:#7A7A6C}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;font-family:"Hiragino Sans","Noto Sans JP",system-ui,sans-serif;background:var(--paper);color:var(--ink)}
#app{max-width:560px;margin:0 auto;padding:20px;min-height:100vh}
h1{font-size:28px;margin:8px 0}.sub{color:var(--soft);font-size:14px}
.card{background:#fff;border-radius:16px;padding:20px;margin:14px 0;box-shadow:0 1px 4px rgba(0,0,0,.06)}
.btn{background:var(--leaf);color:#fff;border:none;border-radius:12px;padding:14px 22px;font-size:16px;cursor:pointer;width:100%}
.btn:disabled{opacity:.4}.btn.ghost{background:#fff;color:var(--leaf);border:2px solid var(--leaf)}
.row{display:flex;gap:12px}.row>*{flex:1}
img.pic{width:100%;border-radius:14px;background:#E8E2D4;display:block}
.word{font-size:34px;font-weight:700;text-align:center;margin:14px 0}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:16px 0}
.opt{background:#fff;border:3px solid transparent;border-radius:14px;padding:8px;cursor:pointer}
.opt img{width:100%;height:130px;object-fit:contain}
.opt.correct{border-color:var(--leaf)}.opt.dim{border-color:#D8D2C4}
.fb{font-size:20px;font-weight:700;margin:12px 0;min-height:28px}.fb.ok{color:var(--leaf)}.fb.no{color:#B06A3A}
.top{display:flex;align-items:center;gap:12px;margin-bottom:12px}.back{font-size:24px;color:var(--leaf);cursor:pointer}
.count{margin-left:auto;color:var(--soft);font-size:14px}.center{text-align:center;padding-top:60px}
.lex{display:flex;align-items:center;gap:16px;background:#fff;border-radius:14px;padding:12px;margin:10px 0;cursor:pointer}
.lex img{width:64px;height:64px;object-fit:contain;border-radius:10px}.lex .w{font-size:22px;font-weight:700}
.note{color:var(--soft);font-size:12px;margin-top:20px}
</style></head><body><div id="app"></div>
<script>
const DATA=__PAYLOAD__;const W=DATA.words,FR=DATA.fruits,VO=DATA.vowels,SE=DATA.sents;
const app=document.getElementById('app');let audio=new Audio();
function play(b,s){audio.pause();audio.src='data:audio/ogg;base64,'+b;audio.playbackRate=s?0.75:1;audio.play().catch(()=>{});}
function shuffle(a){a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;}
function img(id){return 'data:image/webp;base64,'+W[id].img;}
const M={get all(){return JSON.parse(localStorage.getItem('kns_m')||'{}')},set all(v){localStorage.setItem('kns_m',JSON.stringify(v))},
 get done(){return JSON.parse(localStorage.getItem('kns_done')||'{}')},set done(v){localStorage.setItem('kns_done',JSON.stringify(v))},
 reset(){localStorage.removeItem('kns_m');localStorage.removeItem('kns_done')}};
function learned(){return Object.values(M.all).filter(x=>x.state>=3).length;}
function due(){const n=Date.now();return Object.entries(M.all).filter(([k,v])=>v.state>=3&&v.due<=n).map(([k])=>k);}
function interval(c){return (c<=1?1:c==2?2:c==3?4:c==4?7:c==5?15:30)*86400000;}
function record(id,ok){const m=M.all;const p=m[id]||{state:0,correct:0};const streak=ok?p.correct+1:0;
 m[id]={state:ok?3:1,correct:streak,due:Date.now()+(ok?interval(streak):3600000)};M.all=m;}
let steps=[],idx=0,answered=null,score=0,slow=false,quizTotal=0,curUnit='kudamono',isReview=false;
function quizFor(target,pool,sent,ja,au){const others=shuffle(pool.filter(x=>x!==target)).slice(0,3);
 return {t:'quiz',prompt:sent?target:target,correct:target,opts:shuffle(others.concat([target])),sent:!!sent,ja:ja,audio:au};}
function build(unit){curUnit=unit;isReview=false;steps=[];
 if(unit==='oto'){VO.forEach(v=>steps.push({t:'contact',id:v}));VO.forEach(v=>steps.push(quizFor(v,VO,false,W[v].ja,W[v].audio)));}
 else{steps.push({t:'intro'});FR.forEach(f=>steps.push({t:'contact',id:f}));FR.forEach(f=>steps.push(quizFor(f,FR,false,W[f].ja,W[f].audio)));
  shuffle(SE).slice(0,6).forEach(s=>steps.push(quizFor(s.fruit,FR,true,s.ja,s.audio)));}
 steps.push({t:'done'});quizTotal=steps.filter(s=>s.t==='quiz').length;}
function buildReview(){isReview=true;steps=[];const d=due();const pool=Object.keys(W).filter(k=>W[k].img);
 d.forEach(id=>{if(W[id])steps.push(quizFor(id,pool,false,W[id].ja,W[id].audio));});steps.push({t:'done'});quizTotal=steps.filter(s=>s.t==='quiz').length;}
function title(){return isReview?'ふくしゅう':(curUnit==='oto'?'おと':'くだもの');}
function render(){const s=steps[idx];if(!s){home();return;}
 const top=`<div class="top"><span class="back" onclick="home()">←</span><b>${title()}</b><span class="count">${idx+1}/${steps.length}</span></div>`;
 if(s.t==='intro'){app.innerHTML=top+`<div class="card"><h1>くだものや</h1><p class="sub">えを 見て、おとを きいて</p></div><button class="btn" onclick="next()">はじめる</button>`;}
 else if(s.t==='contact'){const w=W[s.id];app.innerHTML=top+`<img class="pic" src="${img(s.id)}"><div class="word">${w.ja}</div>
  <div class="row"><button class="btn ghost" onclick="play(W['${s.id}'].audio,slow)">🔊 きく</button><button class="btn ghost" onclick="slow=!slow;render()">${slow?'ゆっくり ✓':'ゆっくり'}</button></div>
  <div style="height:20px"></div><button class="btn" onclick="next()">つぎへ</button>`;play(w.audio,slow);}
 else if(s.t==='quiz'){const ja=s.ja,au=s.audio;
  let grid=s.opts.map(o=>`<div class="opt ${answered===null?'':(o===s.correct?'correct':'dim')}" onclick="answer('${o}')"><img src="${img(o)}"></div>`).join('');
  let fb=answered===true?'<div class="fb ok">⭕ せいかい！</div>':answered===false?'<div class="fb no">❌ おしい！もういちど きいて</div>':'<div class="fb sub">えを タップして こたえて</div>';
  app.innerHTML=top+`<p class="sub">きいて、えを えらぼう</p><div class="row" style="align-items:center"><button class="btn ghost" style="flex:0 0 auto;width:auto" onclick="play('${au}',slow)">🔊 もういちど</button><span style="font-size:18px">${ja}</span></div>
  <div class="grid">${grid}</div>${fb}${answered!==null?'<button class="btn" onclick="next()">つぎへ</button>':''}`;
  if(answered===null)play(au,slow);}
 else if(s.t==='done'){finish();}}
function answer(o){if(answered!==null)return;const s=steps[idx];answered=(o===s.correct);if(answered)score++;record(s.correct,answered);render();}
function next(){answered=null;if(idx<steps.length-1){idx++;render();}else finish();}
function finish(){if(!isReview){const d=M.done;d[curUnit]=true;M.done=d;}
 app.innerHTML=`<div class="center"><div style="font-size:56px">🎉</div><h1>よくできました！</h1><p class="sub">せいかい ${score}/${quizTotal}</p><p class="sub">まなんだ ことば: ${learned()}</p><div style="height:24px"></div><button class="btn" onclick="home()">ホームへ</button></div>`;}
function start(unit){build(unit);idx=0;score=0;answered=null;render();}
function startReview(){if(due().length===0)return;buildReview();idx=0;score=0;answered=null;render();}
function lexicon(){let rows=Object.values(W).map(w=>`<div class="lex" onclick="play('${w.audio}',false)"><img src="data:image/webp;base64,${w.img}"><div><div class="w">${w.ja}</div><div class="sub">🔊 タップで きく</div></div></div>`).join('');
 app.innerHTML=`<div class="top"><span class="back" onclick="home()">←</span><b>ずかん</b></div>${rows}`;}
function settings(){app.innerHTML=`<div class="top"><span class="back" onclick="home()">←</span><b>せってい</b></div>
 <div class="card"><p>がくしゅうデータを リセット</p><button class="btn ghost" onclick="M.reset();home()">リセットする</button></div>
 <p class="note">预览版 · 镜像 Android 课程逻辑 · 占位素材</p>`;}
function unitCard(t,s,done,fn){return `<div class="card"><h1 style="font-size:22px">${t}</h1><p class="sub">${s}</p><div style="height:12px"></div><button class="btn" onclick="${fn}">${done?'もういちど':'はじめる'}</button></div>`;}
function home(){audio.pause();const d=M.done;const dc=due().length;
 app.innerHTML=`<h1>ことばの世界</h1><p class="sub">おとと えで せかいを しろう</p>
 ${unitCard('くだもの','えを 見て きく',d.kudamono,"start('kudamono')")}
 ${unitCard('おと','あ い う え お',d.oto,"start('oto')")}
 <div class="card"><h1 style="font-size:22px">ふくしゅう</h1><p class="sub">${dc>0?'いま '+dc+' こ':'いま は ないよ'}</p><div style="height:12px"></div><button class="btn" ${dc>0?'':'disabled'} onclick="startReview()">ふくしゅうする</button></div>
 <div class="row"><button class="btn ghost" onclick="lexicon()">ずかん</button><button class="btn ghost" onclick="settings()">せってい</button></div>
 <p class="sub" style="margin-top:20px">まなんだ ことば: ${learned()}</p>`;}
home();
if(location.search.includes('selftest')){try{start('kudamono');let g=0;while(steps[idx]&&steps[idx].t!=='done'&&g++<300){const s=steps[idx];if(s.t==='quiz')answer(s.correct);next();}
 start('oto');g=0;while(steps[idx]&&steps[idx].t!=='done'&&g++<300){const s=steps[idx];if(s.t==='quiz')answer(s.correct);next();}
 document.title='SELFTEST_OK learned='+learned()+' due='+due().length;}catch(e){document.title='SELFTEST_ERR '+e.message;}}
</script></body></html>"""
html = html.replace("__PAYLOAD__", payload)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print("preview:", OUT, os.path.getsize(OUT), "bytes")
