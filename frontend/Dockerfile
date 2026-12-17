FROM node:24-alpine

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# Trade-off: `vite preview` serves the build and proxies /api (see vite.config.ts);
# put nginx in front if this ever faces real traffic.
CMD ["npm", "run", "preview", "--", "--host", "0.0.0.0", "--port", "3000"]
