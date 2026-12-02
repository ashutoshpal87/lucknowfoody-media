const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350}});
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(2500);await p.evaluate(()=>document.fonts.ready);
const n=await p.$$eval('.s',x=>x.length);for(let i=1;i<=n;i++){await (await p.$('#s'+i)).screenshot({path:process.argv[3]+'/slide'+i+'.png'});}await b.close();console.log(n)})();
