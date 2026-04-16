const config = require("../config");

class AiGateway {
  constructor(options = {}) {
    this.primaryUrl = options.primaryUrl || config.aiPrimaryUrl;
    this.backupUrl = options.backupUrl || config.aiBackupUrl;
    this.healthCacheMs = options.healthCacheMs || config.aiHealthCacheMs;
    this.cache = new Map();
  }

  async healthcheck(baseUrl) {
    const cached = this.cache.get(baseUrl);
    const now = Date.now();
    if (cached && now - cached.timestamp < this.healthCacheMs) {
      return cached.value;
    }

    try {
      const response = await fetch(`${baseUrl}/health`);
      const healthy = response.ok;
      this.cache.set(baseUrl, { value: healthy, timestamp: now });
      return healthy;
    } catch (error) {
      this.cache.set(baseUrl, { value: false, timestamp: now });
      return false;
    }
  }

  async chooseBackend() {
    const primaryHealthy = await this.healthcheck(this.primaryUrl);
    if (primaryHealthy) {
      return this.primaryUrl;
    }

    const backupHealthy = await this.healthcheck(this.backupUrl);
    if (backupHealthy) {
      return this.backupUrl;
    }

    throw new Error("No healthy AI backend is currently available.");
  }

  async healthSummary() {
    return {
      primary: await this.healthcheck(this.primaryUrl),
      backup: await this.healthcheck(this.backupUrl)
    };
  }

  async generate(payload) {
    const backend = await this.chooseBackend();
    const response = await fetch(`${backend}/api/v1/generate`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload)
    });
    if (!response.ok) {
      throw new Error(`AI backend error: ${response.status}`);
    }
    return response.json();
  }

  async streamGeneration(payload, onEvent) {
    const backend = await this.chooseBackend();
    try {
      await this._streamFromBackend(backend, payload, onEvent);
    } catch (error) {
      if (backend !== this.backupUrl && (await this.healthcheck(this.backupUrl))) {
        await this._streamFromBackend(this.backupUrl, payload, onEvent);
        return;
      }
      throw error;
    }
  }

  async _streamFromBackend(baseUrl, payload, onEvent) {
    const response = await fetch(`${baseUrl}/api/v1/generate/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload)
    });

    if (!response.ok || !response.body) {
      throw new Error(`Streaming AI backend error: ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) {
        break;
      }
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";
      for (const line of lines) {
        if (!line.trim()) {
          continue;
        }
        const event = JSON.parse(line);
        await onEvent(event);
      }
    }

    if (buffer.trim()) {
      await onEvent(JSON.parse(buffer));
    }
  }
}

module.exports = {
  AiGateway
};

