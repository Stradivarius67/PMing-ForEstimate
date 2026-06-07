import { useEffect, useState } from 'react';

interface HealthResponse {
  status: string;
  version: string;
}

export function DashboardPage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch('/api/health')
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json() as Promise<HealthResponse>;
      })
      .then(setHealth)
      .catch((e: unknown) => setError(e instanceof Error ? e.message : 'Неизвестная ошибка'));
  }, []);

  return (
    <section>
      <h1>Дашборд</h1>
      <p>Здесь появятся продуктовые и проектные метрики.</p>

      <div className="card">
        <h2>Состояние API</h2>
        {health && (
          <p>
            Статус: <strong>{health.status}</strong> (версия {health.version})
          </p>
        )}
        {error && <p className="error">Не удалось получить статус API: {error}</p>}
        {!health && !error && <p>Загрузка…</p>}
      </div>
    </section>
  );
}
