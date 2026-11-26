FROM node:20.18.0-slim AS b
# RUN --mount=type=secret,id=npm --omit=dev
FROM node:20.18.0-slim
USER node
COPY --from=b /app/dist ./dist
CMD ["node", "server.js"]
