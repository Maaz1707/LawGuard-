FROM node:22-alpine AS dependencies
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit
FROM node:22-alpine AS build
WORKDIR /app
COPY --from=dependencies /app/node_modules ./node_modules
COPY . .
ARG LAWGUARD_API_INTERNAL_URL=http://api:3001
ENV NEXT_TELEMETRY_DISABLED=1 LAWGUARD_API_INTERNAL_URL=$LAWGUARD_API_INTERNAL_URL
RUN npm run build
FROM node:22-alpine AS runtime
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 HOSTNAME=0.0.0.0
RUN addgroup --system lawguard && adduser --system --ingroup lawguard lawguard
COPY --from=build --chown=lawguard:lawguard /app/.next/standalone ./
COPY --from=build --chown=lawguard:lawguard /app/.next/static ./.next/static
COPY --from=build --chown=lawguard:lawguard /app/public ./public
USER lawguard
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1:3000/
CMD ["node", "server.js"]
