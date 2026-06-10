// Экран настроек: профиль пользователя, текущий проект, выход.

import { useNavigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';
import { useFilters } from '../filters/FiltersContext';

export function SettingsPage() {
  const { user, logout } = useAuth();
  const { filters } = useFilters();
  const navigate = useNavigate();

  const onLogout = () => {
    logout();
    navigate('/login', { replace: true });
  };

  return (
    <section className="settings-page">
      <h1>Настройки</h1>

      <div className="card">
        <h2>Профиль</h2>
        <p>
          Email: <strong>{user?.email ?? '—'}</strong>
        </p>
        {user?.full_name && (
          <p>
            Имя: <strong>{user.full_name}</strong>
          </p>
        )}
      </div>

      <div className="card">
        <h2>Текущий проект</h2>
        <p>
          ID проекта: <strong>{filters.projectId}</strong>
        </p>
        <button onClick={() => navigate('/projects')}>Сменить проект</button>
      </div>

      <div className="card">
        <h2>Сессия</h2>
        <button className="danger" onClick={onLogout}>
          Выйти
        </button>
      </div>
    </section>
  );
}
