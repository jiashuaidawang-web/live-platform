import {chromium} from 'playwright'
import {spawn} from 'node:child_process'
import {setTimeout as sleep} from 'node:timers/promises'
import assert from 'node:assert/strict'
const isolated=process.env.LAB_CONTAINER==='1'
const url=isolated?'http://watch:8088':'http://127.0.0.1:8088'
const lab=async()=> (await fetch(url+'/api/lab')).json()
import {once} from 'node:events'
import {mkdirSync,appendFileSync} from 'node:fs'
const dir='runs/R01/soak'
mkdirSync(dir,{recursive:true})
function record(type, row){
  const data=JSON.stringify({type,ts:Date.now(),...row})
  appendFileSync(dir+'/events.jsonl',data+'\n')
  if(type!=='sample') console.log(data)
}
// Encode the 16-bit frame number in black/white squares above the test pattern.
const clock=',drawbox=x=96:y=0:w=512:h=32:color=black:t=fill'+Array.from({length:16},(_,i)=>
  ",drawbox=x="+(96+i*32)+":y=0:w=32:h=32:color=white:t=fill:enable='mod(trunc(n/"+(2**i)+"),2)'").join('')
function publish(color="red"){
  return spawn('ffmpeg', ['-nostdin','-hide_banner','-loglevel','warning','-re','-f','lavfi','-i',`testsrc2=size=1280x720:rate=30,drawbox=x=0:y=0:w=80:h=80:color=${color}:t=fill${clock}`,
    '-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p','-g','60','-sc_threshold','0',
    '-b:v','1872k','-c:a','aac','-b:a','128k','-f','flv',isolated?'rtmp://origin:1935/live/r01':'rtmp://127.0.0.1:1935/live/r01'],{stdio:'inherit'})
}

