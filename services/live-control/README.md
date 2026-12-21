### services/live-control

- `live-control-bootstrap/`　服务启动
- `live-control-node/`　节点管理
- `live-control-stream/`　流状态
- `live-control-ingest/`　推流接入
- `live-control-transcode/`　转码任务
- `live-control-record/`　录制管理
- `live-control-cdn/`　分发线路
- `live-control-scheduler/`　任务调度
- `live-control-quality/`　质量采集
- `live-control-cost/`　成本核算
- `live-control-alert/`　告警
- `live-control-adapter/`　媒体适配器
- `live-control-audit/`　操作审计

适配器子工程为 adapter-srs、adapter-zlmediakit、adapter-aliyun、adapter-tencent、adapter-self-hosted。

构建方式见根目录。仅预建模块及最小入口，正式业务见阶段路线。
