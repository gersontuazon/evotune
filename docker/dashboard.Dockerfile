# STATUS: UNTESTED — Docker is not installed on the EvoTune build/test machine.
# Verify locally with `docker compose build dashboard` before relying on this image.

FROM node:22-alpine AS builder

WORKDIR /app

ARG NEXT_PUBLIC_EVOTUNE_API=http://127.0.0.1:8000
ENV NEXT_PUBLIC_EVOTUNE_API=${NEXT_PUBLIC_EVOTUNE_API} \
    NEXT_TELEMETRY_DISABLED=1

COPY dashboard/package.json dashboard/package-lock.json ./
RUN npm ci

COPY dashboard/ ./
RUN npm run build

FROM node:22-alpine AS runner

WORKDIR /app

ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0

RUN addgroup -S evotune && adduser -S evotune -G evotune

COPY --from=builder --chown=evotune:evotune /app/package.json ./package.json
COPY --from=builder --chown=evotune:evotune /app/package-lock.json ./package-lock.json
COPY --from=builder --chown=evotune:evotune /app/node_modules ./node_modules
COPY --from=builder --chown=evotune:evotune /app/.next ./.next

USER evotune

EXPOSE 3000

CMD ["npm", "run", "start"]
