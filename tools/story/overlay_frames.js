// Render transparent overlay PNG frames: node overlay_frames.js overlay.html timeline.json outdir fps
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const [html,tlf,out,fpsA]=process.argv.slice(2);const fps=+fpsA||30;const TL=JSON.parse(fs.readFileSync(tlf,'utf8'));
fs.mkdirSync(out,{recursive:true});
const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('file://'+html);await p.waitForTimeout(2500);await p.evaluate(()=>document.fonts.ready);
await p.evaluate(x=>setTL(x),TL);
const n=Math.round(TL.total*fps);
for(let i=0;i<n;i++){await p.evaluate(t=>render(t),i/fps);await p.screenshot({path:`${out}/${String(i).padStart(4,'0')}.png`,omitBackground:true});}
await b.close();console.log('frames',n);})();
