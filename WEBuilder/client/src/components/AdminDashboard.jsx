import { BuilderWorkspace } from "./BuilderWorkspace";

export function AdminDashboard({ user }) {
  return <BuilderWorkspace user={user} adminMode />;
}

