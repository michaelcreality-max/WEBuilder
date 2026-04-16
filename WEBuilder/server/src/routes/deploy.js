const express = require("express");
const config = require("../config");

function createDeployRouter() {
  return express.static(config.deployOutputRoot);
}

module.exports = {
  createDeployRouter
};
