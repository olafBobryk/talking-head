"""Black box, disposable project. No external speech model or network required."""
from pathlib import Path
import tempfile,subprocess as sp,shutil,json,sys,os
root=Path(__file__).resolve().parents[1]
def write(p,x): p.write_text(json.dumps(x))
def read(p): return json.loads(p.read_text())
with tempfile.TemporaryDirectory(prefix="new creator ") as temp:
    d=Path(temp)
    for name in ['edit','edit.py','engine','board']:
        if (root/name).is_dir(): shutil.copytree(root/name,d/name)
        else: shutil.copy(root/name,d/name)
    os.chdir(d)
    os.environ["HOME"]=temp
    os.environ["WHISPER_MODEL"]=str(d/"absent")
    def edit(*args,fail=None):
        out=sp.run([sys.executable,'edit.py',*args],capture_output=True,text=True)
        if fail:
            assert out.returncode and fail in out.stderr,(args,out.stderr)
        else:
            assert not out.returncode,(args,out.stderr)
        print('ok',*args[:3],fail or '')
    src='a take.mp4'
    sp.check_call(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=240x426:r=30000/1001:d=4','-f','lavfi','-i','sine=frequency=450:duration=4','-c:v','libx264','-c:a','aac',src])
    edit('init','--prefs','{"mode":"my style"}',fail="DM @olaf.bobryk")
    edit('init')
    edit('new','one',src)
    edit('inspect','one')
    a=dict(start=.1,end=1.3,label="opening",reason="second attempt")
    b=dict(start=2,end=3.55,label="ending",reason="complete")
    write(Path('first.json'),dict(pieces=[a]))
    write(Path('full.json'),dict(pieces=[a,b]))
    write(Path('bad.json'),dict(pieces=[a],visuals="hue=s=0"))
    edit("opening","one","bad.json",fail="Clean cut")
    write(Path("videos/one/clip0/words.json"),[{"t":.35,"w":"hello"},{"t":2.2,"w":"last"}])
    edit("opening","one","first.json")
    words=read(Path("videos/one/rounds/r001/words.json"))
    assert len(words)==1 and words[0]["w"]=="hello" and abs(words[0]["t"]-.25)<.001
    edit('full','one','full.json',fail='Wait for approval')
    edit('opening','one','first.json')
    edit('approve','one','r001','--quote','yes',fail='latest')
    edit('full','one','full.json',fail='Wait for approval')
    edit('approve','one','r002','--quote','test accept opening')
    edit('export','one','r002',fail='Approve the full')
    write(Path('changed.json'),dict(pieces=[b,a]))
    edit('full','one','changed.json',fail="Opening changed")
    edit('full','one','full.json')
    words=read(Path("videos/one/rounds/r003/words.json"))
    assert [w["w"] for w in words]==["hello","last"] and abs(words[1]["t"]-1.4)<.02
    edit('export','one','r003',fail='Approve the full')
    edit('approve','one','r003','--quote','test accept full')
    edit('export','one','r003')
    edit('harvest','one','--quote','test',fail="Wait until")
    edit('accept','one','--quote','test accept master')
    edit('harvest','one','--later','--quote','test defer')
    edit('harvest','one','--prefs','{"pauses":"long"}','--quote','test keep long pauses')
    Path("script.txt").write_text("Synthetic script")
    edit('new','two',src,'--script','script.txt','--prefs','{"mode":"free","speed":1.1}')
    assert read(d/'videos/two/job.json')['settings']['pauses']=='long'
    assert read(d/'videos/one/job.json')['settings']['pauses']=='natural'
    for k,parts in [('opening',[a]),('full',[a,b])]:
        write(Path("style.json"),dict(pieces=parts,visuals="eq=saturation=0.8,vignette=PI/6",cutdown=dict(script=[dict(text='sample',a=0,b=.6,cut='C1')],cuts=[dict(id='C1',why='test')])) )
        edit(k,'two','style.json')
        edit('approve','two','r001' if k=='opening' else 'r002','--quote','test accepted')
    edit('export','two','r002')
    assert len(list(d.glob('videos/*/rounds/*/board/index.html')))==5
    assert (d/'Map.html').read_text().count('board/index.html')==5
    assert all(read(p)["status"]=="pass" for p in d.glob("videos/*/match.json"))
    print("Both modes passed.")
