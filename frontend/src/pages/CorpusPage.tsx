// Управление корпусом оценок (примеры) и MD-шаблонами сметы.

import { useState } from 'react';
import { ApiError } from '../api/client';
import {
  useAddExample,
  useCreateTemplate,
  useExamples,
  useTemplates,
} from '../estimation/useEstimation';

export function CorpusPage() {
  const examples = useExamples();
  const templates = useTemplates();
  const addExample = useAddExample();
  const createTemplate = useCreateTemplate();

  const [exTitle, setExTitle] = useState('');
  const [exRequirement, setExRequirement] = useState('');
  const [exContent, setExContent] = useState('');

  const [tplName, setTplName] = useState('');
  const [tplBody, setTplBody] = useState('');
  const [tplDefault, setTplDefault] = useState(false);

  const submitExample = (e: React.FormEvent) => {
    e.preventDefault();
    addExample.mutate(
      {
        title: exTitle.trim(),
        requirement_text: exRequirement.trim(),
        content: exContent.trim(),
      },
      {
        onSuccess: () => {
          setExTitle('');
          setExRequirement('');
          setExContent('');
        },
      },
    );
  };

  const submitTemplate = (e: React.FormEvent) => {
    e.preventDefault();
    createTemplate.mutate(
      { name: tplName.trim(), body: tplBody, is_default: tplDefault },
      {
        onSuccess: () => {
          setTplName('');
          setTplBody('');
          setTplDefault(false);
        },
      },
    );
  };

  return (
    <section className="corpus-page">
      <h1>Корпус оценок</h1>
      <p className="muted">
        Загружайте прошлые сметы — они подбираются по смыслу под новое ТЗ. Шаблоны задают вид
        итоговой сметы.
      </p>

      <div className="corpus-grid">
        <div className="corpus-col">
          <h2>Примеры ({examples.data?.length ?? 0})</h2>
          {examples.isError && <p className="error">Не удалось загрузить примеры.</p>}
          <ul className="corpus-list">
            {examples.data?.map((ex) => (
              <li key={ex.id} className="corpus-item">
                {ex.title}
              </li>
            ))}
          </ul>
          {examples.data && examples.data.length === 0 && (
            <p className="muted">Корпус пуст — добавьте первый пример.</p>
          )}

          <form className="corpus-form" onSubmit={submitExample}>
            <h3>Новый пример</h3>
            <input
              placeholder="Название"
              value={exTitle}
              onChange={(e) => setExTitle(e.target.value)}
              required
            />
            <textarea
              rows={4}
              placeholder="Требование (ТЗ)"
              value={exRequirement}
              onChange={(e) => setExRequirement(e.target.value)}
              required
            />
            <textarea
              rows={6}
              placeholder="Смета (markdown): задачи, роли, часы"
              value={exContent}
              onChange={(e) => setExContent(e.target.value)}
              required
            />
            <button
              type="submit"
              disabled={
                addExample.isPending ||
                !exTitle.trim() ||
                !exRequirement.trim() ||
                !exContent.trim()
              }
            >
              {addExample.isPending ? 'Сохранение…' : 'Добавить в корпус'}
            </button>
            {addExample.isError && (
              <p className="error">
                {addExample.error instanceof ApiError
                  ? addExample.error.message
                  : 'Ошибка сохранения'}
              </p>
            )}
          </form>
        </div>

        <div className="corpus-col">
          <h2>Шаблоны ({templates.data?.length ?? 0})</h2>
          {templates.isError && <p className="error">Не удалось загрузить шаблоны.</p>}
          <ul className="corpus-list">
            {templates.data?.map((t) => (
              <li key={t.id} className="corpus-item">
                {t.name}
                {t.is_default && <span className="muted"> · по умолчанию</span>}
              </li>
            ))}
          </ul>

          <form className="corpus-form" onSubmit={submitTemplate}>
            <h3>Новый шаблон</h3>
            <input
              placeholder="Название"
              value={tplName}
              onChange={(e) => setTplName(e.target.value)}
              required
            />
            <textarea
              rows={10}
              placeholder="MD-шаблон: {{title}}, {{breakdown_table}}, {{total_cost}}…"
              value={tplBody}
              onChange={(e) => setTplBody(e.target.value)}
              required
            />
            <label className="inline-control">
              <input
                type="checkbox"
                checked={tplDefault}
                onChange={(e) => setTplDefault(e.target.checked)}
              />
              По умолчанию
            </label>
            <button
              type="submit"
              disabled={createTemplate.isPending || !tplName.trim() || !tplBody.trim()}
            >
              {createTemplate.isPending ? 'Сохранение…' : 'Сохранить шаблон'}
            </button>
            {createTemplate.isError && (
              <p className="error">
                {createTemplate.error instanceof ApiError
                  ? createTemplate.error.message
                  : 'Ошибка сохранения'}
              </p>
            )}
          </form>
        </div>
      </div>
    </section>
  );
}
