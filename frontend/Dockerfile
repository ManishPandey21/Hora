# ---- deps & build ----
FROM node:20-slim AS builder
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm install
COPY . .
# Build-time settings (inlined into the client bundle; see src/lib/site.ts and the README):
# NEXT_PUBLIC_BASE_PATH  sub-path when sharing a domain, e.g. /hora (empty: served at the root)
# NEXT_PUBLIC_VANSHAVALI_URL  e.g. https://vanshavali.app shows the "Back to Vanshavali" / Donate bar
ARG NEXT_PUBLIC_BASE_PATH=""
ARG NEXT_PUBLIC_VANSHAVALI_URL=""
ENV NEXT_PUBLIC_BASE_PATH=$NEXT_PUBLIC_BASE_PATH \
    NEXT_PUBLIC_VANSHAVALI_URL=$NEXT_PUBLIC_VANSHAVALI_URL
RUN npm run build

# ---- runtime ----
FROM node:20-slim AS runner
WORKDIR /app
ENV NODE_ENV=production
# next.config.mjs reads the base path again at start-up; it must match the build.
ARG NEXT_PUBLIC_BASE_PATH=""
ENV NEXT_PUBLIC_BASE_PATH=$NEXT_PUBLIC_BASE_PATH
COPY --from=builder /app/package.json ./package.json
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public
COPY --from=builder /app/next.config.mjs ./next.config.mjs

EXPOSE 3000
ENV BACKEND_URL=http://backend:8000
CMD ["npm", "run", "start", "--", "--port", "3000", "--hostname", "0.0.0.0"]
