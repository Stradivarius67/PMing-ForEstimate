// Planned vs Actual: сгруппированные столбцы план/факт story points по спринтам.

import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { usePlannedVsActual } from '../../hooks/useMetrics';
import { Widget } from '../Widget';
import { COLORS } from './shared';

export function PlannedVsActualWidget({ span = 2 }: { span?: number }) {
  const query = usePlannedVsActual();
  return (
    <Widget title="Planned vs Actual" query={query} span={span} isEmpty={(d) => d.length === 0}>
      {(data) => (
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: -16 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="sprint_name" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Bar dataKey="planned_points" name="План" fill={COLORS.muted} />
            <Bar dataKey="completed_points" name="Факт" fill={COLORS.accent} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </Widget>
  );
}
