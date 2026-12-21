// Local-only measurement proxy. No arbitrary URL, uploads or origin admin API.
import {createServer} from 'node:http'
import {readFile} from 'node:fs/promises'
import {performance} from 'node:perf_hooks'
const engine=process.env.ENGINE || 'srs'
if(!['srs','zlm'].includes(engine)) throw Error('unknown engine')
const run=process.env.RUN_ID || 'local'
const base=engine==='zlm'?'http://origin:80':'http://origin:8080'
const playlist=engine==='zlm'?'/live/r01/hls.m3u8':'/live/r01.m3u8'
let last='', seen=0, bytes=0, segments=0, error='waiting', lastBytes=0, rate=0, lastAt=performance.now()
const boot=Date.now()
const types={js:'text/javascript',css:'text/css',html:'text/html; charset=utf-8'}
function send(res,status,type,data) {
  res.writeHead(status,{'Content-Type':type,'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Length':data.length})
  res.end(data)
}
function upstream(path,headers={}) {
  return fetch(base+path,{signal:AbortSignal.timeout(6000),redirect:'error',headers})
}
// Keep the probe on one SRS session. Rediscover the child on expiry or stale data.
let probePath=playlist
async function probe() {
  try {
    const r=await upstream(probePath)
    let text=await r.text()
    if(!r.ok || !text.startsWith('#EXTM3U')) throw Error('playlist '+r.status)
    // SRS may return an HLS master with a session-specific child URI.
    if(text.includes('#EXT-X-STREAM-INF')){
      const variant=text.split(/\r?\n/).find(l=>l && !l.startsWith('#'))
      if(!variant)throw Error('missing child playlist')
      const child=new URL(variant,base+playlist)
      if(child.pathname!==playlist)throw Error('unexpected child playlist')
      probePath=playlist+child.search
      const inner=await upstream(probePath)
      text=await inner.text()
      if(!inner.ok || !text.includes('#EXTINF:'))throw Error('no media playlist')
    }
    const lines=text.split(/\r?\n/).filter(l=>l && !l.startsWith('#'))
    const id=lines.at(-1)?.split('?')[0]
    if(!id || !id.endsWith('.ts')) throw Error('no segment')
    if(id!==last){last=id; seen=Date.now()}
    if(Date.now()-seen>=12000)probePath=playlist
    error=''
  } catch(e) {probePath=playlist;error=e.message}
  setTimeout(probe,2000)
}
probe()
setInterval(()=>{
  const t=performance.now()
  rate=(bytes-lastBytes)*8/(t-lastAt)/1000
  lastBytes=bytes;lastAt=t
},3000)
createServer(async (req,res)=>{
  const json=(status,value)=>send(res,status,'application/json',Buffer.from(JSON.stringify(value)))
  try {
    if(req.method!=='GET')return json(405,{error:'GET only'})
    const url=new URL(req.url,'http://lab')
    const p=url.pathname
    if(p==='/api/lab'){
      const ageMs=seen?Date.now()-seen:null
      return json(200,{engine,run,boot,playlist,bytes,segments,mbps:+rate.toFixed(3),ageMs,
        state:ageMs===null?'WAITING':ageMs<12000?'LIVE':'STALE',error})
    }
    if(p===playlist || /^\/live\/(?:r01-[\w-]+|r01\/(?:[\w-]+\/)*[\w.-]+)\.ts$/.test(p)){
      const headers={}
      if(req.headers.range && /^bytes=\d+-\d*$/.test(req.headers.range))headers.range=req.headers.range
      if(req.headers.cookie) headers.cookie=req.headers.cookie
      const r=await upstream(p+url.search,headers)
      if(!r.ok){await r.body?.cancel();return json(r.status,{error:'media not ready'})}
      for(const key of ['content-range','accept-ranges','set-cookie']){
        if(r.headers.has(key))res.setHeader(key,r.headers.get(key))
      }
      const data=Buffer.from(await r.arrayBuffer())
      if(p===playlist){
        if(!data.toString('utf8',0,7).startsWith('#EXTM3U'))return json(404,{error:'not ready'})
        return send(res,200,'application/vnd.apple.mpegurl',data)
      }
      res.once('finish',()=>{bytes+=data.length;segments++})
      return send(res,r.status,'video/mp2t',data)
    }
    if(p==='/' || p==='/clock.html' || /^\/assets\/[\w.-]+\.(js|css)$/.test(p)){
      const f=p==='/'?'/index.html':p
      return send(res,200,types[f.split('.').pop()],await readFile('dist'+f))
    }
    return json(404,{error:'unknown path'})
  } catch { if(!res.headersSent) json(502,{error:'origin unavailable'}) }
}).listen(8088,'0.0.0.0')
