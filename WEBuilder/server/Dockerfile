FROM node:20-alpine

WORKDIR /app/server

COPY server/package.json /app/server/package.json
RUN apk add --no-cache curl && npm install

COPY server /app/server
COPY migrations /app/migrations

RUN mkdir -p /app/storage/generated /app/storage/deployments

EXPOSE 3000

CMD ["npx", "pm2-runtime", "ecosystem.config.cjs"]
