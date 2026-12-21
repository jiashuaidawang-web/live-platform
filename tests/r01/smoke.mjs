import {chromium} from 'playwright'
import {spawn} from 'node:child_process'
import {setTimeout as sleep} from 'node:timers/promises'
import assert from 'node:assert/strict'
const url='http://127.0.0.1:8088'
const lab=async()=> (await fetch(url+'/api/lab')).json()
function publish(){
  return spawn('ffmpeg', ['-nostdin','-hide_banner','-loglevel','warning','-re','-f','lavfi','-i','testsrc2=size=1280x720:rate=30',
    '-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p','-g','60','-sc_threshold','0',
    '-b:v','1872k','-c:a','aac','-b:a','128k','-f','flv','rtmp://127.0.0.1:1935/live/r01'],{stdio:'inherit'})
}
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--autoplay-policy=no-user-gesture-required']})
let pub
try{
  const before=await lab()
  assert.equal(before.engine,process.env.ENGINE)
  assert.equal((await fetch(url+'/index/api/getServerConfig')).status,404)
  pub=publish()
  for(let i=0;i<45;i++){
    if(pub.exitCode!==null)throw Error('publisher stopped')
    if((await lab()).state==='LIVE')break
    await sleep(1000)
  }
  const active=await lab()
  console.log(active)
  assert.equal(active.state,'LIVE')
  console.log(await (await fetch(url+active.playlist)).text())
  const pages=await Promise.all([false,true].map(async mobile=>{
    const page=await browser.newPage(mobile?{isMobile:true,viewport:{width:390,height:844}}:{})
    page.on('pageerror',e=>console.error(e.message))
    page.on('response',r=>{if(r.status()>=400)console.log(r.status(),r.url().split('?')[0])})
    await page.goto(url)
    await page.locator('#start').click()
    await page.waitForFunction(()=>document.querySelector('video').currentTime>1,null,{timeout:45000})
    return page
  }))
  await sleep(5000)
  const warm=await lab()
  assert(warm.bytes>0 && warm.segments>=2)
  console.log('two viewers',warm)
  pub.kill('SIGINT')
  await sleep(10000)
  const frames=await Promise.all(pages.map(p=>p.locator('video').evaluate(v=>v.getVideoPlaybackQuality().totalVideoFrames)))
  pub=publish()
  await Promise.all(pages.map((p,i)=>p.waitForFunction(n=>{
    const v=document.querySelector('video')
    return !v.paused && v.readyState>=2 && v.getVideoPlaybackQuality().totalVideoFrames>0 &&
      (v.getVideoPlaybackQuality().totalVideoFrames!==n)
  },frames[i],{timeout:50000})))
  for(const p of pages){
    const t=await p.locator('video').evaluate(v=>v.currentTime)
    await p.waitForFunction(t=>document.querySelector('video').currentTime>t+1,t,{timeout:25000})
    await p.locator('#stop').click()
    assert(await p.locator('video').evaluate(v=>!v.getAttribute('src') && v.paused))
  }
  console.log('recovered',await lab())
  assert((await lab()).bytes>warm.bytes)
} finally {
  pub?.kill('SIGINT')
  await browser.close()
}
