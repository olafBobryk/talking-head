#!/usr/bin/env python3
"""Project commands for a creator's agent."""
import sys, argparse, re, shutil, subprocess, json, os, datetime, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"engine"))
from media import require,save,read,run,probe,digest,analyse,render,compile_plan,MODEL,Fraction
from review import project_map,board,eyes

DEFAULT={"mode":"clean","speed":1.0,"pauses":"natural","fillers":"keep","takes":"complete fluent lines with eye contact"}
PREF=ROOT/"preferences.json"
def settings(current,changes):
    require(isinstance(changes,dict) and set(changes)<=set(DEFAULT),"Use only the documented editing preferences.")
    s={**current,**changes}
    require(s['mode'] in ('clean','free'),"My style is a personal service. DM @olaf.bobryk on Instagram. Choose clean or free to continue here.")
    require(type(s["speed"]) in (float,int) and .75<=s["speed"]<=1.5,"Choose a speed from 0.75 to 1.5.")
    for key in ('pauses','fillers','takes'):
        require(isinstance(s[key],str) and s[key].strip(),"Describe the preference in words.")
    return s
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def doctor():
    checks={k:bool(shutil.which(k)) for k in ("ffmpeg","ffprobe","node","whisper-cli")}
    checks["speech model"]=MODEL.is_file()
    checks["Apple Vision available for testing"]=sys.platform=="darwin" and Path("/usr/bin/swift").exists()
    if checks["node"]: checks["node"]=int(run("node","-p","process.versions.node.split('.')[0]"))>=22
    if checks["ffmpeg"]:
        checks["H.264"]="libx264" in run("ffmpeg","-hide_banner","-encoders")
        filters=run("ffmpeg","-hide_banner","-filters")
        checks["HLG conversion (optional)"]="lut3d" in filters
        checks["PQ conversion (optional)"]=all(f in filters for f in ("zscale","tonemap"))
    try:
        import numpy
        checks["numpy"]=True
    except ImportError: checks["numpy"]=False
    print(json.dumps(checks,indent=2))
    if not all(v for k,v in checks.items() if "(optional)" not in k): print("Some features need setup or manual review. See README.md.")
    if checks.get("PQ conversion (optional)") is False:
        print("PQ footage needs FFmpeg with zscale and tonemap. This does not affect HLG or SDR.")
    if checks.get("HLG conversion (optional)") is False:
        print("HLG footage needs FFmpeg with lut3d.")
