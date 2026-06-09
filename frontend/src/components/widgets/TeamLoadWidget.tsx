// Загрузка команды: WIP на человека и индивидуальная capacity.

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
import { useTeamLoad } from '../../hooks/useMetrics';
import { Widget } from '../Widget';
import { COLORS } from './shared';

export function TeamLoadWidget({ span = 2 }: { span?: number }) {
  const query = useTeamLoad();
  return (
    <Widget title="Загрузка команды" query={query} span={span} isEmpty={(d) => d.length === 0}>
      {(data) => (
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: -16 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="name" />
            <YAxis allowDecimals={false} />
            <Tooltip />
            <Legend />
            <Bar dataKey="wip" name="WIP" fill={COLORS.warn} />
            <Bar dataKey="assigned_count" name="Назначено" fill={COLORS.primary} />
            <Bar dataKey="capacity" name="Capacity" fill={COLORS.muted} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </Widget>
  );
}
