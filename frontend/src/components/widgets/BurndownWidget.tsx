// Burndown спринта: линии «остаток» и «идеал» по дням.
// Спринт и режим (story points / задачи) задаются в конфигурации виджета.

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

export function BurndownWidget({
  params = {},
  span = 2,
}: {
  params?: Record<string, unknown>;
  span?: number;
}) {
  const sprintId = typeof params.sprint_id === 'number' ? params.sprint_id : undefined;
  const usePoints = params.use_points !== false;
  const query = useBurndown(sprintId, usePoints);

  const title = sprintId == null ? 'Burndown (задайте Sprint ID)' : `Burndown · спринт ${sprintId}`;

  return (
    <Widget title={title} query={query} span={span} isEmpty={(d) => d.length === 0}>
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
