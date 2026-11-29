const {chromium}=require('playwright');
(async()=>{
 const times=process.argv.slice(2).map(Number);
 const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
 const p=await b.newPage({viewport:{width:720,height:1280},deviceScaleFactor:1});
 p.on('console',m=>console.log('console:',m.text().slice(0,300)));p.on('pageerror',e=>console.log('ERR',e.message.slice(0,400)));
 await p.goto('http://localhost:8124/index.html?dpr=1');
 await p.waitForFunction('window.ready===true',null,{timeout:120000}).catch(e=>console.log('NOT READY'));
 for(const t of times){const t0=Date.now();await p.evaluate(t=>window.renderAt(t),t);
  await p.screenshot({path:`pv_${String(t).replace('.','_')}.jpg`,type:'jpeg',quality:85});console.log('t',t,Date.now()-t0,'ms');}
 await b.close();
})();
