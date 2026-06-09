// SLA compliance: KPI доли соответствия + столбцы «в срок / нарушено».
// Параметры (порог, учёт открытых) задаются в конфигурации виджета.

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useSla } from '../../hooks/useMetrics';
import { Widget } from '../Widget';
import { COLORS, Kpi, fmtPercent } from './shared';

export function SlaWidget({
  params = {},
  span = 1,
}: {
  params?: Record<string, unknown>;
  span?: number;
}) {
  const targetDays = typeof params.target_days === 'number' ? params.target_days : 5;
  const includeOpen = params.include_open === true;
  const query = useSla(targetDays, includeOpen);

  return (
    <Widget
      title={`SLA (${targetDays} дн.)`}
      query={query}
      span={span}
      isEmpty={(d) => d.total === 0}
    >
      {(d) => {
        const data = [
          { name: 'В срок', count: d.within },
          { name: 'Нарушено', count: d.breached },
        ];
        return (
          <>
            <div className="kpi-row">
              <Kpi label="Соответствие" value={fmtPercent(d.compliance_rate)} />
              <Kpi label="Всего" value={d.total} />
            </div>
            <ResponsiveContainer width="100%" height={180}>
              <BarChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: -16 }}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" name="Задач" fill={COLORS.primary} />
              </BarChart>
            </ResponsiveContainer>
          </>
        );
      }}
    </Widget>
  );
}
