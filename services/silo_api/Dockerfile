FROM node:22-alpine
WORKDIR /app
COPY services/silo_api/package.json ./services/silo_api/package.json
WORKDIR /app/services/silo_api
RUN npm install --omit=dev
WORKDIR /app
COPY src/trading ./src/trading
COPY services/silo_api ./services/silo_api
WORKDIR /app/services/silo_api
ENV NODE_ENV=production
EXPOSE 8080
CMD ["npm","start"]
