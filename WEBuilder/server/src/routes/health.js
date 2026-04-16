const express = require("express");
const { healthcheck } = require("../db");

function createHealthRouter(aiGateway) {
  const router = express.Router();

  router.get("/", async (req, res, next) => {
    try {
      await healthcheck();
      const ai = await aiGateway.healthSummary();
      res.json({
        status: "ok",
        database: true,
        ai
      });
    } catch (error) {
      next(error);
    }
  });

  return router;
}

module.exports = {
  createHealthRouter
};

