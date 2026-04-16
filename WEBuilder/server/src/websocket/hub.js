const { WebSocketServer } = require("ws");
const { URL } = require("url");
const { verifyToken } = require("../services/jwtService");

class WebSocketHub {
  constructor() {
    this.channels = new Map();
  }

  channelKey(userId, projectId) {
    return `${userId}:${projectId}`;
  }

  subscribe(key, socket) {
    if (!this.channels.has(key)) {
      this.channels.set(key, new Set());
    }
    this.channels.get(key).add(socket);
    socket.on("close", () => {
      const set = this.channels.get(key);
      if (!set) {
        return;
      }
      set.delete(socket);
      if (set.size === 0) {
        this.channels.delete(key);
      }
    });
  }

  broadcast(key, payload) {
    const clients = this.channels.get(key);
    if (!clients) {
      return;
    }
    const text = JSON.stringify(payload);
    for (const client of clients) {
      if (client.readyState === 1) {
        client.send(text);
      }
    }
  }

  attach(server) {
    const wss = new WebSocketServer({ noServer: true });
    server.on("upgrade", (request, socket, head) => {
      const url = new URL(request.url, "http://localhost");
      if (url.pathname !== "/ws") {
        socket.destroy();
        return;
      }
      let payload;
      try {
        payload = verifyToken(url.searchParams.get("token"));
      } catch (error) {
        socket.destroy();
        return;
      }
      wss.handleUpgrade(request, socket, head, (ws) => {
        ws.user = payload;
        ws.send(JSON.stringify({ type: "connected" }));
        ws.on("message", (raw) => {
          try {
            const message = JSON.parse(String(raw));
            if (message.type === "subscribe" && message.projectId) {
              this.subscribe(this.channelKey(payload.sub, message.projectId), ws);
              ws.send(JSON.stringify({ type: "subscribed", projectId: message.projectId }));
            }
          } catch (error) {
            ws.send(JSON.stringify({ type: "error", message: "Invalid WebSocket payload." }));
          }
        });
      });
    });
  }
}

module.exports = {
  WebSocketHub
};

