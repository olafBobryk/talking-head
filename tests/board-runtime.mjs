// Run the actual board script with stub DOM, storage, media and clipboard.
import vm from "node:vm";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
const html=readFileSync(process.argv[2] || new URL("../board/assets/track-template.html",import.meta.url),"utf8");
const source=html.split("<script>").at(-1).split("</script>")[0];
for(const cuts of [false,true]){
 const nodes=new Map(),storage=new Map();
 class Stub {
  style={setProperty(){}}; classList={add(){},toggle(){},remove(){}};
  dataset={}; paused=true; currentTime=.2; children=[]; events={};
  replaceChildren(){this.children=[]}
  append(...x){this.children.push(...x)}
  getBoundingClientRect(){return {width:100,height:100,left:0,top:0}}
  addEventListener(k,f){this.events[k]=f}
  insertBefore(){} querySelectorAll(){return []} setAttribute(){} remove(){}
  play(){this.paused=false;return Promise.resolve()}
  pause(){this.paused=true}
 }
 const get=id=>{if(!nodes.has(id)) nodes.set(id,new Stub());return nodes.get(id)};
 let copied="";
 const world={setTimeout(){},ResizeObserver:class {observe(){}},document:{querySelector:get,getElementById:get,createElement:()=>new Stub(),querySelectorAll:()=>[]},
 localStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)},window:{},
 navigator:{platform:"Mac",clipboard:{writeText:async t=>{copied=t}}},
 fetch:async()=>({ok:false}),requestAnimationFrame(){},addEventListener(){},console};
 let cfg={base:"base",videos:{base:{src:"a.mp4"}},spans:[{a:0,b:2,name:"First"}],title:"Test",localOnly:true,slots:[]};
 if(cuts) cfg.cutdown={script:[{a:0,b:1,text:"Example",cut:"C1"}],cuts:[{id:"C1",why:"Shorten"}]};
 get("board").textContent=JSON.stringify(cfg);
 vm.createContext(world);
 const exec=s=>vm.runInContext(s,world);
 exec(source);
 get("tap").events.click({clientX:25,clientY:75});
 assert.equal(exec("live().length"),1);
 get("marks").children.find(x=>x.textContent==="Copy").events.click();
 assert.match(copied,/M1: 0.20 s/);
 exec("stepHistory(true)");assert.equal(exec("live().length"),0);
 exec("stepHistory(false)");assert.equal(exec("live().length"),1);
 if(cuts){exec("toggleCut('C1')");assert.equal(exec("keptLen()"),1);exec("stepHistory(true)");assert.equal(exec("keptLen()"),2)}
 console.log(cuts?"Cut preview and undo passed":"Marker, copy, undo and redo passed");
}
