// Состояние конфигурации дашборда для конструктора: операции над виджетами
// + сохранение в localStorage между сессиями.

import { useCallback, useEffect, useState } from 'react';
import type { DashboardConfig, WidgetSpec, WidgetType } from '../api/types';
import { WIDGET_REGISTRY } from '../widgets/registry';

const STORAGE_KEY = 'pm-metrics:dashboard-config';

const DEFAULT_CONFIG: DashboardConfig = {
  widgets: [
    { id: 'lead', type: 'lead_time', params: {} },
    { id: 'cycle', type: 'cycle_time', params: {} },
    { id: 'velocity', type: 'velocity', params: {} },
    { id: 'sla', type: 'sla', params: { target_days: 5, include_open: false } },
  ],
};

function newId(): string {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) {
    return crypto.randomUUID();
  }
  return `w-${Date.now()}-${Math.floor(Math.random() * 1e6)}`;
}

function loadInitial(): DashboardConfig {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) return JSON.parse(raw) as DashboardConfig;
  } catch {
    // повреждённый storage — игнорируем
  }
  return DEFAULT_CONFIG;
}

export function useDashboardConfig() {
  const [config, setConfig] = useState<DashboardConfig>(loadInitial);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(config));
    } catch {
      // storage недоступен — не критично
    }
  }, [config]);

  const addWidget = useCallback((type: WidgetType) => {
    const spec: WidgetSpec = { id: newId(), type, params: {} };
    setConfig((prev) => ({ widgets: [...prev.widgets, spec] }));
  }, []);

  const removeWidget = useCallback((id: string) => {
    setConfig((prev) => ({ widgets: prev.widgets.filter((w) => w.id !== id) }));
  }, []);

  const moveWidget = useCallback((id: string, direction: -1 | 1) => {
    setConfig((prev) => {
      const widgets = [...prev.widgets];
      const index = widgets.findIndex((w) => w.id === id);
      const target = index + direction;
      if (index < 0 || target < 0 || target >= widgets.length) return prev;
      [widgets[index], widgets[target]] = [widgets[target], widgets[index]];
      return { widgets };
    });
  }, []);

  const updateParams = useCallback((id: string, params: Record<string, unknown>) => {
    setConfig((prev) => ({
      widgets: prev.widgets.map((w) =>
        w.id === id ? { ...w, params: { ...w.params, ...params } } : w,
      ),
    }));
  }, []);

  const replaceConfig = useCallback((next: DashboardConfig) => {
    // Гарантируем, что у каждого виджета есть id.
    const widgets = (next.widgets ?? [])
      .filter((w) => w.type in WIDGET_REGISTRY)
      .map((w) => ({ ...w, id: w.id || newId(), params: w.params ?? {} }));
    setConfig({ widgets });
  }, []);

  return { config, addWidget, removeWidget, moveWidget, updateParams, replaceConfig };
}
