// Пресеты дашбордов (CRUD через backend) и каталог виджетов.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';
import type { DashboardConfig } from '../api/types';

export function useWidgetCatalog() {
  return useQuery({
    queryKey: ['widget-catalog'],
    queryFn: () => api.widgetCatalog(),
    staleTime: Infinity,
  });
}

export function usePresets() {
  const qc = useQueryClient();

  const list = useQuery({ queryKey: ['dashboards'], queryFn: () => api.listDashboards() });

  const save = useMutation({
    mutationFn: (input: { name: string; config: DashboardConfig; projectId?: number }) =>
      api.createDashboard({
        name: input.name,
        project_id: input.projectId ?? null,
        config: input.config,
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dashboards'] }),
  });

  const remove = useMutation({
    mutationFn: (id: number) => api.deleteDashboard(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dashboards'] }),
  });

  return { list, save, remove };
}
