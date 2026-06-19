// React Query-хуки AI-оценки: корпус, шаблоны, генерация сметы.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';
import type { EstimateExampleIn, EstimateRequest, EstimateTemplateIn } from '../api/types';

export function useTemplates() {
  return useQuery({ queryKey: ['estimation', 'templates'], queryFn: () => api.listTemplates() });
}

export function useExamples() {
  return useQuery({ queryKey: ['estimation', 'examples'], queryFn: () => api.listExamples() });
}

export function useCreateEstimate() {
  return useMutation({ mutationFn: (body: EstimateRequest) => api.createEstimate(body) });
}

export function useAddExample() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: EstimateExampleIn) => api.addExample(body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['estimation', 'examples'] }),
  });
}

export function useCreateTemplate() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: EstimateTemplateIn) => api.createTemplate(body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['estimation', 'templates'] }),
  });
}
