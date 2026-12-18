const {chromium}=require('playwright');const {spawn}=require('child_process');const fs=require('fs');
const seg=+process.argv[2],FPS=30;
if(!Number.isInteger(seg)||seg<0){console.error('Usage: node render.js <segment-number>');process.exit(2);}
const N=Math.floor(JSON.parse(fs.readFileSync('story.json')).total*30),SL=300;const a=seg*SL,z=Math.min(N,a+SL);
if(a>=N){console.error(`Segment ${seg} is beyond the video (${N} frames)`);process.exit(2);}
const out=`seg${String(seg).padStart(2,'0')}.mp4`;
if(fs.existsSync(out)){console.log('skip',out);process.exit(0)}
(async()=>{
 const ARGS=process.env.SOFT?['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']:['--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--enable-gpu-rasterization'];
 let b;for(const ch of ['chrome','msedge',undefined]){try{b=await chromium.launch(ch?{channel:ch,args:ARGS}:{args:ARGS});break}catch(e){if(!ch)throw e}}
 try{
  const p=await b.newPage({viewport:{width:720,height:1280},deviceScaleFactor:+(process.env.DSF||1.5)});
  p.on('pageerror',e=>console.log('PAGE ERROR',e.message.slice(0,300)));p.on('console',m=>{if(m.type()==='error')console.log('CONSOLE',m.text().slice(0,200))});p.on('requestfailed',r=>console.log('REQ FAILED',r.url()));
  await p.goto('http://localhost:8124/'+(process.env.PAGE||'index.html')+'?dpr=1.5');
  await p.waitForFunction('window.ready===true',null,{timeout:900000});
  // veryfast/crf18 (was medium/crf16): medium was a large share of the >1h
  // render on 4-vCPU runners, especially with several segment workers
  // encoding at once. Override with X264_PRESET / X264_CRF / X264_THREADS.
  const ffArgs=['-v','error','-y','-f','image2pipe','-framerate',String(FPS),'-c:v','mjpeg','-i','-','-vf','scale=1080:1920,format=yuv420p','-c:v','libx264','-crf',process.env.X264_CRF||'18','-preset',process.env.X264_PRESET||'veryfast','-pix_fmt','yuv420p'];
  if(process.env.X264_THREADS)ffArgs.push('-threads',process.env.X264_THREADS);
  ffArgs.push(`tmp_${out}`);
  const f=spawn('ffmpeg',ffArgs);
  let ffErr=null;f.on('error',e=>{ffErr=e});f.stdin.on('error',e=>{ffErr=ffErr||e});
  const t0=Date.now();
  for(let i=a;i<z;i++){await p.evaluate(t=>window.renderAt(t),i/FPS);const buf=await p.screenshot({type:'jpeg',quality:+(process.env.JPEG_QUALITY||90)});if(!f.stdin.write(buf))await new Promise(r=>f.stdin.once('drain',r));}
  f.stdin.end();
  const code=await new Promise(r=>f.on('close',r));
  if(ffErr)throw ffErr;
  if(code!==0)throw new Error(`ffmpeg exited with code ${code} for ${out}`);
  fs.renameSync(`tmp_${out}`,out);
  console.log('done',out,`${z-a} frames in ${((Date.now()-t0)/1000).toFixed(1)}s (${((z-a)/((Date.now()-t0)/1000)).toFixed(2)} fps)`);
 }finally{await b.close();}
})().catch(e=>{console.error('RENDER FAILED',out,e&&e.message||e);process.exit(1);});
