// Defect rate: KPI доли дефектов + соотношение дефекты/прочее.

import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts';
import { useDefectRate } from '../../hooks/useMetrics';
import { Widget } from '../Widget';
import { COLORS, Kpi, fmtPercent } from './shared';

export function DefectRateWidget({ span = 1 }: { span?: number }) {
  const query = useDefectRate();
  return (
    <Widget title="Defect rate" query={query} span={span} isEmpty={(d) => d.total === 0}>
      {(d) => {
        const data = [
          { name: 'Дефекты', value: d.defects },
          { name: 'Прочее', value: Math.max(d.total - d.defects, 0) },
        ];
        return (
          <>
            <div className="kpi-row">
              <Kpi label="Доля дефектов" value={fmtPercent(d.rate, 1)} />
              <Kpi label="Дефектов" value={d.defects} />
              <Kpi label="Всего" value={d.total} />
            </div>
            <ResponsiveContainer width="100%" height={180}>
              <PieChart>
                <Pie data={data} dataKey="value" nameKey="name" innerRadius={40} outerRadius={70}>
                  <Cell fill={COLORS.danger} />
                  <Cell fill={COLORS.muted} />
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </>
        );
      }}
    </Widget>
  );
}
