const path = require("path");
const dotenv = require("dotenv");

dotenv.config({ path: path.resolve(__dirname, "../../.env") });

function resolvePath(value, fallback) {
  const candidate = value || fallback;
  return path.isAbsolute(candidate) ? candidate : path.resolve(__dirname, "../../", candidate);
}

const config = {
  nodeEnv: process.env.NODE_ENV || "development",
  port: Number(process.env.PORT || 3000),
  databaseUrl: process.env.DATABASE_URL || "postgresql://webuilder:webuilder@localhost:5432/webuilder",
  jwtSecret: process.env.JWT_SECRET || "change-me",
  jwtExpiresIn: process.env.JWT_EXPIRES_IN || "7d",
  googleClientId: process.env.GOOGLE_CLIENT_ID || "",
  googleClientSecret: process.env.GOOGLE_CLIENT_SECRET || "",
  googleCallbackUrl: process.env.GOOGLE_CALLBACK_URL || "http://localhost:3000/api/auth/google/callback",
  clientUrl: process.env.CLIENT_URL || "http://localhost:5173",
  corsOrigin: process.env.CORS_ORIGIN || process.env.CLIENT_URL || "http://localhost:5173",
  publicBaseUrl: process.env.PUBLIC_BASE_URL || "http://localhost:3000",
  autoMigrate: String(process.env.AUTO_MIGRATE || "true").toLowerCase() === "true",
  storageRoot: resolvePath(process.env.STORAGE_ROOT, "storage/generated"),
  deployOutputRoot: resolvePath(process.env.DEPLOY_OUTPUT_ROOT, "storage/deployments"),
  deployTarget: process.env.DEPLOY_TARGET || "self_hosted",
  selfHostedDeployRoute: process.env.SELF_HOSTED_DEPLOY_ROUTE || "/published",
  railwayStaticOutputDir: resolvePath(process.env.RAILWAY_STATIC_OUTPUT_DIR, "storage/deployments/railway"),
  railwayPublicDomain: process.env.RAILWAY_PUBLIC_DOMAIN || "",
  netlifySiteId: process.env.NETLIFY_SITE_ID || "",
  netlifyAuthToken: process.env.NETLIFY_AUTH_TOKEN || "",
  aiPrimaryUrl: process.env.AI_PRIMARY_URL || "http://localhost:8000",
  aiBackupUrl: process.env.AI_BACKUP_URL || "http://localhost:8001",
  aiHealthCacheMs: Number(process.env.AI_HEALTH_CACHE_MS || 5000)
};

module.exports = config;

