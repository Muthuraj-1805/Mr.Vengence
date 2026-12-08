FROM node:24-bookworm-slim AS node
FROM ghcr.io/astral-sh/uv:0.9.18-python3.13-bookworm-slim
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm
ENV DISABLE_AUTOUPDATER=1
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get -o APT::Update::Error-Mode=any -o Acquire::Retries=3 update \
    && apt-get -o Acquire::Retries=3 install -y --no-install-recommends git bash curl jq ripgrep postgresql-client redis-tools build-essential \
    && rm -rf /var/lib/apt/lists/* \
    && ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && npm install -g pnpm@10.28.0 @anthropic-ai/claude-code@2.1.336 \
    && groupadd --gid 1000 node && useradd --uid 1000 --gid 1000 --create-home --shell /bin/bash node \
    && install -d -o node -g node /workspace /home/node/.claude /home/node/.cache/uv /home/node/.local/share/pnpm/store
USER node
WORKDIR /workspace
RUN git config --global --add safe.directory /workspace
