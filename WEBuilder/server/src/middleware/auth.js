const { query } = require("../db");
const { verifyToken } = require("../services/jwtService");

async function requireAuth(req, res, next) {
  try {
    const header = req.headers.authorization || "";
    const token = header.startsWith("Bearer ") ? header.slice(7) : req.query.token;
    if (!token) {
      return res.status(401).json({ error: "Authentication token missing." });
    }
    const payload = verifyToken(token);
    const result = await query(
      "SELECT id, email, name, avatar_url, is_admin FROM users WHERE id = $1 LIMIT 1",
      [payload.sub]
    );
    if (!result.rows[0]) {
      return res.status(401).json({ error: "User not found." });
    }
    req.user = {
      id: result.rows[0].id,
      email: result.rows[0].email,
      name: result.rows[0].name,
      avatarUrl: result.rows[0].avatar_url,
      isAdmin: result.rows[0].is_admin
    };
    next();
  } catch (error) {
    return res.status(401).json({ error: "Invalid or expired token." });
  }
}

module.exports = {
  requireAuth
};

