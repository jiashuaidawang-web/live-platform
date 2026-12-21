import assert from 'node:assert/strict'
import http from 'node:http'
import {setTimeout as sleep} from 'node:timers/promises'
const calls=[]
const schedule=globalThis.setTimeout
globalThis.setTimeout=(fn,ms,...args)=>schedule(fn,fn.name==='probe'?20:ms,...args)
http.Server.prototype.listen=function(){return this} // no external socket
globalThis.fetch=async url=>{
  const u=new URL(url)
  calls.push(u.search || 'master')
  if(!u.search) return new Response('#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=2000000\n/live/r01.m3u8?hls_ctx='+calls.length)
  if(calls.length===4)return new Response('expired',{status:404})
  return new Response('#EXTM3U\n#EXTINF:2,\nr01-1-'+calls.length+'.ts')
}
await import('../../infra/r01/gateway.mjs')
for(let i=0;i<100 && calls.length<7;i++)await sleep(10)
console.log('probe requests',calls.slice(0,7))
assert.deepEqual(calls.slice(0,7),['master','?hls_ctx=1','?hls_ctx=1','?hls_ctx=1','master','?hls_ctx=5','?hls_ctx=5'])
process.exit(0)
