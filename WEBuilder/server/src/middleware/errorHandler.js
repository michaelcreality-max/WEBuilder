function errorHandler(error, req, res, next) { // eslint-disable-line no-unused-vars
  const status = error.status || 500;
  const payload = {
    error: error.message || "Unexpected server error."
  };
  if (process.env.NODE_ENV !== "production" && error.stack) {
    payload.stack = error.stack;
  }
  res.status(status).json(payload);
}

function wrapAsync(handler) {
  return function wrapped(req, res, next) {
    Promise.resolve(handler(req, res, next)).catch(next);
  };
}

module.exports = {
  errorHandler,
  wrapAsync
};

