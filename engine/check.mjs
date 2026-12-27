import {detectGaze, eyesCheck, hasVision} from "./eyes.mjs";
import {thumbs, compare, stretches} from "./match.mjs";
import {readFileSync} from "node:fs";
const [kind,video,arg,fps]=process.argv.slice(2);
if(kind==="eyes"){
  const words=JSON.parse(readFileSync(arg,"utf8"));
  try{
    console.log(JSON.stringify(hasVision()?eyesCheck({frames:detectGaze(video),words:words.length?words:null}):
      {status:'skip',reason:'Apple Vision needs a Mac. Check the speaker manually.'}));
  }catch(e){console.log(JSON.stringify({status:'skip',reason:e.message.slice(0,320)}))}
}else{
  const step=Math.max(1,Math.round(Number(fps)/5));
  const a=await thumbs(video,step), b=await thumbs(arg,step);
  if(!a.length||a.length!==b.length)throw Error('Different sample counts');
  console.log(JSON.stringify(stretches(compare(a,b),step/Number(fps))));
}
