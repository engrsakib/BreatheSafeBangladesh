FROM node:22-alpine
WORKDIR /app
RUN corepack enable
COPY package.json .
RUN pnpm install --frozen-lockfile=false --allow-build=sharp
COPY . .
RUN pnpm build
CMD ["sh", "-c", "echo 'BreatheSafe user web: http://localhost:3005 | Admin dashboard: http://localhost:3006/admin | API docs: http://localhost:4000/docs' && pnpm start"]
