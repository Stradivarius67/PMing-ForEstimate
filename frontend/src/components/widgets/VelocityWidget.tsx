// Velocity по спринтам: столбчатый график завершённых story points.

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
import { useVelocity } from '../../hooks/useMetrics';
import { Widget } from '../Widget';
import { COLORS } from './shared';

export function VelocityWidget({ span = 2 }: { span?: number }) {
  const query = useVelocity();
  return (
    <Widget title="Velocity по спринтам" query={query} span={span} isEmpty={(d) => d.length === 0}>
      {(data) => (
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: -16 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="sprint_name" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Bar dataKey="completed_points" name="Story points" fill={COLORS.primary} />
            <Bar dataKey="completed_count" name="Задач" fill={COLORS.muted} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </Widget>
  );
}
