FROM node:24-bookworm-slim
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1 API_ORIGIN=http://api:8000
ARG SITE_URL
ENV SITE_URL=${SITE_URL}
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build && chown -R node .next
USER node
CMD ["npm","start"]
