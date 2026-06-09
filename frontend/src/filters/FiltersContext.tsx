// Глобальные фильтры дашборда (проект, команда, период) через React context.

import { createContext, useContext, useMemo, useState, type ReactNode } from 'react';
import type { Filters } from '../api/types';

interface FiltersContextValue {
  filters: Filters;
  setFilters: (patch: Partial<Filters>) => void;
}

const FiltersContext = createContext<FiltersContextValue | null>(null);

const DEFAULT_FILTERS: Filters = { projectId: 1 };

export function FiltersProvider({ children }: { children: ReactNode }) {
  const [filters, setFiltersState] = useState<Filters>(DEFAULT_FILTERS);

  const value = useMemo<FiltersContextValue>(
    () => ({
      filters,
      setFilters: (patch) => setFiltersState((prev) => ({ ...prev, ...patch })),
    }),
    [filters],
  );

  return <FiltersContext.Provider value={value}>{children}</FiltersContext.Provider>;
}

export function useFilters(): FiltersContextValue {
  const ctx = useContext(FiltersContext);
  if (!ctx) {
    throw new Error('useFilters должен использоваться внутри <FiltersProvider>');
  }
  return ctx;
}
