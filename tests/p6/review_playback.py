"""Build the local C review player from two capture_moves runs and the review notes."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "logs/p6"


def capture(tag):
    folder = LOG / tag
    shots = sorted(int(p.stem) for p in folder.glob("*.jpg") if p.stem.isdigit())
    trace = [list(map(int, line.split(",")[1:4:2])) for line in
             (folder / "run.csv").read_text("utf8", errors="replace").splitlines()
             if line.startswith("KOF,") and line.split(",")[2] == "1"]
    windows = json.loads((folder / "windows.json").read_text("utf-8-sig"))
    for w in windows:
        rows = trace[w["From"]:w["To"] + 1]
        anchor = next(t for t, s in rows if s == w["State"] or (w["State"] == 800 and s == 810))
        frames = [t for t in shots if rows[0][0] <= t <= rows[-1][0]]
        if not frames:
            raise ValueError(f"Missing images for {tag} #{w['Idx']}")
        yield (w["Idx"], w["State"], w["Keys"]), dict(tag=tag, start=anchor, frames=frames)


def data():
    notes = {}
    for row in (ROOT / "docs/P6.5-archer-C-review.md").read_text("utf8").splitlines():
        fields = [v.strip() for v in row.split("|")]
        if len(fields) > 2 and fields[1].isdigit():
            notes[int(fields[1])] = fields[-2]
    seen = set()
    for (key, left), (other, right) in zip(capture("review-before"), capture("review-final"), strict=True):
        if key != other:
            raise ValueError(f"Different recipes {key} / {other}")
        idx, state, keys = key
        label = f"{idx:02}　{keys}　·　{state}" + ("　远距" if idx in seen else "")
        seen.add(idx)
        yield dict(label=label, note=notes[state] + (notes[810] if state == 800 else ""),
                   sides=[left, right])


PAGE = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Archer · 实机对照</title>
<style>
body{background:#0e1521;color:#ecf3fc;font:16px/1.6 system-ui;margin:4vh auto;width:94%;max-width:1536px}
main,nav,header,section{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
header{justify-content:space-between}h1{font-size:21px}main{margin:18px 0}
figure{margin:0;flex:1 1 370px;overflow:hidden}figcaption{color:#7ee2dc}
img{display:block;width:100%;margin-top:6px}button,select{font:inherit;color:inherit;background:#1d3149;
border:1px solid #395470;border-radius:6px;padding:6px 12px;cursor:pointer}
button:hover{background:#2d5274}input{flex:1;min-width:140px;accent-color:#74eee0}
small{color:#a7bbd1}p{border-left:3px solid #74eee0;padding-left:14px}
</style>
<header><h1>Archer　/　逐招实机对照</h1>
<nav><button id="prev">上一招</button><select id="move" aria-label="招式"></select><button id="next">下一招</button></nav></header>
<main><figure><figcaption>修前　6267997　<small></small></figcaption><img alt="修前"></figure>
<figure><figcaption>修后　C 批次　<small></small></figcaption><img alt="修后"></figure></main>
<section><button id="play">暂停</button><button id="back">上一张</button><button id="forward">下一张</button>
<select id="speed" aria-label="速度"><option value="1">1×</option><option value=".5" selected>0.5×</option>
<option value=".25">0.25×</option><option value=".125">0.125×</option></select>
<input id="scrub" type="range" aria-label="采样进度"></section>
<p id="note"></p><small>按目标状态首次出现对齐两侧，保留起手和收招。按 60 tick/s 估算速度，窗口截图与探针异步，缺帧沿用最近样本。G 为截取时读到的游戏时间。无音轨。</small>
<script>
const moves=__DATA__, el=id=>document.getElementById(id), move=el('move'), scrub=el('scrub')
let sides, ticks, t, playing=true, last=performance.now()
moves.forEach(m=>move.add(new Option(m.label)))
function render(){
  scrub.value=Math.floor(t)
  sides.forEach((side,i)=>{
    const g=side.frames.findLast(f=>f<=side.start+Math.floor(t))??side.frames[0]
    const fig=document.querySelectorAll('figure')[i], img=fig.querySelector('img')
    const src=side.tag+'/'+g+'.jpg'
    if(img.getAttribute('src')!==src){
      img.src=src
      fig.querySelector('small').textContent='G '+g
    }
  })
}
function choose(i){
  move.selectedIndex=(i+moves.length)%moves.length
  const m=moves[move.selectedIndex]
  el('note').textContent=m.note
  sides=m.sides
  ticks=[...new Set(sides.flatMap(s=>s.frames.map(g=>g-s.start)))].sort((a,b)=>a-b)
  scrub.min=t=ticks[0]
  scrub.max=ticks.at(-1)
  render()
}
function pause(value){playing=!value;el('play').textContent=playing?'暂停':'播放'}
el('prev').onclick=()=>choose(move.selectedIndex-1)
el('next').onclick=()=>choose(move.selectedIndex+1)
move.onchange=()=>choose(move.selectedIndex)
el('play').onclick=()=>pause(playing)
scrub.oninput=()=>{pause(true);t=+scrub.value;render()}
el('back').onclick=()=>{pause(true);t=ticks.findLast(n=>n<Math.floor(t))??ticks.at(-1);render()}
el('forward').onclick=()=>{pause(true);t=ticks.find(n=>n>t)??ticks[0];render()}
function loop(now){
  if(playing){
    t+=Math.min(100,now-last)*.06*Number(el('speed').value)
    if(t>ticks.at(-1)+7)t=ticks[0]
    render()
  }
  last=now
  requestAnimationFrame(loop)
}
choose(11)
requestAnimationFrame(loop)
</script></html>"""


if __name__ == "__main__":
    path = LOG / "archer-C-review.html"
    path.write_text(PAGE.replace("__DATA__", json.dumps(list(data())).replace("</", "<\\/")), "utf8")
    print(path)
