import {createApp,h} from 'vue'
import './style.css'
const services = ['核心业务 · 8080','媒体控制 · 8081','实时消息 · 8082']
createApp({render:()=>h('section',[
  h('small','LIVE PLATFORM   /   R00'),h('h1','本地服务清单'),
  h('p','以下为开发配置，尚未接入实时监控。'),
  ...services.map(s=>h('article',[s,h('code','GET /health')]))
])}).mount('#app')
