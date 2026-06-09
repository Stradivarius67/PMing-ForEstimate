// Панель глобальных фильтров: проект, команда, период.

import { useFilters } from '../filters/FiltersContext';

function toNumberOrUndefined(value: string): number | undefined {
  const trimmed = value.trim();
  return trimmed === '' ? undefined : Number(trimmed);
}

export function FilterBar() {
  const { filters, setFilters } = useFilters();

  return (
    <div className="filter-bar">
      <label>
        Проект (ID)
        <input
          type="number"
          min={1}
          value={filters.projectId}
          onChange={(e) => setFilters({ projectId: Number(e.target.value) || 1 })}
        />
      </label>

      <label>
        Команда (ID)
        <input
          type="number"
          min={1}
          value={filters.teamId ?? ''}
          placeholder="все"
          onChange={(e) => setFilters({ teamId: toNumberOrUndefined(e.target.value) })}
        />
      </label>

      <label>
        Период с
        <input
          type="date"
          value={filters.dateFrom ?? ''}
          onChange={(e) => setFilters({ dateFrom: e.target.value || undefined })}
        />
      </label>

      <label>
        по
        <input
          type="date"
          value={filters.dateTo ?? ''}
          onChange={(e) => setFilters({ dateTo: e.target.value || undefined })}
        />
      </label>
    </div>
  );
}
