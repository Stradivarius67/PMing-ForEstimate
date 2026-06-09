// Дашборд-генератор: фильтры, конструктор виджетов, экспорт и сетка,
// отрисованная из конфигурации.

import { useRef, useState } from 'react';
import { FilterBar } from '../components/FilterBar';
import { BuilderPanel } from '../builder/BuilderPanel';
import { useDashboardConfig } from '../builder/useDashboardConfig';
import { exportMetricsToCsv, exportToPdf, exportToPng } from '../export/exportDashboard';
import { useFilters } from '../filters/FiltersContext';
import { WIDGET_REGISTRY } from '../widgets/registry';

export function DashboardPage() {
  const { filters } = useFilters();
  const builder = useDashboardConfig();
  const [showBuilder, setShowBuilder] = useState(false);
  const [busy, setBusy] = useState(false);
  const gridRef = useRef<HTMLDivElement>(null);

  const withBusy = async (fn: () => Promise<void>) => {
    setBusy(true);
    try {
      await fn();
    } finally {
      setBusy(false);
    }
  };

  return (
    <section>
      <div className="dashboard-toolbar">
        <h1>Дашборд метрик</h1>
        <div className="toolbar-actions">
          <button onClick={() => setShowBuilder((v) => !v)}>
            {showBuilder ? 'Скрыть конструктор' : 'Конструктор'}
          </button>
          <button
            disabled={busy}
            onClick={() => gridRef.current && withBusy(() => exportToPng(gridRef.current!))}
          >
            PNG
          </button>
          <button
            disabled={busy}
            onClick={() => gridRef.current && withBusy(() => exportToPdf(gridRef.current!))}
          >
            PDF
          </button>
          <button disabled={busy} onClick={() => withBusy(() => exportMetricsToCsv(filters))}>
            CSV
          </button>
        </div>
      </div>

      <FilterBar />

      <div className={showBuilder ? 'dashboard-layout with-builder' : 'dashboard-layout'}>
        {showBuilder && (
          <BuilderPanel
            config={builder.config}
            addWidget={builder.addWidget}
            removeWidget={builder.removeWidget}
            moveWidget={builder.moveWidget}
            updateParams={builder.updateParams}
            replaceConfig={builder.replaceConfig}
          />
        )}

        <div className="widget-grid" ref={gridRef}>
          {builder.config.widgets.map((spec) => {
            const entry = WIDGET_REGISTRY[spec.type];
            if (!entry) return null;
            const { Component } = entry;
            return <Component key={spec.id} params={spec.params} span={entry.defaultSpan} />;
          })}
        </div>
      </div>
    </section>
  );
}
