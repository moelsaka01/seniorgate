# syntax=docker/dockerfile:1.7
# Build with: docker build --secret id=npm_token,env=NPM_TOKEN .
FROM node:20.18.0-bookworm-slim AS deps
WORKDIR /app
COPY package.json package-lock.json ./
# The token is mounted only for this RUN and never written to a layer or the image config.
RUN --mount=type=secret,id=npm_token \
    NPM_CONFIG_//registry.npmjs.org/:_authToken="$(cat /run/secrets/npm_token)" npm ci

FROM deps AS builder
COPY . .
RUN npm run build && npm prune --omit=dev

FROM node:20.18.0-bookworm-slim AS runtime
ENV NODE_ENV=production
WORKDIR /app
COPY --from=builder --chown=node:node /app/node_modules ./node_modules
COPY --from=builder --chown=node:node /app/dist ./dist
COPY --chown=node:node package.json ./
USER node
CMD ["node", "dist/server.js"]
