import Hls from 'hls.js'

/** Recreate the decoder after an ended playlist, fatal network error or stalled clock. */
export function watch(video: HTMLVideoElement, path: string, notify:(s:string)=>void, frame:()=>void) {
  let hls:Hls|undefined, stopped=false, retry=0, previous=-1, serial=0
  let changed=performance.now(), active=false
  function release(){
    serial++
    hls?.destroy()
    hls=undefined
    video.pause()
    video.removeAttribute('src')
    video.load()
  }
  function reconnect(){
    if(stopped || retry)return
    notify('等待直播信号')
    retry=window.setTimeout(connect,1800)
  }
  function connect(){
    retry=0
    if(stopped)return
    release()
    const tag=serial
    previous=-1
    changed=performance.now()
    active=false
    const start=()=>{
      if(tag!==serial)return
      video.play().catch(e=>{
        if(tag!==serial)return
        if(e.name==='NotAllowedError')notify('请点画面播放')
        else reconnect()
      })
    }
    if(video.canPlayType('application/vnd.apple.mpegurl') && !Hls.isSupported()){
      video.src=path
      start()
    }else if(Hls.isSupported()){
      hls=new Hls({liveSyncDurationCount:2,liveMaxLatencyDurationCount:5,backBufferLength:10,maxBufferLength:10})
      hls.on(Hls.Events.ERROR,(_,d)=>{if(tag===serial && d.fatal)reconnect()})
      hls.on(Hls.Events.MANIFEST_PARSED,start)
      hls.loadSource(path)
      hls.attachMedia(video)
    }else notify('该浏览器缺少 HLS 支持')
  }
  const playing=()=>{
    active=true
    changed=performance.now()
    notify('播放中')
    const tag=serial
    if(typeof video.requestVideoFrameCallback==='function'){
      video.requestVideoFrameCallback(()=>{if(tag===serial)frame()})
    }else frame()
  }
  video.addEventListener('playing',playing)
  video.addEventListener('ended',reconnect)
  const monitor=window.setInterval(()=>{
    if(video.currentTime!==previous){
      previous=video.currentTime
      changed=performance.now()
    }else if(!video.paused || !active || video.error){
      const elapsed=performance.now()-changed
      if(elapsed>1800 && active)notify('缓冲中')
      if(elapsed>(active?5500:16000))reconnect()
    }
  },500)
  connect()
  return ()=>{
    stopped=true
    window.clearInterval(monitor)
    window.clearTimeout(retry)
    video.removeEventListener('playing',playing)
    video.removeEventListener('ended',reconnect)
    release()
  }
}
