const {chromium}=require('playwright');const {spawn}=require('child_process');const fs=require('fs');
const seg=+process.argv[2],FPS=30,N=Math.floor(JSON.parse(fs.readFileSync('story.json')).total*30),SL=300;const a=seg*SL,z=Math.min(N,a+SL);
const out=`seg${String(seg).padStart(2,'0')}.mp4`;
if(fs.existsSync(out)){console.log('skip',out);process.exit(0)}
(async()=>{
 const ARGS=process.env.SOFT?['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']:['--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--enable-gpu-rasterization'];
 let b;for(const ch of ['chrome','msedge',undefined]){try{b=await chromium.launch(ch?{channel:ch,args:ARGS}:{args:ARGS});break}catch(e){if(!ch)throw e}}
 const p=await b.newPage({viewport:{width:720,height:1280},deviceScaleFactor:1});
 p.on('pageerror',e=>console.log('PAGE ERROR',e.message.slice(0,300)));p.on('console',m=>{if(m.type()==='error')console.log('CONSOLE',m.text().slice(0,200))});p.on('requestfailed',r=>console.log('REQ FAILED',r.url()));
 await p.goto('http://localhost:8124/index.html?dpr=1.5');
 await p.waitForFunction('window.ready===true',null,{timeout:900000});
 const cdp=await p.context().newCDPSession(p);
 const f=spawn('ffmpeg',['-v','error','-y','-threads','0','-f','image2pipe','-framerate',String(FPS),'-c:v','mjpeg','-i','-','-vf','scale=1080:1920,format=yuv420p','-c:v','libx264','-crf','19','-preset','veryfast','-threads','0','-pix_fmt','yuv420p',`tmp_${out}`]);
 for(let i=a;i<z;i++){await p.evaluate(t=>window.renderAt(t),i/FPS);const {data}=await cdp.send('Page.captureScreenshot',{format:'jpeg',quality:92,optimizeForSpeed:true});const buf=Buffer.from(data,'base64');if(!f.stdin.write(buf))await new Promise(r=>f.stdin.once('drain',r));}
 f.stdin.end();await new Promise(r=>f.on('close',c=>{if(c===0)fs.renameSync(`tmp_${out}`,out);r()}));await b.close();console.log('done',out);
})();
