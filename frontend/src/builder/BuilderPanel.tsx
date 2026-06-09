// Панель конструктора: добавление/удаление/перестановка виджетов, настройка
// параметров (включая пороги SLA) и работа с пресетами.

import { useState } from 'react';
import type { DashboardConfig, WidgetSpec } from '../api/types';
import { WIDGET_REGISTRY, WIDGET_TYPES } from '../widgets/registry';
import { usePresets, useWidgetCatalog } from './usePresets';

interface BuilderPanelProps {
  config: DashboardConfig;
  addWidget: (type: WidgetSpec['type']) => void;
  removeWidget: (id: string) => void;
  moveWidget: (id: string, direction: -1 | 1) => void;
  updateParams: (id: string, params: Record<string, unknown>) => void;
  replaceConfig: (config: DashboardConfig) => void;
}

function ParamEditor({
  spec,
  updateParams,
  paramSpecs,
}: {
  spec: WidgetSpec;
  updateParams: (id: string, params: Record<string, unknown>) => void;
  paramSpecs: { name: string; type: string; label: string; default: unknown }[];
}) {
  if (paramSpecs.length === 0) return null;
  return (
    <div className="param-editor">
      {paramSpecs.map((p) => {
        const current = spec.params[p.name];
        if (p.type === 'boolean') {
          const checked = current === undefined ? p.default === true : current === true;
          return (
            <label key={p.name} className="param-row">
              <input
                type="checkbox"
                checked={checked}
                onChange={(e) => updateParams(spec.id, { [p.name]: e.target.checked })}
              />
              {p.label}
            </label>
          );
        }
        const value = typeof current === 'number' ? current : '';
        return (
          <label key={p.name} className="param-row">
            {p.label}
            <input
              type="number"
              value={value}
              onChange={(e) =>
                updateParams(spec.id, {
                  [p.name]: e.target.value === '' ? null : Number(e.target.value),
                })
              }
            />
          </label>
        );
      })}
    </div>
  );
}

export function BuilderPanel({
  config,
  addWidget,
  removeWidget,
  moveWidget,
  updateParams,
  replaceConfig,
}: BuilderPanelProps) {
  const catalog = useWidgetCatalog();
  const { list, save, remove } = usePresets();
  const [presetName, setPresetName] = useState('');

  const paramsForType = (type: WidgetSpec['type']) =>
    catalog.data?.find((c) => c.type === type)?.params ?? [];

  return (
    <aside className="builder">
      <section className="builder-section">
        <h3>Добавить виджет</h3>
        <div className="builder-add">
          {WIDGET_TYPES.map((type) => (
            <button key={type} onClick={() => addWidget(type)}>
              + {WIDGET_REGISTRY[type].label}
            </button>
          ))}
        </div>
      </section>

      <section className="builder-section">
        <h3>Виджеты ({config.widgets.length})</h3>
        {config.widgets.length === 0 && <p className="muted">Виджетов нет — добавьте сверху.</p>}
        <ul className="builder-list">
          {config.widgets.map((spec, index) => (
            <li key={spec.id} className="builder-item">
              <div className="builder-item-head">
                <span>{WIDGET_REGISTRY[spec.type]?.label ?? spec.type}</span>
                <div className="builder-item-actions">
                  <button
                    onClick={() => moveWidget(spec.id, -1)}
                    disabled={index === 0}
                    title="Вверх"
                  >
                    ↑
                  </button>
                  <button
                    onClick={() => moveWidget(spec.id, 1)}
                    disabled={index === config.widgets.length - 1}
                    title="Вниз"
                  >
                    ↓
                  </button>
                  <button onClick={() => removeWidget(spec.id)} title="Удалить">
                    ✕
                  </button>
                </div>
              </div>
              <ParamEditor
                spec={spec}
                updateParams={updateParams}
                paramSpecs={paramsForType(spec.type)}
              />
            </li>
          ))}
        </ul>
      </section>

      <section className="builder-section">
        <h3>Пресеты</h3>
        <div className="preset-save">
          <input
            type="text"
            placeholder="Название пресета"
            value={presetName}
            onChange={(e) => setPresetName(e.target.value)}
          />
          <button
            disabled={!presetName.trim() || save.isPending}
            onClick={() =>
              save.mutate(
                { name: presetName.trim(), config },
                { onSuccess: () => setPresetName('') },
              )
            }
          >
            Сохранить
          </button>
        </div>
        {save.isError && <p className="error">Не удалось сохранить пресет.</p>}

        {list.isLoading && <p className="muted">Загрузка пресетов…</p>}
        {list.isError && <p className="error">Пресеты недоступны (нет связи с API).</p>}
        <ul className="preset-list">
          {list.data?.map((preset) => (
            <li key={preset.id} className="preset-item">
              <span>{preset.name}</span>
              <div>
                <button onClick={() => replaceConfig(preset.config)}>Загрузить</button>
                <button onClick={() => remove.mutate(preset.id)} title="Удалить">
                  ✕
                </button>
              </div>
            </li>
          ))}
        </ul>
      </section>
    </aside>
  );
}
