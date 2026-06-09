// Мелкие переиспользуемые элементы виджетов.

export function Kpi({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="kpi">
      <span className="kpi-value">{value}</span>
      <span className="kpi-label">{label}</span>
    </div>
  );
}

export function fmtNumber(value: number | null, digits = 1): string {
  return value == null ? '—' : value.toFixed(digits);
}

export function fmtPercent(rate: number | null, digits = 0): string {
  return rate == null ? '—' : `${(rate * 100).toFixed(digits)}%`;
}

// Палитра для графиков.
export const COLORS = {
  primary: '#2563eb',
  accent: '#16a34a',
  warn: '#d97706',
  danger: '#cf1124',
  muted: '#94a3b8',
};
