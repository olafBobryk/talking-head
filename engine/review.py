from media import ROOT,Path,read,save,run,ff,require,probe,Fraction,json
from html import escape
import shutil
def eyes(video,words,path):
    report=json.loads(run("node",ROOT/"engine/check.mjs","eyes",video,words))
    save(path,report)
    return report["status"]
def board(job,folder,tl,plan,kind,meta):
    media=folder/"preview.mp4"
    out=folder/"board"; out.mkdir()
    proxy=out/"review.mp4"
    if media.stat().st_size<=15000000:
        shutil.copyfile(media,proxy)
    else:
        kb=int(106000/tl['duration'])-80
        require(kb>80,"This video exceeds the board's short-form limit. Use a smaller segment.")
        ff("-i",media,"-vf","scale='min(540,iw)':-2","-c:v","libx264","-b:v",f"{kb}k","-maxrate",f"{kb}k","-bufsize",f"{kb}k","-c:a","aac","-b:a","64k",proxy)
    spans=[]; words=[]
    for j,x in enumerate(tl["pieces"]):
        name=f"still{j}.jpg"
        ff("-ss",x['a']+(x['b']-x['a'])/3,"-i",proxy,"-frames:v",1,"-vf","scale=160:-2",out/name)
        spans.append(dict(name=x["label"],a=x["a"],b=x["b"],thumb=name))
        p=ROOT/"videos"/job["id"]/("clip"+str(x["clip"]))/"words.json"
        if p.exists():
            for word in read(p):
                if x["start"]<=word["t"]<x["end"]:
                    words.append(dict(w=word["w"],t=x["a"]+(word["t"]-x["start"])/tl["speed"]))
    save(folder/"words.json",words)
    cfg=dict(title=f"{job['id']} · {kind.title()}",boardTitle="Review this edit",
        aspect=f"{meta['width']}/{meta['height']}",localOnly=True,
        hint="Click the picture to mark a change. Copy your notes into chat.",
        base="base",videos={"base":{"src":"review.mp4"}},spans=spans,slots=plan.get("slots",[]))
    if "cutdown" in plan: cfg["cutdown"]=plan["cutdown"]
    if not cfg["slots"] and "cutdown" not in cfg: cfg["reviewOnly"]=True
    for i,alt in enumerate(plan.get("alternates",[])):
        name=f"option{i}.mp4"
        shutil.copyfile(Path(alt["file"]).expanduser(),out/name)
        require(alt["id"] not in cfg["videos"],"Duplicate option.")
        cfg["videos"][alt["id"]]={"src":name,"start":float(alt.get("start",0))}
    save(out/"board.json",cfg)
    player=ROOT/".cache/track-board/player.html"
    run("node",ROOT/"board/scripts/make-board.mjs",out/"board.json",out,
        player if player.is_file() else ROOT/"board/assets/track-template.html")
    return eyes(media,folder/"words.json",folder/"gaze.json")
def project_map():
    run("node",ROOT/"engine/map.mjs")
    items=[]
    for p in sorted((ROOT/"videos").glob("*/job.json"),key=lambda x:x.stat().st_mtime,reverse=True):
        job=read(p)
        links=[]
        for r in job["rounds"]:
            href=f"videos/{job['id']}/rounds/{r['id']}/board/index.html"
            links.append(f'<a href="{href}">{r["kind"].title()} · {r["id"]} {"✓" if r.get("approval") else ""}</a>')
        if job.get("master"): links.append(f'<a href="videos/{job["id"]}/master.mp4">View master ↗</a>')
        items.append(f'<article><small>{escape(job["mode"])} / {escape(job["stage"].replace("_"," "))}</small><h2>{escape(job["id"])}</h2><p>{escape(job["next"])}</p>{" ".join(links)}</article>')
    settings=read(ROOT/"preferences.json")
    html="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>Video project</title><style>
body{font:17px/1.55 system-ui;background:#f6f5f0;color:#142d2c;max-width:900px;margin:6vw auto;padding:0 6vw}
h1{font-size:clamp(36px,6vw,72px);line-height:1;letter-spacing:-.06em} h2{margin:.25em 0}
article,aside{border-top:1px solid #bec6bf;padding:24px 0}
small{color:#196758;text-transform:uppercase;letter-spacing:.1em;font-weight:650}
a{display:inline-block;background:#124e44;color:white;padding:8px 14px;border-radius:20px;text-decoration:none;margin:4px 0}
a:hover{background:#187b69}</style><small>Talking head / Local workspace</small><h1>Your video project</h1>
<p>Choose takes → Approve opening → Review full edit → Export master → Save lessons</p>
<p>The master is your final file. A check mark identifies an approved preview.</p>"""
    html+="".join(items) or "<article>Open an agent here and say “I’m making a video.”</article>"
    html+="<aside><small>Defaults for new videos</small><p>"+escape(" · ".join(f"{k} {v}" for k,v in settings.items()))+"</p></aside>"
    (ROOT/"Map.html").write_text(html,encoding="utf-8")

