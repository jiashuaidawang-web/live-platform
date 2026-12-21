# 02 架构与实现边界

|系统|第一版|扩展条件|
|---|---|---|
|LiveCore 媒体|OBS 送 RTMP 至 SRS 或 ZLMediaKit，原画 HTTP-FLV 或 HLS，单独录制|引入 FFmpeg、NVENC 或 Quick Sync，接入 SRT、WebRTC 和多码率|
|LiveEngine 业务|Java 21、Spring Boot 3 模块化单体，Vue 3 + TypeScript，MySQL、Redis、WebSocket|按连接数独立 Netty 网关，按事件积压引入 Kafka、ClickHouse|
|LiveNetwork 分发|局域网直连后接单 CDN，统一签发播放地址与采集播放质量|多云切换、边缘节点和经授权 P2P 独立试验|
|LiveAI 分析|授权回放及报表离线处理，语音转写、OCR、时间轴|LangChain4j、LangGraph4j 编排，按检索需求引入 Qdrant|

媒体字节由媒体服务和 CDN 承担。业务 API 负责身份、房间、推流授权、播放地址、事件、费用和处置。录制写入 MinIO 或云对象存储。Docker Compose 管理实验环境，Prometheus、Grafana 记录资源与质量。API 和日志不保存完整推流密钥。

**本地分工**　Mac 负责开发和播放。Windows 实验机负责媒体与存储，先盘点余量，不重建阵列。千兆接入需另测持续上行、丢包、抖动和跨网表现。正式源站另评估合同及冗余。直连可用人数粗估为上行 Mbps × 0.8 ÷ 单人总 Mbps，100Mbps 上行约 40 人，仅为网络上限估计。

### 场次模型与接口草案

- anchor_id 表示主播，room_id 表示长期房间，session_id 表示单次开播。每次重开生成新场次，宽限期内重连沿用场次，stream_id 表示具体媒体流。不要直接用房间号结算。
- 状态依次为准备、检测、直播中、重连中、已结束、结算、复盘完成。检测失败返回准备。重连成功返回直播中，超时结束。违规中断保存原因后结束，过期回调不能复活场次。
- POST /rooms/{id}/sessions 创建场次，POST /sessions/{id}/publish-ticket 发短期推流凭证，GET /sessions/{id}/playback 返回授权播放信息，POST /sessions/{id}/end 幂等结束。媒体上下线回调验签并按事件去重。
- 存储建议包括 anchor、room、live_session、stream_variant、watch_interval、interaction_event、moderation_case、recording、cost_daily、gift_ledger。唯一约束覆盖 event_id 和业务订单号。缓存心跳过期后修正在线人数。
- 模块按账号、房间、场次、媒体、互动、商品、订单、流量、分析、回放、风控、连接器、知识库、Agent、审计、Web 划分。按负载和故障隔离需求拆进程。

### 互动事件与负载

公共字段为 event_id、session_id、room_id、actor_ref、event_type、occurred_at、received_at、schema_version、payload。时间统一记录 UTC，报表按业务时区切日。去重后再计算指标。

|事件|处理方式|
|---|---|
|ROOM_ENTER / ROOM_LEAVE / ROOM_HEARTBEAT|心跳过期补离开，进入提醒抽样，用户去重|
|COMMENT_SEND / LIKE / FOLLOW / SHARE|评论先审后发，限频和批量广播，点赞按时间窗聚合|
|GIFT_SEND / FANS_JOIN|连送动画可合并，权益及账本按业务单据逐笔处理|
|PRODUCT_CLICK / ORDER_CREATE / ORDER_PAID|关联商品与讲解窗口，支付状态单独核对|
|REPORT / MUTE / SESSION_END|可靠送达、权限校验、保留处置记录|

10 万观看者每秒 1,000 条消息全量广播，理论达到每秒 1 亿次投递。分别测消息队列积压、端到端延迟及投递失败。交易和管理指令不得跟随普通消息丢弃。

连麦或 PK 仅让参与者进入 RTC，SFU 转发给参与者，合成一路节目流送普通观众。独立记录 RTC 人分钟、混流费及普通播放费，连麦失败回退主播单人流。
