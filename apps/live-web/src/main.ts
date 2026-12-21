import {createApp,h,ref} from 'vue'
import {watch} from '@live/player'
import './style.css'

type Lab={engine:string,playlist:string,state:string,run:string,boot:number,mbps:number,bytes:number,segments:number}
type Trial={utc:string,ok:boolean,ms:number|null,why:string}
const seconds=(ms:number)=> (ms/1000).toFixed(1)+' s'
const gb=(n:number)=> (n/1e9).toFixed(4)+' GB'
const btn=(name:string,id:string,click:()=>void,disabled=false)=>h('button',{id,onClick:click,disabled},name)
createApp({setup(){
  const lab=ref<Lab>(), video=ref<HTMLVideoElement>(), status=ref('未开始'),on=ref(false)
  const trials=ref<Trial[]>([]),notes=ref<number[]>([]),recovery=ref<number[]>([])
  const now=ref(Date.now()),term=ref('电脑'),failure=ref(''),startBytes=ref(-1)
  const stalled=ref(0),watched=ref(0),first=ref<number|null>(null)
  let stopPlayer:(()=>void)|undefined,pending:Trial|undefined,started=0,timer=0
  let previous=-1,last=0,firstAt=0,mark=0,markAt=0,netStart=0
  const reloading=ref(false),netSeconds=ref(0),delta=ref(0)
  const quantile=(x:number[],p:number)=>x.length?[...x].sort((a,b)=>a-b)[Math.ceil(x.length*p)-1]+' ms':'—'
  const csvCell=(s:unknown)=>'"'+String(s??'').replace(/"/g,'""')+'"'
  function finish(reason:string){
    if(!pending)return
    pending.why=reason
    trials.value.push({...pending})
    pending=undefined
    clearTimeout(timer)
  }
  function stop(){
    finish('提前结束')
    stopPlayer?.()
    stopPlayer=undefined
    on.value=false
    reloading.value=false
    status.value='已停止'
  }
  function start(){
    if(!lab.value || !video.value)return
    stop()
    started=performance.now()
    first.value=null
    firstAt=0
    previous=-1
    watched.value=stalled.value=0
    pending={utc:new Date().toISOString(),ok:false,ms:null,why:''}
    on.value=true
    status.value='连接中'
    timer=window.setTimeout(()=>finish('20 秒未出画'),20000)
    stopPlayer=watch(video.value,lab.value.playlist,s=>status.value=s,()=>{
      if(!firstAt){
        firstAt=last=performance.now()
        first.value=Math.round(firstAt-started)
        if(pending){
          pending.ok=true
          pending.ms=first.value
          finish('')
        }
      }
    })
  }
  function toggleMeter(){
    if(!lab.value)return
    if(startBytes.value>=0){startBytes.value=-1;return}
    netStart=performance.now()
    startBytes.value=lab.value.bytes
    delta.value=0
    netSeconds.value=0
  }
  async function poll(){
    try{
      const r=await fetch('/api/lab',{cache:'no-store',signal:AbortSignal.timeout(3500)})
      const info:Lab=await r.json()
      if(!info.playlist)throw Error()
      if(lab.value && lab.value.boot!==info.boot){
        stop()
        startBytes.value=-1
        failure.value='网关已重启，请导出旧记录后刷新页面'
        return
      }
      failure.value=''
      lab.value=info
      if(startBytes.value>=0){
        delta.value=info.bytes-startBytes.value
        netSeconds.value=Math.round((performance.now()-netStart)/1000)
      }
    }catch{failure.value='测量网关不可达，请检查 8088 服务'}
    setTimeout(poll,1500)
  }
  void poll()
  setInterval(()=>{
    now.value=Date.now()
    const v=video.value
    if(!v || !on.value || !firstAt)return
    const t=performance.now(),dt=t-last
    last=t
    if(document.hidden || dt>1500 || (v.paused && status.value==='播放中'))return
    watched.value+=dt
    if(v.currentTime===previous || v.readyState<2)stalled.value+=dt
    if(reloading.value && v.readyState>=2 && v.currentTime>previous && !v.paused && t-markAt>250 && v.currentTime!==mark){
      recovery.value.push(Math.round(t-markAt))
      reloading.value=false
    }
    previous=v.currentTime
  },250)
  function exportData(){
    const info=lab.value
    if(!info)return
    const rows:unknown[][]=[['run_id','方案','版本','终端','协议','类型','序号','起始UTC','成功','首帧ms','延迟ms','卡顿秒','应播秒','恢复秒','出站字节','CPU百分比','内存MiB','错误','证据路径']]
    const prefix=[info.run,info.engine,'R01',term.value,'HLS']
    trials.value.forEach((x,i)=>rows.push([...prefix,'start',i+1,x.utc,+x.ok,x.ms,'','','','','','','',x.why,'']))
    notes.value.forEach((x,i)=>rows.push([...prefix,'latency',i+1,'','', '',x,'','','','','','','','']))
    recovery.value.forEach((x,i)=>rows.push([...prefix,'recovery',i+1,'',+(x<=15000),'','','','',x/1000,'','','','','']))
    if(watched.value)rows.push([...prefix,'steady',1,'','','','',stalled.value/1000,watched.value/1000,'','','','','',''])
    if(netSeconds.value)rows.push([...prefix,'gateway',1,'','','','','',netSeconds.value,'',delta.value,'','','',''])
    const a=document.createElement('a')
    a.href=URL.createObjectURL(new Blob(['\ufeff'+rows.map(r=>r.map(csvCell).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}))
    a.download=info.run+'-'+term.value+'.csv'
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),5000)
  }
  const stat=(title:string,val:string)=>h('article',[h('small',title),h('strong',val)])
  return ()=>{
    const info=lab.value
    const ok=trials.value.flatMap(x=>x.ok && x.ms!==null?[x.ms]:[])
    return h('section',[
      h('header',[h('span','LIVE / R01  ·  '+(info?.engine.toUpperCase()??'…')),h('time',new Date(now.value).toISOString().slice(11,22)+' UTC')]),
      h('h1','双端看播实验'),
      h('p',failure.value||('源站 '+(info?.state??'…')+'　/　'+status.value+'　/　'+(info?.run??''))),
      h('video',{ref:video,controls:true,muted:true,playsinline:true}),
      h('nav',[
        h('select',{value:term.value,disabled:on.value||trials.value.length>0,onChange:(e:Event)=>term.value=(e.target as HTMLSelectElement).value},['电脑','手机'].map(x=>h('option',x))),
        btn('开始观看','start',start,!info||on.value||!!failure.value),
        btn('停止','stop',stop,!on.value),
        btn('导出 CSV','csv',exportData,!info||!!pending)
      ]),
      h('div',[
        stat('本次首帧',first.value===null?'—':first.value+' ms'),
        stat('起播成功',ok.length+' / '+trials.value.length),
        stat('首帧 P95',quantile(ok,.95)),
        stat('本次前台观察',seconds(watched.value)),
        stat('估算卡顿占比',watched.value?(100*stalled.value/watched.value).toFixed(2)+'%':'—'),
        stat('源到屏 P95 · 手测',quantile(notes.value,.95))
      ]),
      h('h2','双端合计 · HLS 分片'),
      h('div',[stat('近 3 秒出口',(info?.mbps??0)+' Mbps'),stat('区间流量',gb(delta.value)),stat('区间时长',netSeconds.value+' s')]),
      h('nav',[
        btn(startBytes.value<0?'开始区间计量':'冻结区间','meter',toggleMeter,!info),
        btn('记录延迟','latency',()=>{const x=prompt('源时间码与播放画面相差多少毫秒？');if(x && /^\d{1,7}$/.test(x)) notes.value.push(Number(x))}),
        btn(reloading.value?'等待恢复…':'标记 OBS 已重推','recover',()=>{markAt=performance.now();mark=video.value!.currentTime;reloading.value=true},!on.value||reloading.value)
      ]),
      h('p','恢复样本（秒） '+(recovery.value.map(x=>(x/1000).toFixed(2)).join(' / ')||'—')),
      h('p','请保持前台。只在电脑计量总流量。先停止，再导出；刷新页面会清空本端记录。')
    ])
  }
}}).mount('#app')
