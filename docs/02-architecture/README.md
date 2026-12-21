|编号|工程|主要技术栈|职责|优先级|
|---|---|---|---|---|
|01|services/live-server|Java 21 · Spring Boot|平台核心业务|P0|
|02|apps/live-web|Vue 3 + TypeScript|用户网页直播平台|P0|
|03|apps/live-admin|Vue 3 + TypeScript|平台运营及管理后台|P0|
|04|media/live-media|C/C++|音视频处理与转码|P0|
|05|services/live-control|Java 21|流媒体控制与资源调度|P0|
|06|services/live-im|Java + Netty|弹幕及实时互动|P0|
|07|media/live-player|TypeScript + C++|自主播放器及 SDK|P0|
|08|apps/live-app|Flutter + 原生|Android 及 iOS 客户端|P1|
|09|apps/live-studio|C++ + Qt|PC 直播伴侣|P1|
|10|intelligence/live-ai|Python + Java 协作|AI 直播助手与内容分析|P1|
|11|intelligence/live-recommend|Python + Java 协作|个性化推荐系统|P1|
|12|media/live-edge|C++|边缘分发及 P2P 实验|P2|

八项能力与工程映射及依赖方向见根目录规划。核心业务只依赖协议，视频走独立媒体链路。
