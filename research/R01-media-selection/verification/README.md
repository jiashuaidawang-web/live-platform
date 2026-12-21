# R01 本机验收

## 自动化预验

本分支仓库根目录，Docker Desktop 使用 Linux 容器，Python 3.9+。保持供电、避免睡眠，1935 与 8088 留空，关闭其他播放页面。检查 Docker 当前上下文确为本地。所有媒体端口仅绑定回环。浏览器测试容器内安装 Debian Chromium、Playwright、FFmpeg。首次构建需访问 npm、Debian 镜像及 Docker 镜像仓库。摄像头、CUDA 和 Java 服务无需启动。

```powershell
docker compose version
py -3 tools/r01/accept.py
```

压力测试 SRS、ZLM 各跑一次，每套按 1、5、10、30 路各 600 秒。浏览器测试按 SRS、ZLM、ZLM、SRS 的顺序运行，每次分别在两个全新浏览器上下文各起播 20 次，然后单独连续播放 30 分钟，再测三次停推 10 秒后恢复，最后检查旧播放列表陈旧和停止拉流。净测量时间至少 200 分钟，另计构建、恢复、预热等。可加 --quick 做流程检查，每档仅 20 秒，每套仅一轮 30 秒稳态。快速测试不能替代长测。用 --engine srs 或 --engine zlm 单测一套时没有交叉复跑。

每次测试独立创建 Compose 项目。异常退出后用 docker compose ls 检查残留，对照日志中的项目名，仅清理本次项目。输出 runs/R01/ 下的 bench-* 和 accept-*。status.json 中 R02 始终为 HOLD。播放器识别颜色标记及合成帧号，估值包含 FFmpeg 启动时间、采样误差和编码缓冲。画面采样不等同于实体屏幕结果。合成测试失败时先看 events.jsonl、容器构建和源日志。首帧与卡顿、源到屏时延分别判断。未进入测量的失败阶段不能按零值参与统计。

## 实机验收

按[局域网手册](../../../R01-双端看播实战.md)运行 Mac OBS、Windows Docker 及真手机。实机上每套独立运行两次，建议按 SRS、ZLM、ZLM、SRS 的顺序。每轮保持同一网关，分批导出，不刷新混用。保留原始导出文件，同屏录像、CPU、内存及网卡采样另存。真实数据只存本地。

将每轮 CSV 的工作副本放入证据目录的 1、2、3、4 子目录。每个子目录下分别建 电脑 和 手机。每端包含以下三个文件。

- start.csv 仅此批做 20 次起播，失败也保留。
- steady.csv 两端各保持连续前台观看满 1800 秒，在此批固定间隔记录时间码差。电脑计量双端网关区间，避免重复。应播秒和区间秒都要达到 1800。
- recovery.csv 单独停推 10 秒再重推三次，确认画面中的时间码更新。网页操作只测量时钟推进，需要同屏录像复核。失败未生成记录时保留录像和说明，数据缺失判定 INCOMPLETE。

```powershell
py -3 research/R01-media-selection/verification/test_audit.py
py -3 research/R01-media-selection/verification/audit.py .\runs\R01\evidence
```

每轮每端至少 19/20 起播，三次重推均在 15 秒内恢复。首帧 P95 不超过 2 秒，源到屏 P95 不超过 5 秒，卡顿率不超过 2%。CSV 合格后仍须核对物理设备、录像、连续性、旧流终止和资源日志。只有完成媒体选型、记录选择理由后可放行 R02。