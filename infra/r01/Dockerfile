FROM node:22-alpine AS build
WORKDIR /app
COPY apps/live-web/package.json apps/live-web/
COPY media/live-player/web/package.json media/live-player/web/
RUN echo '{"private":true,"workspaces":["apps/live-web","media/live-player/web"]}' > package.json && npm install --no-fund --no-audit
COPY apps/live-web/ apps/live-web/
COPY media/live-player/web/ media/live-player/web/
RUN npm run build -w @live/web
FROM node:22-alpine
WORKDIR /app
COPY --from=build /app/apps/live-web/dist ./dist
COPY infra/r01/gateway.mjs .
USER node
CMD ["node","gateway.mjs"]
