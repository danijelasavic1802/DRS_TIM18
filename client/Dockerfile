# Client (React + Vite) u dve faze:
#  1) node - build aplikacije u staticke fajlove
#  2) nginx - servira fajlove (kao docker-nginx primer sa vezbi) i prosledjuje /api i /ws ka Engine-u

# ---------- 1. build ----------
FROM node:20-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# API se poziva na istoj adresi sa koje je otvorena stranica (nginx ga prosledjuje Engine-u),
# pa isti build radi na bilo kom racunaru i IP adresi.
ENV VITE_API_URL=/api
RUN npm run build

# ---------- 2. nginx ----------
FROM nginx:1.27-alpine
# Sablon se pri pokretanju popunjava promenljivom ENGINE_UPSTREAM (adresa Engine-a)
COPY nginx/default.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
ENV ENGINE_UPSTREAM=engine:5000
EXPOSE 80
