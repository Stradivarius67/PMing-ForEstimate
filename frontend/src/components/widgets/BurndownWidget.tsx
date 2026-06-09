// Burndown спринта: линии «остаток» и «идеал» по дням. Спринт задаётся вручную.

import { useState } from 'react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useBurndown } from '../../hooks/useMetrics';
import { Widget } from '../Widget';
import { COLORS } from './shared';

export function BurndownWidget() {
  const [sprintId, setSprintId] = useState<number | undefined>(undefined);
  const query = useBurndown(sprintId, true);

  const controls = (
    <label className="inline-control">
      Sprint ID
      <input
        type="number"
        min={1}
        value={sprintId ?? ''}
        placeholder="id"
        onChange={(e) => setSprintId(e.target.value === '' ? undefined : Number(e.target.value))}
      />
    </label>
  );

  return (
    <Widget
      title="Burndown спринта"
      query={query}
      span={2}
      controls={controls}
      isEmpty={(d) => d.length === 0}
    >
      {(data) => (
        <ResponsiveContainer width="100%" height={220}>
          <LineChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: -16 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="day" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Line
              type="monotone"
              dataKey="remaining"
              name="Остаток"
              stroke={COLORS.primary}
              strokeWidth={2}
            />
            <Line
              type="monotone"
              dataKey="ideal"
              name="Идеал"
              stroke={COLORS.muted}
              strokeDasharray="5 5"
            />
          </LineChart>
        </ResponsiveContainer>
      )}
    </Widget>
  );
}
