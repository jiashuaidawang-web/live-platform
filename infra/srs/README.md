从仓库根目录运行 docker compose -f infra/compose/compose.yaml --profile srs up -d。确认本地测试结果后同一命令将 up -d 替换为 down。两个配置共用端口，依次测试。试验前记录镜像 digest。
