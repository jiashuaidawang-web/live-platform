import {createApp,h,ref} from 'vue'
import {play,stop} from '@live/player'
import './style.css'

createApp({setup(){
  const url=ref(''), video=ref<HTMLVideoElement>(), status=ref('未连接')
  async function start(){
    if(!video.value)return
    status.value='连接中'
    try{await play(video.value,url.value);status.value='播放中'}
    catch{status.value='无法播放，请核对地址、协议与浏览器支持'}
  }
  return ()=>h('section',[
    h('small','LIVE CORE   /   R01'),h('h1','播放测试'),
    h('video',{ref:video,controls:true,playsinline:true,muted:true}),
    h('input',{placeholder:'浏览器原生支持的媒体 URL',value:url.value,onInput:(e:Event)=>url.value=(e.target as HTMLInputElement).value}),
    h('button',{onClick:start},'播放'),
    h('button',{onClick:()=>{if(video.value)stop(video.value);status.value='已停止'}},'停止'),
    h('p',status.value)
  ])
}}).mount('#app')
