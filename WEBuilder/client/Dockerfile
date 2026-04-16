FROM node:20-alpine AS build

WORKDIR /app/client

COPY client/package.json /app/client/package.json
RUN npm install

COPY client /app/client
RUN npm run build

EXPOSE 4173

CMD ["npm", "run", "preview", "--", "--host", "0.0.0.0", "--port", "4173"]

