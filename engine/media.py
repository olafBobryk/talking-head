"""Local media adapter. Input times are seconds on the camera recording."""
import subprocess as sp, json, shutil, os, math
from pathlib import Path
from fractions import Fraction
from hashlib import sha256
ROOT=Path(__file__).resolve().parents[1]
MODEL=Path(os.environ.get("WHISPER_MODEL",Path.home()/".cache/whisper-cpp/ggml-small.en.bin"))
def require(ok,msg):
    if not ok: raise ValueError(msg)
def run(*args):
    return sp.check_output(list(map(str,args)),text=True)
def read(p): return json.loads(p.read_text(encoding="utf-8"))
def save(p,obj):
    tmp=p.with_suffix(".writing")
    tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    tmp.replace(p)
def digest(p):
    h=sha256()
    with p.open('rb') as f:
        for x in iter(lambda:f.read(1048576),b''): h.update(x)
    return h.hexdigest()
def probe(p):
    r=json.loads(run("ffprobe","-v","error","-show_streams","-show_format","-of","json",p))
    v=next((x for x in r["streams"] if x["codec_type"]=="video" and not x.get('disposition',{}).get('attached_pic')),None)
    a=next((x for x in r["streams"] if x["codec_type"]=="audio"),None)
    require(v and a,"A video with recorded sound is needed.")
    w,h=v["width"],v["height"]
    if any(int(i.get("rotation",0))%180 for i in v.get("side_data_list",[])): w,h=h,w
    rate=Fraction(v["avg_frame_rate"] or v["r_frame_rate"])
    nominal=Fraction(v["r_frame_rate"])
    if abs(nominal-rate)<rate/100: rate=nominal
    require(1<=rate<=240,"Check the source frame rate.")
    return dict(width=w,height=h,fps=str(rate.limit_denominator(10000)),
        duration=float(v.get("duration",r["format"]["duration"])),audio=float(a.get("duration",r["format"]["duration"])),
        hdr=v.get("color_transfer","unknown"))
def ff(*args): return run("ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y",*args)
def analyse(src,folder):
    import islands
    p=Path(src["path"])
    spans=[]
    for start in range(0,math.ceil(src['duration']),180):
        if src['duration']-start<.05: break
        pieces,_=islands.pieces(p,start,180)
        for a,b in pieces:
            a,b=start+a/30,min(src['duration'],start+b/30)
            if spans and a-spans[-1][1]<0.101: spans[-1][1]=b
            elif b>a: spans.append([a,b])
    save(folder/"speech.json",spans)
    if not (shutil.which("whisper-cli") and MODEL.is_file()):
        print("No local speech model. Review speech.json and listen or supply timed words manually.")
        return
    wav=folder/"voice.wav"
    try:
        ff("-i",p,"-ar","16000","-ac","1","-vn",wav)
        run("whisper-cli","-m",MODEL,"-f",wav,"-ml","1","-sow","-oj","-of",folder/"raw",
            "--prompt","Um, uh, so so I- I mean, this is- this is it.")
        words=[dict(t=x["offsets"]["from"]/1000,w=x["text"].strip()) for x in read(folder/"raw.json")["transcription"] if x["text"].strip()]
        save(folder/"words.json",words)
    finally: wav.unlink(missing_ok=True)
def compile_plan(job,plan):
    pieces=plan["pieces"]
    require(isinstance(pieces,list) and pieces,"Pick at least one source range.")
    base=job['sources'][0]
    fps=float(Fraction(base['fps']))
    speed=float(job['settings']['speed'])
    n=0
    out=[]
    for x in pieces:
        i=x.get("clip",0)
        require(type(i)==int and 0<=i<len(job["sources"]),"Unknown source clip.")
        s=job['sources'][i]
        a,b=float(x["start"]),float(x["end"])
        require(0<=a<b<=s["duration"]+.001 and b-a>=.05,"Range outside recording or too short.")
        frames=max(1,round((b-a)*fps/speed))
        out.append(dict(clip=i,start=a,end=b,label=str(x["label"]),reason=str(x["reason"]),
            first=n,frames=frames,a=n/fps,b=(n+frames)/fps))
        n+=frames
    filters=plan.get("visuals","")
    require(isinstance(filters,str) and (job["mode"]=="free" or not filters),"Clean cut cannot add effects.")
    return dict(pieces=out,visuals=filters,frames=n,fps=base["fps"],speed=speed,duration=n/fps)
def render(job,tl,target,master=False):
    base=job["sources"][0]
    w,h=base["width"],base["height"]
    scale=1 if master else min(1,1080/min(w,h),1920/max(w,h))
    W,H=[max(2,round(x*scale/2)*2) for x in (w,h)]
    fps=tl["fps"]
    speed=tl["speed"]
    inputs=[]; graph=[]; streams=[]
    for i,x in enumerate(tl["pieces"]):
        s=job['sources'][x["clip"]]
        inputs+=["-threads","1","-ss",x["start"],"-t",x["end"]-x["start"],"-i",s["path"]]
        color="zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv," if s["hdr"]=="smpte2084" else ""
        if s["hdr"]=="arib-std-b67":
            from hlg import CACHE,write_cube
            cube=CACHE if CACHE.exists() else write_cube(CACHE)
            cube=cube.as_posix().replace(":", r"\:")
            color=("scale=in_color_matrix=bt2020:in_range=tv:out_range=pc,format=gbrp16le,"
                   f"lut3d=file='{cube}':interp=tetrahedral,"
                   "scale=out_color_matrix=bt709:in_range=pc:out_range=tv,format=yuv420p10le,"
                   "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,")
        v=(f"[{i}:v:0]setpts=(PTS-STARTPTS)/{speed},{color}scale={W}:{H}:force_original_aspect_ratio=decrease,"
           f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p,fps={fps},tpad=stop_mode=clone:stop_duration=1,"
           f"trim=end_frame={x['frames']},setpts=PTS-STARTPTS[v{i}]")
        samples=round(x["b"]*48000)-round(x["a"]*48000)
        tempo=f"atempo={speed}," if speed!=1 else ""
        graph.extend([v,f"[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,{tempo}apad,atrim=end_sample={samples},asetpts=N/SR/TB[a{i}]"])
        streams.append(f"[v{i}][a{i}]")
    graph.append(''.join(streams)+f"concat=n={len(streams)}:v=1:a=1[picture][sound]")
    effects=tl["visuals"] or "null"
    graph.append(f"[picture]{effects},setsar=1,format=yuv420p[v]")
    ff(*inputs,"-filter_complex_threads",2,"-filter_complex",";".join(graph),"-map","[v]","-map","[sound]",
        "-c:v","libx264","-threads","4","-preset","fast" if master else "veryfast","-crf",15 if master else 21,
        "-r",fps,"-colorspace","bt709","-color_trc","bt709","-color_primaries","bt709","-c:a","aac","-b:a","256k","-movflags","+faststart",target)
    meta=probe(target)
    tol=max(.05,1.1/float(Fraction(fps)))
    require((meta["width"],meta["height"])==(W,H),"Visual treatment changed the canvas.")
    require(abs(meta["duration"]-tl["duration"])<=tol and abs(meta["audio"]-tl["duration"])<=tol,"Review the audio and picture timing.")
    return meta