const browser=await chromium.launch({...(isolated?{executablePath:'/usr/bin/chromium'}:{channel:'chrome'}),headless:true,args:['--autoplay-policy=no-user-gesture-required','--disable-background-timer-throttling','--disable-renderer-backgrounding']})
const quantile=(arr,p)=>arr.length?[...arr].sort((a,b)=>a-b)[Math.ceil(arr.length*p)-1]:null
const hold=Number(process.env.SOAK_SECONDS||1800)
assert(Number.isInteger(hold)&&hold>=30&&hold<=1800)
let pub
async function stop(){
  if(pub.exitCode!==null)throw Error('publisher unexpectedly stopped')
  const ended=once(pub,'exit')
  pub.kill('SIGINT')
  await ended
}
function marker(p,green){
  return p.waitForFunction(g=>{
    const v=document.querySelector('video')
    if(v.readyState<2)return false
    const c=document.createElement('canvas').getContext('2d')
    c.drawImage(v,20,20,1,1,0,0,1,1)
    const [r,b]=c.getImageData(0,0,1,1).data
    return g?b>r+65:r>b+65
  },green,{timeout:45000,polling:100})
}
async function startup(mobile,i){
  const p=await browser.newPage(mobile?{isMobile:true,viewport:{width:390,height:844}}:{})
  try{
    await p.goto(url)
    if(mobile)await p.locator('select').selectOption('手机')
    await p.locator('#start').click()
    await p.waitForFunction(()=>document.querySelector('article strong')?.textContent.endsWith(' ms'),null,{timeout:21000})
    const ms=parseInt(await p.locator('article strong').first().innerText(),10)
    assert(ms<20000)
    record('start',{mobile,i,ms})
    return ms
  }catch(e){
    record('start',{mobile,i,ms:null,error:e.name})
    return null
  }finally{await p.context().close()}
}
try{
  const before=await lab()
  assert.equal(before.engine,process.env.ENGINE)
  assert.equal((await fetch(url+'/index/api/getServerConfig')).status,404)
  const zero=Date.now()
  pub=publish()
  for(let i=0;i<45&&(await lab()).state!=='LIVE';i++)await sleep(1000)
  assert.equal((await lab()).state,'LIVE')
  const devices=[false,true]
  const starts=[[],[]]
  for(let i=1;i<=20;i++){
    const row=await Promise.all(devices.map(m=>startup(m,i)))
    row.forEach((v,j)=>{if(v!==null)starts[j].push(v)})
  }
  const summary=starts.map(a=>({ok:a.length,p50:quantile(a,.5),p95:quantile(a,.95)}))
  record('starts',{summary})
  const pages=await Promise.all(devices.map(async mobile=>{
    const p=await browser.newPage(mobile?{isMobile:true,viewport:{width:390,height:844}}:{})
    await p.goto(url)
    if(mobile)await p.locator('select').selectOption('手机')
    await p.locator('#start').click()
    await marker(p,false)
    await p.evaluate(()=>{
      const v=document.querySelector('video')
      let last=performance.now(),pos=v.currentTime
      window.stats={stall:0,gaps:0}
      window.tick=setInterval(()=>{
        const now=performance.now(),dt=now-last
        if(dt>1500)window.stats.gaps++
        if(v.readyState<2||pos===v.currentTime||v.paused)window.stats.stall+=dt
        pos=v.currentTime
        last=now
      },250)
    })
    return p
  }))
  const first=await lab(), start=performance.now(), lat=[[],[]]
  while(performance.now()-start<hold*1000){
    await sleep(5000)
    assert.equal(pub.exitCode,null)
    const sample=await lab()
    assert.equal(sample.boot,before.boot)
    assert.equal(sample.state,'LIVE')
    const screens=await Promise.all(pages.map(p=>p.evaluate(t=>{
      const v=document.querySelector('video')
      if(v.readyState<2)return {...window.stats,delay:null}
      const c=document.createElement('canvas')
      c.width=512
      const ctx=c.getContext('2d')
      ctx.drawImage(v,96,0,512,32,0,0,512,32)
      let f=0
      for(let i=0;i<16;i++)if(ctx.getImageData(16+32*i,16,1,1).data[0]>128)f+=2**i
      return {...window.stats,f,delay:Math.round(Date.now()-t-1000*f/30)}
    },zero)))
    screens.forEach((v,j)=>{if(v.delay!==null)lat[j].push(v.delay)})
    record('sample',{screens,bytes:sample.bytes-first.bytes})
  }
  const elapsed=performance.now()-start
  const quality=await Promise.all(pages.map(async(p,j)=>{
    const stat=await p.evaluate(()=>{clearInterval(window.tick);return window.stats})
    return {stallPct:+(100*stat.stall/elapsed).toFixed(3),gaps:stat.gaps,samples:lat[j].length,
      syntheticP95:quantile(lat[j],.95),syntheticP50:quantile(lat[j],.5)}
  }))
  record('steady',{elapsed,quality,bytes:(await lab()).bytes-first.bytes})
  const recovery=[]
  for(let i=1;i<=3;i++){
    await stop()
    await sleep(10000)
    const t=Date.now()
    pub=publish(i%2?'lime':'red')
    const times=await Promise.all(pages.map(async(p,j)=>{
      await marker(p,!!(i%2))
      const ms=Date.now()-t
      await p.locator('video').screenshot({path:dir+'/recover-'+i+'-'+j+'.jpg'})
      return ms
    }))
    record('recovery',{i,times})
    recovery.push(...times)
    await sleep(6500)
  }
  await stop()
  await sleep(17000)
  const final=await lab()
  assert.equal(final.state,'STALE')
  await sleep(6000)
  assert.equal((await lab()).state,'STALE')
  await Promise.all(pages.map(async p=>{
    await p.locator('#stop').click()
    assert(await p.locator('video').evaluate(v=>!v.getAttribute('src')&&v.paused))
  }))
  const end=await lab()
  await sleep(5000)
  assert.equal((await lab()).bytes,end.bytes)
  const functional=summary.every(s=>s.ok>=19)&&recovery.every(t=>t<=15000)
  const qualityOK=summary.every(s=>s.p95!==null&&s.p95<=2000)&&quality.every(q=>q.gaps===0&&q.stallPct<=2&&q.samples>=hold*.18&&q.syntheticP95>0&&q.syntheticP95<=5000)
  record('verdict',{functional,qualityOK,physicalDevices:'NOT_RUN',r02:'HOLD'})
  assert(functional&&qualityOK,'synthetic acceptance thresholds missed')
}finally{
  if(pub?.exitCode===null)pub.kill('SIGINT')
  await browser.close()
}
