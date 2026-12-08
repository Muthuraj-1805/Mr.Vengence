FROM node:24-bookworm-slim AS tooling
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm install -g pnpm@10.28.0

FROM tooling AS development
WORKDIR /workspace
COPY --chown=node:node pnpm-workspace.yaml pnpm-lock.yaml package.json ./
COPY --chown=node:node apps/web/package.json apps/web/package.json
RUN chown node:node /workspace
USER node
RUN --mount=type=cache,id=alter-web-pnpm,target=/var/cache/alter-pnpm,uid=1000,gid=1000 \
    mkdir -p /home/node/.local/share/pnpm/store \
    && cp -a /var/cache/alter-pnpm/. /home/node/.local/share/pnpm/store/ \
    && pnpm install --frozen-lockfile \
    && cp -a /home/node/.local/share/pnpm/store/. /var/cache/alter-pnpm/
COPY --chown=node:node apps/web/ apps/web/
WORKDIR /workspace/apps/web

FROM development AS build
RUN pnpm build

FROM node:24-bookworm-slim AS runtime
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0
WORKDIR /app
COPY --from=build --chown=node:node /workspace/apps/web/.next/standalone ./
COPY --from=build --chown=node:node /workspace/apps/web/.next/static ./apps/web/.next/static
COPY --from=build --chown=node:node /workspace/apps/web/public ./apps/web/public
USER node
CMD ["node", "apps/web/server.js"]

FROM ghcr.io/astral-sh/uv:0.9.18-python3.13-bookworm-slim AS certificates

FROM tooling AS browser
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/playwright PLAYWRIGHT_DOWNLOAD_CONNECTION_TIMEOUT=180000
COPY --from=certificates /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/ca-certificates.crt
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get -o APT::Update::Error-Mode=any -o Acquire::Retries=3 update \
    && npx --yes playwright@1.57.0 install --with-deps --only-shell chromium \
    && rm -rf /var/lib/apt/lists/*

FROM browser AS e2e
COPY --from=development --chown=node:node /workspace /workspace
WORKDIR /workspace/apps/web
COPY --chown=node:node tests/e2e ./e2e
USER node
CMD ["pnpm", "exec", "playwright", "test"]
