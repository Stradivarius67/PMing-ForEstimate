// Экран выбора проекта: список доступных проектов + создание нового.

import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { api, ApiError } from '../api/client';
import { useFilters } from '../filters/FiltersContext';

export function ProjectsPage() {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { setFilters } = useFilters();

  const projects = useQuery({ queryKey: ['projects'], queryFn: () => api.listProjects() });
  const [key, setKey] = useState('');
  const [name, setName] = useState('');

  const create = useMutation({
    mutationFn: () => api.createProject(key.trim(), name.trim()),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['projects'] });
      setKey('');
      setName('');
    },
  });

  const selectProject = (id: number) => {
    setFilters({ projectId: id });
    navigate('/dashboard');
  };

  return (
    <section className="projects-page">
      <h1>Проекты</h1>

      {projects.isLoading && <p className="muted">Загрузка…</p>}
      {projects.isError && <p className="error">Не удалось загрузить проекты.</p>}
      {projects.data && projects.data.length === 0 && (
        <p className="muted">Пока нет проектов — создайте первый ниже.</p>
      )}

      <ul className="projects-list">
        {projects.data?.map((p) => (
          <li key={p.id} className="project-item" onClick={() => selectProject(p.id)}>
            <div>
              <strong>{p.name}</strong>
              <span className="muted"> · {p.key}</span>
            </div>
            <span className="project-role">{p.role ?? ''}</span>
          </li>
        ))}
      </ul>

      <form
        className="project-create"
        onSubmit={(e) => {
          e.preventDefault();
          create.mutate();
        }}
      >
        <h3>Новый проект</h3>
        <input
          placeholder="Ключ (например, PM)"
          value={key}
          onChange={(e) => setKey(e.target.value)}
          required
        />
        <input
          placeholder="Название"
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
        />
        <button type="submit" disabled={create.isPending || !key.trim() || !name.trim()}>
          Создать
        </button>
        {create.isError && (
          <p className="error">
            {create.error instanceof ApiError ? create.error.message : 'Ошибка создания'}
          </p>
        )}
      </form>
    </section>
  );
}
