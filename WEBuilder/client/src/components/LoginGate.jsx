export function LoginGate() {
  return (
    <div className="auth-shell">
      <div className="auth-panel">
        <p className="eyebrow">SELF-HOSTED AI WEBSITE BUILDER</p>
        <h1>WEBuilder ships local AI generation, live preview, and versioned publishing.</h1>
        <p className="lede">
          Sign in with Google to open your isolated project workspace, stream code generation token by token,
          and publish versioned releases without external AI APIs.
        </p>
        <a className="action-button" href="/api/auth/google">
          Continue with Google
        </a>
      </div>
    </div>
  );
}