def main():
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest='cmd',required=True)
    for k in ('doctor','map','init','new','inspect','opening','full','approve','export','accept','harvest','status'):
        p=sub.add_parser(k)
        if k not in ('doctor','map','init'): p.add_argument('id')
        if k in ('init','new','harvest'): p.add_argument('--prefs',type=json.loads,default={})
        if k=='new':
            p.add_argument('clips',nargs='+',type=Path)
            p.add_argument('--script',type=Path)
        if k in ('opening','full'): p.add_argument('plan',type=Path)
        if k in ('approve','export'): p.add_argument('round')
        if k in ('approve','accept','harvest'): p.add_argument('--quote',required=True)
        if k=='harvest': p.add_argument('--later',action='store_true')
    a=parser.parse_args(); c=a.cmd
    if c=='doctor': return doctor()
    if c=='init':
        save(PREF,settings(read(PREF) if PREF.exists() else DEFAULT,a.prefs))
        project_map(); print(PREF); return
    require(PREF.exists(),"Set up this project first with init.")
    if c=='map': project_map(); return
    require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,80}',a.id),"Use a short video name with letters, digits, hyphens or underscores.")
    d=ROOT/'videos'/a.id
    file=d/'job.json'
    if c=='new':
        require(not d.exists(),"Choose a new video name. Earlier work stays intact.")
        if (ROOT/".cache/track-board").is_dir():
            from refresh_board import update
            update()
        cfg=settings(read(PREF),a.prefs)
        src=[]
        for path in a.clips:
            path=path.expanduser().resolve(strict=True)
            src.append(dict(path=str(path),sha=digest(path),**probe(path)))
        script=a.script.expanduser().read_text(encoding="utf-8") if a.script else None
        (d/"rounds").mkdir(parents=True)
        for i in range(len(src)): (d/f"clip{i}").mkdir()
        if script is not None: (d/"script.txt").write_text(script,encoding="utf-8")
        j=dict(id=a.id,mode=cfg['mode'],settings=cfg,sources=src,rounds=[],history=[],stage="new",next="Review takes and prepare the opening.")
    else:
        j=read(file)
    rounds=j["rounds"]
    last=rounds[-1] if rounds else None
    stage=j["stage"]
    if c=='status': print(json.dumps(j,indent=2)); return
    if c in ("inspect","opening","full","export"):
        for s in j["sources"]:
            require(digest(Path(s["path"]))==s["sha"],"A source changed. Restore it or start a new video.")
    if c=='inspect':
        for i,s in enumerate(j["sources"]):
            folder=d/f"clip{i}"
            analyse(s,folder)
            if not (folder/"words.json").exists(): save(folder/"words.json",[])
            print(folder,eyes(s["path"],folder/"words.json",folder/"gaze.json"))
        return
    if c in ('opening','full'):
        require(stage not in ('exported','accepted','deferred','saved'),"This video is complete. Start a new version.")
        if c=='full':
            require(stage in ('opening_approved','full_review','full_approved'),"Wait for approval of the latest opening.")
        plan=read(a.plan)
        tl=compile_plan(j,plan)
        if c=='full':
            op=next(r for r in reversed(rounds) if r["kind"]=="opening")
            approved=read(d/"rounds"/op["id"]/"timeline.json")
            require(digest(d/"rounds"/op["id"]/"timeline.json")==op["timelineHash"],"Opening timeline changed.")
            require(tl["pieces"][:len(approved["pieces"])]==approved["pieces"],"Opening changed. Submit a revised opening first.")
        label=f"r{len(rounds)+1:03}"
        folder=d/"rounds"/label
        with tempfile.TemporaryDirectory(dir=d) as tmp:
            t=Path(tmp)
            save(t/"timeline.json",tl)
            save(t/"plan.json",plan)
            meta=render(j,tl,t/"preview.mp4")
            if c=='full':
                # Compare the approved opening even if later visual filters have changed.
                from media import ff
                first=d/"rounds"/op["id"]/"preview.mp4"
                require(digest(first)==op['previewHash'],"Opening file changed.")
                ff("-i",t/"preview.mp4","-frames:v",approved["frames"],"-an","-c:v","libx264","-crf","13",t/"prefix.mp4")
                match(first,t/"prefix.mp4",tl,t/"opening-check.json")
                (t/"prefix.mp4").unlink()
            gaze=board(j,t,tl,plan,c+" "+label,meta)
            require(not folder.exists(),"Review folder already exists.")
            t.rename(folder)
        rounds.append(dict(id=label,kind=c,created=now(),gaze=gaze,previewHash=digest(folder/"preview.mp4"),timelineHash=digest(folder/"timeline.json")))
        j.update(stage=c+"_review",next=f"Review {label}. Waiting for your {c} approval.")
        print(folder/"board/index.html","Gaze:",gaze)
    if c in ('approve','export'):
        require(last and last['id']==a.round,"Use only the latest preview.")
        folder=d/"rounds"/a.round
        preview=folder/"preview.mp4"; timeline=folder/"timeline.json"
        require(last["previewHash"]==digest(preview) and last["timelineHash"]==digest(timeline),"The review copy or timing changed. Render again.")
    if c in ('approve','accept','harvest'): require(a.quote.strip(),"Record the creator’s explicit words.")
    if c=='approve':
        require(stage in ('opening_review','full_review'),"There is no pending preview.")
        last['approval']=dict(at=now(),quote=a.quote)
        j.update(stage=last['kind']+"_approved",next="Build the full preview." if last["kind"]=="opening" else "Export the approved edit.")
    if c=='export':
        require(stage=='full_approved' and last['kind']=='full' and last.get('approval'),"Approve the full preview first.")
        tl=read(timeline)
        with tempfile.TemporaryDirectory(dir=d) as tmp:
            out=Path(tmp)/"master.mp4"
            render(j,tl,out,True)
            match(preview,out,tl,d/"match.json")
            out.replace(d/"master.mp4")
        j.update(stage="exported",master=digest(d/"master.mp4"),next="Check the final file and say when you’re happy with it.")
        print(d/"master.mp4")
    if c=='accept':
        require(stage=="exported","Accept only the delivered master.")
        j.update(stage="accepted",next="Save approved preferences for future edits or leave them for later.")
    if c=='harvest':
        require(stage in ("accepted","deferred"),"Wait until the creator accepts the finished video.")
        if a.later:
            require(not a.prefs,"No changes when deferring.")
            j.update(stage="deferred",next="Preferences unchanged. Revisit when you like.")
        else:
            save(PREF,settings(read(PREF),a.prefs))
            j.update(stage="saved",next="Finished. Open a new conversation here for the next video.")
    j["history"].append(dict(at=now(),action=c,words=getattr(a,"quote",None),choices=getattr(a,"prefs",None)))
    save(file,j); project_map(); print(j['next'])
def match(ref,out,tl,path):
    report=json.loads(run("node",ROOT/"engine/check.mjs","match",ref,out,float(Fraction(tl["fps"]))))
    save(path,report)
    require(report["status"]=="pass",f"Picture differs from the approved version. Review {path}.")
if __name__=="__main__":
    try: main()
    except (OSError,ValueError,TypeError,KeyError,subprocess.CalledProcessError) as e:
        sys.exit(f"Stopped: {e}")

