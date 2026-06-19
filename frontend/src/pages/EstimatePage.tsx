// Страница AI-оценки: ТЗ + шаблон → готовая смета (разбивка, итоги, markdown).

import { useRef, useState } from 'react';
import { ApiError } from '../api/client';
import type { EstimateRequest } from '../api/types';
import { useCreateEstimate, useTemplates } from '../estimation/useEstimation';
import { exportToPdf, exportToPng } from '../export/exportDashboard';

function downloadMarkdown(text: string, filename: string): void {
  const blob = new Blob([text], { type: 'text/markdown;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

export function EstimatePage() {
  const templates = useTemplates();
  const estimate = useCreateEstimate();
  const resultRef = useRef<HTMLDivElement>(null);
  const [busy, setBusy] = useState(false);

  const [requirement, setRequirement] = useState('');
  const [title, setTitle] = useState('');
  const [templateId, setTemplateId] = useState<number | ''>('');
  const [topK, setTopK] = useState(5);
  const [currency, setCurrency] = useState('RUB');
  const [buffer, setBuffer] = useState(0.25);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const body: EstimateRequest = {
      requirement_text: requirement.trim(),
      title: title.trim() || null,
      template_id: templateId === '' ? null : templateId,
      top_k: topK,
      currency,
      buffer,
    };
    estimate.mutate(body);
  };

  const withBusy = async (fn: () => Promise<void>) => {
    setBusy(true);
    try {
      await fn();
    } finally {
      setBusy(false);
    }
  };

  const onExportPng = () => {
    if (resultRef.current) void withBusy(() => exportToPng(resultRef.current!, 'estimate.png'));
  };
  const onExportPdf = () => {
    if (resultRef.current) void withBusy(() => exportToPdf(resultRef.current!, 'estimate.pdf'));
  };

  const result = estimate.data;

  return (
    <section>
      <div className="dashboard-toolbar">
        <h1>AI-оценка проекта</h1>
        {result && (
          <div className="toolbar-actions">
            <button disabled={busy} onClick={onExportPng}>
              PNG
            </button>
            <button disabled={busy} onClick={onExportPdf}>
              PDF
            </button>
            <button onClick={() => downloadMarkdown(result.markdown, 'estimate.md')}>MD</button>
          </div>
        )}
      </div>

      <div className="estimate-layout">
        <form className="estimate-form" onSubmit={submit}>
          <label>
            Требование (ТЗ)
            <textarea
              rows={12}
              value={requirement}
              onChange={(e) => setRequirement(e.target.value)}
              placeholder="Опишите задачу или требования для оценки…"
              required
            />
          </label>
          <label>
            Название
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Напр. CRM-модуль"
            />
          </label>
          <label>
            Шаблон сметы
            <select
              value={templateId}
              onChange={(e) => setTemplateId(e.target.value === '' ? '' : Number(e.target.value))}
            >
              <option value="">По умолчанию</option>
              {templates.data?.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name}
                </option>
              ))}
            </select>
          </label>

          <details className="estimate-advanced">
            <summary>Параметры</summary>
            <label className="inline-control">
              Похожих примеров (top-K)
              <input
                type="number"
                min={0}
                max={20}
                value={topK}
                onChange={(e) => setTopK(Number(e.target.value))}
              />
            </label>
            <label className="inline-control">
              Валюта
              <input value={currency} onChange={(e) => setCurrency(e.target.value)} />
            </label>
            <label className="inline-control">
              Буфер (доля)
              <input
                type="number"
                step={0.05}
                min={0}
                max={2}
                value={buffer}
                onChange={(e) => setBuffer(Number(e.target.value))}
              />
            </label>
          </details>

          <button type="submit" disabled={estimate.isPending || !requirement.trim()}>
            {estimate.isPending ? 'Модель считает…' : 'Оценить'}
          </button>
          {estimate.isError && (
            <p className="error">
              {estimate.error instanceof ApiError ? estimate.error.message : 'Не удалось оценить'}
            </p>
          )}
        </form>

        <div className="estimate-output">
          {!result && !estimate.isPending && (
            <p className="muted">Заполните ТЗ и нажмите «Оценить» — смета появится здесь.</p>
          )}
          {result && (
            <div className="estimate-result" ref={resultRef}>
              <h2>{title.trim() || 'Смета'}</h2>
              {result.summary && <p>{result.summary}</p>}

              <div className="kpi-row">
                <div className="kpi">
                  <span className="kpi-value">{result.totals.likely_hours} ч</span>
                  <span className="kpi-label">
                    {result.totals.optimistic_hours}–{result.totals.pessimistic_hours} ч
                  </span>
                </div>
                <div className="kpi">
                  <span className="kpi-value">
                    {result.totals.total_cost} {result.totals.currency}
                  </span>
                  <span className="kpi-label">
                    {result.totals.optimistic_cost}–{result.totals.pessimistic_cost}{' '}
                    {result.totals.currency}
                  </span>
                </div>
              </div>

              <table className="estimate-table">
                <thead>
                  <tr>
                    <th>Задача</th>
                    <th>Роль</th>
                    <th>Часы</th>
                  </tr>
                </thead>
                <tbody>
                  {result.line_items.map((li, i) => (
                    <tr key={`${i}-${li.task}`}>
                      <td>{li.task}</td>
                      <td>{li.role}</td>
                      <td>{li.hours}</td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {result.totals.by_role.length > 0 && (
                <table className="estimate-table">
                  <thead>
                    <tr>
                      <th>Роль</th>
                      <th>Часы</th>
                      <th>Ставка</th>
                      <th>Стоимость</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.totals.by_role.map((r) => (
                      <tr key={r.role}>
                        <td>{r.role}</td>
                        <td>{r.hours}</td>
                        <td>{r.rate}</td>
                        <td>{r.cost}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}

              {result.assumptions.length > 0 && (
                <>
                  <h3>Допущения</h3>
                  <ul>
                    {result.assumptions.map((a, i) => (
                      <li key={i}>{a}</li>
                    ))}
                  </ul>
                </>
              )}
              {result.risks.length > 0 && (
                <>
                  <h3>Риски</h3>
                  <ul>
                    {result.risks.map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                </>
              )}

              {result.used_examples.length > 0 && (
                <p className="muted">
                  Использованы примеры: {result.used_examples.map((e) => e.title).join(', ')}
                </p>
              )}

              <details>
                <summary>Markdown</summary>
                <pre className="estimate-markdown">{result.markdown}</pre>
              </details>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
