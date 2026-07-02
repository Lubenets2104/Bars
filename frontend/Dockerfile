FROM docker.io/library/node:alpine AS base
WORKDIR /frontend
COPY . .
RUN npm install
RUN npm run build

FROM base AS dev
CMD [ "npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "8080" ]

FROM docker.io/library/nginx:alpine AS prod
COPY --from=base /frontend/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
CMD [ "nginx", "-g", "daemon off;" ]

