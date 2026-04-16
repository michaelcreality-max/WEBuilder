const passport = require("passport");
const GoogleStrategy = require("passport-google-oauth20").Strategy;
const { query } = require("../db");
const config = require("../config");

async function upsertGoogleUser(profile) {
  const email = profile.emails?.[0]?.value;
  const avatarUrl = profile.photos?.[0]?.value || "";
  const name = profile.displayName || email;
  const googleId = profile.id;

  const existing = await query("SELECT id FROM users WHERE google_id = $1 OR email = $2 LIMIT 1", [googleId, email]);
  if (existing.rows[0]) {
    const updated = await query(
      `
      UPDATE users
      SET google_id = $1, email = $2, name = $3, avatar_url = $4, updated_at = NOW()
      WHERE id = $5
      RETURNING id, email, name, avatar_url, is_admin
      `,
      [googleId, email, name, avatarUrl, existing.rows[0].id]
    );
    return updated.rows[0];
  }

  const inserted = await query(
    `
    INSERT INTO users (google_id, email, name, avatar_url)
    VALUES ($1, $2, $3, $4)
    RETURNING id, email, name, avatar_url, is_admin
    `,
    [googleId, email, name, avatarUrl]
  );
  return inserted.rows[0];
}

function configureGoogleAuth() {
  if (!config.googleClientId || !config.googleClientSecret) {
    return;
  }
  passport.use(
    new GoogleStrategy(
      {
        clientID: config.googleClientId,
        clientSecret: config.googleClientSecret,
        callbackURL: config.googleCallbackUrl
      },
      async (accessToken, refreshToken, profile, done) => { // eslint-disable-line no-unused-vars
        try {
          const user = await upsertGoogleUser(profile);
          done(null, user);
        } catch (error) {
          done(error);
        }
      }
    )
  );
}

module.exports = {
  configureGoogleAuth,
  passport,
  upsertGoogleUser
};

