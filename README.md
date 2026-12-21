# Live Platform · 直播平台

P00-R00 · 0.1.0-SNAPSHOT · [根目录工程规划](直播平台_项目划分与工程架构规划_V1.0.md) · [项目总纲](docs/00-project/项目总纲与执行手册_V1.0.md) · [R01 实验步骤](research/R01-media-selection/README.md)

**首个实战入口 → [R01 双端看播部署、测试与排障](R01-双端看播实战.md)**。只需启动 Windows 的两个实验容器，再用 Mac OBS 推流。

P00 业务框架继续保留。三个 Spring Boot 入口只提供本地健康检查；业务域用独立 Maven 模块划分，未实现开播 API、交易、IM 长连接或生产调度。Web 已接入 R01 的同源 HLS 实验网关，管理页为静态清单。Flutter 与 Qt 是离线界面。C++ 库演示边界检查，Python 提供分钟索引和最近开播排序，均不连接真实模型或公有云。

## 从仓库根目录验证

|目的|命令|
|---|---|
|结构、81 组费用与离线算法|python3 tests/integration/check.py （3.11+）|
|Java 21 与 Maven 3.9|mvn -B verify，随后 bash tests/integration/java.sh 临时启动三个服务并验证后退出|
|单独运行业务|java -jar services/live-server/live-bootstrap/target/live-bootstrap-0.1.0-SNAPSHOT.jar|
|CMake 3.20+ 和 C++17|cmake -S . -B build && cmake --build build && ctest --test-dir build --output-on-failure|
|桌面端可选 Qt6 Widgets|cmake -S apps/live-studio -B build/studio -DWITH_QT=ON && cmake --build build/studio|
|Node 22 与 npm workspaces|npm install && npm run build，再使用 npm run dev -w @live/admin 查看后台。观看页须配套 R01 网关|
|移动端|cd apps/live-app && flutter pub get && flutter test。需安装 Flutter，真机开发先在该目录用 flutter create --platforms=android,ios --project-name=live_app . 生成宿主并审查差异|
|Python 独立构建|在虚拟环境 pip install ./intelligence/live-ai ./intelligence/live-recommend 后使用 python -m live_ai 或 python -m live_recommend|
|生成协议|安装 protoc 后运行 sh tools/generators/proto.sh|
|成本试算|python3 tools/cost-calculator/cost.py --avg 1000 --peak 3000 --mbps 2 --share 0|

Web、管理、业务、媒体控制、IM 本地端口依次为 5173、5174、8080、8081、8082。三个 API 均为 GET /health。CI 以跨栈验证为主，后续完善依赖锁定和路径增量构建。

## R01 独立实验

[双候选测试记录与未测项](management/reports/R01-ci-smoke.md)

在仓库根目录用 Windows PowerShell 运行 `.\tools\r01\lab.ps1 check`，按上方手册选择局域网地址。实验使用 infra/r01。旧 infra/compose 只用于源站单独调试，两套配置不能并行。真机对照和云采购均未执行。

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
