module.exports = {
  apps: [
    {
      name: "webuilder-server",
      script: "./src/index.js",
      cwd: "/app/server",
      instances: 1,
      autorestart: true,
      watch: false,
      max_restarts: 10,
      exp_backoff_restart_delay: 100,
      env: {
        NODE_ENV: process.env.NODE_ENV || "production",
        PORT: process.env.PORT || "3000"
      }
    }
  ]
};

