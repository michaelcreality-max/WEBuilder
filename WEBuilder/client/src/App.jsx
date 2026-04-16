import { useEffect, useState } from "react";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { api, clearToken, getToken, setToken } from "./api";
import { LoginGate } from "./components/LoginGate";
import { BuilderWorkspace } from "./components/BuilderWorkspace";
import { AdminDashboard } from "./components/AdminDashboard";

function AuthCallback() {
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const token = params.get("token");
    if (token) {
      setToken(token);
    }
    navigate("/", { replace: true });
  }, [location.search, navigate]);

  return <div className="center-message">Signing you in…</div>;
}

function Layout({ user, onLogout }) {
  return (
    <>
      <header className="topbar">
        <div>
          <p className="eyebrow">WEBUILDER</p>
          <h1>Local AI builder</h1>
        </div>
        <div className="topbar-actions">
          <a className="ghost-button linkish" href="/">
            Builder
          </a>
          <a className="ghost-button linkish" href="/admin">
            Admin
          </a>
          <button className="ghost-button" onClick={onLogout}>
            Log out
          </button>
        </div>
      </header>
      <Routes>
        <Route path="/" element={<BuilderWorkspace user={user} />} />
        <Route path="/admin" element={user?.isAdmin ? <AdminDashboard user={user} /> : <Navigate to="/" replace />} />
      </Routes>
    </>
  );
}

export default function App() {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const token = getToken();
    if (!token) {
      setReady(true);
      return;
    }

    api
      .getMe()
      .then((response) => setUser(response.user))
      .catch(() => {
        clearToken();
        setUser(null);
      })
      .finally(() => setReady(true));
  }, []);

  if (!ready) {
    return <div className="center-message">Loading your workspace…</div>;
  }

  return (
    <Routes>
      <Route path="/auth/callback" element={<AuthCallback />} />
      <Route
        path="/*"
        element={
          user ? (
            <Layout
              user={user}
              onLogout={() => {
                clearToken();
                setUser(null);
              }}
            />
          ) : (
            <LoginGate />
          )
        }
      />
    </Routes>
  );
}

