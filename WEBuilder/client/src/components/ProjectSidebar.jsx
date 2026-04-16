import { useState } from "react";

export function ProjectSidebar({ projects, selectedProjectId, onSelect, onCreate, user, isAdmin }) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");

  return (
    <aside className="project-sidebar">
      <div className="sidebar-card">
        <p className="eyebrow">{isAdmin ? "ADMIN CONTROL" : "WORKSPACE"}</p>
        <h2>{user?.name || "Builder"}</h2>
        <p>{user?.email}</p>
      </div>
      <div className="sidebar-card">
        <h3>Projects</h3>
        <div className="project-list">
          {projects.map((project) => (
            <button
              key={project.id}
              className={`project-item ${selectedProjectId === project.id ? "is-selected" : ""}`}
              onClick={() => onSelect(project.id)}
            >
              <strong>{project.name}</strong>
              <span>{project.live_version || "Draft only"}</span>
            </button>
          ))}
          {projects.length === 0 && <p className="muted-copy">Create your first project to start generating.</p>}
        </div>
      </div>
      <div className="sidebar-card">
        <h3>New Project</h3>
        <input
          className="text-input"
          placeholder="Project name"
          value={name}
          onChange={(event) => setName(event.target.value)}
        />
        <textarea
          className="text-area compact"
          placeholder="Short description"
          value={description}
          onChange={(event) => setDescription(event.target.value)}
        />
        <button
          className="action-button small"
          onClick={() => {
            if (!name.trim()) {
              return;
            }
            onCreate({ name, description });
            setName("");
            setDescription("");
          }}
        >
          Create Project
        </button>
      </div>
    </aside>
  );
}

