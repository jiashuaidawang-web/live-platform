# R01-Perf-01 · 单路 RTMP 转 HLS 的分档测试

2026-12-21 · 分支 `perf/r01-hls` · 基线 `bb8067d` · 被测版本 `417db89`

## 范围

GitHub Actions 的 Ubuntu 临时运行机，两个独立任务各跑一个引擎。视频 testsrc2、H.264 ultrafast、720p30、GOP 60、目标 1872 kbps，音频 48kHz 正弦 AAC 128 kbps。无转码。每档新建 1、5、10、30 个独立 HTTP 客户端，每个客户端预取最新一个 TS 后开始计时，每秒轮询，保持 Cookie 和子播放列表。每档 20 秒，分片边界导致短窗口吞吐波动。结果按实际收完的 TS 字节统计，排除预热、播放列表、传输头和推流入站。客户端保持同步，可能出现集中请求。

- 分片 P95 采用所有客户端成功分片完整读取时间升序的第 ceil(0.95N) 项。未解码，不代表首帧或端到端时延。
- 各客户端须持续取得新分片，超过 12 秒没进展、播放列表断档或 HTTP 错误均报错。分片数与字节须与网关窗口增量相等，网关未重启且结束时 LIVE。失败终止升档。未完成档不纳入通过统计。
- CPU 为 docker stats 离散样本算术平均，100% 约为一个逻辑核。原始内存及网络累计量随样本保留。独立运行机的差异和短窗口会影响结果。

## 调试记录

1. [首测](https://github.com/jiashuaidawang-web/live-platform/actions/runs/50800354412) 两边均在第一档结束读取控制状态时遇到 RemoteDisconnected。监控连接空闲超过网关保活时间。现已在每次控制请求前重新建连，媒体请求不重试。独立 FFmpeg HLS 文件源搭配本地网关，30 路 13 秒窗口对账 210 个分片、108361320 字节。
2. `infra/r01/gateway.mjs` 的 SRS 健康探针原来每次都取主列表。模拟会话过期时，前七次请求中主列表请求由四次降为两次。现在复用子列表，出错或陈旧后重新发现。回归用例 `node tests/r01/probe.mjs`。未据此推算在线人数或吞吐提升。
3. [容器推流失败](https://github.com/jiashuaidawang-web/live-platform/actions/runs/50800531306) 的 source.log 显示静态镜像内 PATH 找不到 ffmpeg。改为绝对路径 /ffmpeg。历史失败实验不计入性能结果。

## [容器推流实测](https://github.com/jiashuaidawang-web/live-platform/actions/runs/50800881340)

各 4 vCPU、15.61 GiB，Docker 29.4.2，Compose 5.1.3。八档全部通过，重算原始样本数、字节和 P95 一致。原始记录见 [SRS](srs.jsonl) 与 [ZLM](zlm.jsonl)。静态 FFmpeg 7.1 镜像摘要 sha256:a8090df5f5608daef387e1b2e93b98aaacb4d92153ad904e7d715c725724fca4。

引擎|并发|分片|字节|Mbps|TS P95 ms|源站 CPU %|网关 CPU %
---|---:|---:|---:|---:|---:|---:|---:
srs|1|10|5269264|2.108|5.14|1.25|0.85
srs|5|50|26330340|10.532|19.91|1.57|2.27
srs|10|90|46879680|18.751|17.73|1.77|4.9
srs|30|270|142020840|56.8|72.97|3.1|13.39
zlm|1|9|4778396|1.911|4.84|2.41|0.34
zlm|5|45|23824300|9.529|12.14|2.74|0.72
zlm|10|90|47475640|18.988|21.45|2.87|1.88
zlm|30|270|144180960|57.661|41.22|3.66|8.01

30 路末次采样，SRS 源站和网关内存分别为 16.43、54.15 MiB，ZLM 为 12.84、62.76 MiB。暂未出现容量瓶颈。网关 CPU 高于源站，可优先测量完整分片缓存与复制的开销，尚无证据证明其为瓶颈。

[宿主 FFmpeg 对照](https://github.com/jiashuaidawang-web/live-platform/actions/runs/50800807263) 在 2cbb7c7 同网关上两组四档也通过。30 路 SRS 收到 287 片，60.620 Mbps，P95 36.96 ms。ZLM 收到 300 片，63.785 Mbps，P95 32.37 ms。两轮分片数及推流环境不同，不合并排名。

## [独立双浏览器播放测试](https://github.com/jiashuaidawang-web/live-platform/actions/runs/50800881127)

Chrome 双上下文各起播一次。SRS 首帧 613、612 ms，停推 10 秒后自重新启动推流至识别新画面 3221、3222 ms。ZLM 首帧 367、367 ms，恢复 2412、2416 ms。每个引擎仅一次中断，不作分位数推断。Windows 作业只做脚本检查。另见[工程基线](https://github.com/jiashuaidawang-web/live-platform/actions/runs/50800881165)。

## 同机复测

在本分支根目录，需 Python 3.9+、Docker Desktop Linux 容器与 Compose，确保 1935、8088 空闲，无其他播放、推流或实验。仅绑定回环。首次需要联网构建镜像。

```powershell
py -3 tools/r01/bench.py --docker-source --seconds 20
# 短测通过后，每档 10 分钟，先后各跑一套
py -3 tools/r01/bench.py --docker-source --seconds 600 --engine zlm
py -3 tools/r01/bench.py --docker-source --seconds 600 --engine srs
```

也可双击 tools/r01/bench.cmd，默认优先使用宿主 FFmpeg。输出 runs/R01/bench-时间 下的 JSONL、环境信息与推流日志。异常先检查 source.log、docker compose ls 和端口，勿把失败档当 0 值。实验自动清理独立 Compose 项目，强制终止后按项目名检查残留。需回退时切回原分支，本次未合并 main。

Windows 实机、家庭网络、OBS、手机解码、卡顿、端到端延迟、长稳及极限容量均为 NOT_RUN。优先在同一台机器交叉顺序复测 ZLM 和 SRS，再按 R01 执行卡完成双端 30 分钟、每端 20 次起播和 3 次断流恢复。暂不作最终选型。
