FROM node:22-alpine

WORKDIR /app
COPY package*.json ./
RUN npm ci

COPY . .
ARG NEXT_PUBLIC_API_ORIGIN=http://backend:5000
ENV NEXT_PUBLIC_API_ORIGIN=${NEXT_PUBLIC_API_ORIGIN}
RUN npm run build

EXPOSE 3000
CMD ["npm", "run", "start"]
