function requireAdmin(req, res, next) {
  if (!req.user || !req.user.isAdmin) {
    return res.status(403).json({ error: "Admin role required." });
  }
  return next();
}

module.exports = {
  requireAdmin
};

