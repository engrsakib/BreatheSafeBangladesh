FROM node:22-alpine
WORKDIR /app
RUN corepack enable
COPY package.json .
RUN pnpm install
COPY . .
RUN pnpm build
CMD ["sh", "-c", "echo 'BreatheSafe UI: http://localhost:3000 | Admin: http://localhost:3000/admin' && pnpm start"]
