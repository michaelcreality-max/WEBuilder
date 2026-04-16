const express = require("express");
const { issueToken } = require("../services/jwtService");
const { configureGoogleAuth, passport } = require("../services/googleAuthService");
const { requireAuth } = require("../middleware/auth");

configureGoogleAuth();

const router = express.Router();

router.use(passport.initialize());

router.get("/google", (req, res, next) => {
  if (!process.env.GOOGLE_CLIENT_ID || !process.env.GOOGLE_CLIENT_SECRET) {
    return res.status(503).json({ error: "Google OAuth is not configured." });
  }
  return passport.authenticate("google", {
    scope: ["profile", "email"],
    prompt: "select_account",
    session: false
  })(req, res, next);
});

router.get(
  "/google/callback",
  passport.authenticate("google", { session: false, failureRedirect: "/api/auth/failure" }),
  (req, res) => {
    const token = issueToken(req.user);
    const redirectUrl = new URL(`${process.env.CLIENT_URL || "http://localhost:5173"}/auth/callback`);
    redirectUrl.searchParams.set("token", token);
    res.redirect(redirectUrl.toString());
  }
);

router.get("/failure", (req, res) => {
  res.status(401).json({ error: "OAuth login failed." });
});

router.get("/me", requireAuth, (req, res) => {
  res.json({ user: req.user });
});

router.post("/logout", (req, res) => {
  res.json({ success: true });
});

module.exports = router;

