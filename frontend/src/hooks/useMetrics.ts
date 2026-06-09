// React Query хуки для метрик. Ключ запроса включает фильтры, поэтому при
// изменении фильтров данные автоматически перезапрашиваются.

import { useQuery } from '@tanstack/react-query';
import { api } from '../api/client';
import { useFilters } from '../filters/FiltersContext';
import type { Filters } from '../api/types';

function keyBase(filters: Filters) {
  return [
    filters.projectId,
    filters.teamId ?? null,
    filters.sprintId ?? null,
    filters.dateFrom ?? null,
    filters.dateTo ?? null,
  ];
}

export function useLeadTime() {
  const { filters } = useFilters();
  return useQuery({
    queryKey: ['lead-time', ...keyBase(filters)],
    queryFn: () => api.leadTime(filters),
  });
}

export function useCycleTime() {
  const { filters } = useFilters();
  return useQuery({
    queryKey: ['cycle-time', ...keyBase(filters)],
    queryFn: () => api.cycleTime(filters),
  });
}

export function useVelocity() {
  const { filters } = useFilters();
  return useQuery({
    queryKey: ['velocity', ...keyBase(filters)],
    queryFn: () => api.velocity(filters),
  });
}

export function usePlannedVsActual() {
  const { filters } = useFilters();
  return useQuery({
    queryKey: ['planned-vs-actual', ...keyBase(filters)],
    queryFn: () => api.plannedVsActual(filters),
  });
}

export function useDefectRate() {
  const { filters } = useFilters();
  return useQuery({
    queryKey: ['defect-rate', ...keyBase(filters)],
    queryFn: () => api.defectRate(filters),
  });
}

export function useTeamLoad() {
  const { filters } = useFilters();
  return useQuery({
    queryKey: ['team-load', ...keyBase(filters)],
    queryFn: () => api.teamLoad(filters),
  });
}

export function useSla(targetDays: number, includeOpen: boolean) {
  const { filters } = useFilters();
  return useQuery({
    queryKey: ['sla', targetDays, includeOpen, ...keyBase(filters)],
    queryFn: () => api.sla(filters, targetDays, includeOpen),
  });
}

export function useBurndown(sprintId: number | undefined, usePoints: boolean) {
  return useQuery({
    queryKey: ['burndown', sprintId ?? null, usePoints],
    queryFn: () => api.burndown(sprintId as number, usePoints),
    enabled: sprintId != null,
  });
}
