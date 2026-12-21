FROM node:22-bookworm-slim
WORKDIR /lab
RUN apt-get update && apt-get install -y --no-install-recommends chromium ffmpeg fonts-noto-cjk && rm -rf /var/lib/apt/lists/*
RUN npm install --no-fund --no-audit --ignore-scripts playwright@1.55.0
COPY endurance.mjs .
RUN mkdir -p runs/R01/soak && chown -R node:node runs
USER node
ENV LAB_CONTAINER=1
ENTRYPOINT ["node","endurance.mjs"]
