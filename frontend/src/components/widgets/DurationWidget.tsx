// Lead/Cycle time: KPI + линейный график перцентилей (p50/p85/p95).

import type { UseQueryResult } from '@tanstack/react-query';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { DurationStats } from '../../api/types';
import { Widget } from '../Widget';
import { COLORS, Kpi, fmtNumber } from './shared';

export function DurationWidget({
  title,
  query,
  span = 1,
}: {
  title: string;
  query: UseQueryResult<DurationStats>;
  span?: number;
}) {
  return (
    <Widget title={title} query={query} span={span} isEmpty={(d) => d.count === 0}>
      {(d) => {
        const data = [
          { name: 'p50', days: d.p50 ?? 0 },
          { name: 'p85', days: d.p85 ?? 0 },
          { name: 'p95', days: d.p95 ?? 0 },
        ];
        return (
          <>
            <div className="kpi-row">
              <Kpi label="Задач" value={d.count} />
              <Kpi label="Среднее, дн." value={fmtNumber(d.mean)} />
              <Kpi label="p50, дн." value={fmtNumber(d.p50)} />
            </div>
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: -16 }}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="days"
                  name="дни"
                  stroke={COLORS.primary}
                  strokeWidth={2}
                />
              </LineChart>
            </ResponsiveContainer>
          </>
        );
      }}
    </Widget>
  );
}
