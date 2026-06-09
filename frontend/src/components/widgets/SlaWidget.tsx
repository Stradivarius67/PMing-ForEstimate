// SLA compliance: KPI доли соответствия + столбцы «в срок / нарушено».
// Целевой порог настраивается контролом в шапке.

import { useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useSla } from '../../hooks/useMetrics';
import { Widget } from '../Widget';
import { COLORS, Kpi, fmtPercent } from './shared';

export function SlaWidget() {
  const [targetDays, setTargetDays] = useState(5);
  const query = useSla(targetDays, false);

  const controls = (
    <label className="inline-control">
      Порог, дн.
      <input
        type="number"
        min={1}
        value={targetDays}
        onChange={(e) => setTargetDays(Number(e.target.value) || 1)}
      />
    </label>
  );

  return (
    <Widget title="SLA compliance" query={query} controls={controls} isEmpty={(d) => d.total === 0}>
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
