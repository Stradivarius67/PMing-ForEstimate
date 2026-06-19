// HTTP-клиент API метрик. Базовый префикс /api проксируется на backend
// (Vite dev-server и nginx в проде).

import { clearToken, getToken } from '../auth/token';
import type {
  AuthToken,
  BurndownPoint,
  Dashboard,
  DashboardCreate,
  DefectRate,
  DurationStats,
  EstimateExampleIn,
  EstimateExampleOut,
  EstimateRequest,
  EstimateResponse,
  EstimateTemplate,
  EstimateTemplateIn,
  Filters,
  MemberLoad,
  PlannedVsActual,
  ProjectSummary,
  SlaResult,
  SprintVelocity,
  User,
  WidgetCatalogItem,
} from './types';

const BASE = '/api';

function authHeaders(): Record<string, string> {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

function buildQuery(
  filters: Filters,
  extra: Record<string, string | number | boolean> = {},
): string {
  const params = new URLSearchParams();
  params.set('project_id', String(filters.projectId));
  if (filters.teamId != null) params.set('team_id', String(filters.teamId));
  if (filters.sprintId != null) params.set('sprint_id', String(filters.sprintId));
  if (filters.dateFrom) params.set('date_from', filters.dateFrom);
  if (filters.dateTo) params.set('date_to', filters.dateTo);
  for (const [key, value] of Object.entries(extra)) {
    params.set(key, String(value));
  }
  return params.toString();
}

async function parseError(res: Response): Promise<never> {
  if (res.status === 401) clearToken();
  let detail = `HTTP ${res.status}`;
  try {
    const body = await res.json();
    if (body?.detail) detail = typeof body.detail === 'string' ? body.detail : detail;
  } catch {
    // тело не JSON — оставляем статус
  }
  throw new ApiError(res.status, detail);
}

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { headers: authHeaders() });
  if (!res.ok) return parseError(res);
  return (await res.json()) as T;
}

async function sendJson<T>(path: string, method: string, body?: unknown): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method,
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!res.ok) return parseError(res);
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  leadTime: (f: Filters) => getJson<DurationStats>(`/metrics/lead-time?${buildQuery(f)}`),
  cycleTime: (f: Filters) => getJson<DurationStats>(`/metrics/cycle-time?${buildQuery(f)}`),
  velocity: (f: Filters) => getJson<SprintVelocity[]>(`/metrics/velocity?${buildQuery(f)}`),
  plannedVsActual: (f: Filters) =>
    getJson<PlannedVsActual[]>(`/metrics/planned-vs-actual?${buildQuery(f)}`),
  defectRate: (f: Filters) => getJson<DefectRate>(`/metrics/defect-rate?${buildQuery(f)}`),
  teamLoad: (f: Filters) => getJson<MemberLoad[]>(`/metrics/team-load?${buildQuery(f)}`),
  sla: (f: Filters, targetDays: number, includeOpen: boolean) =>
    getJson<SlaResult>(
      `/metrics/sla?${buildQuery(f, { target_days: targetDays, include_open: includeOpen })}`,
    ),
  burndown: (sprintId: number, usePoints = true) =>
    getJson<BurndownPoint[]>(`/metrics/burndown?sprint_id=${sprintId}&use_points=${usePoints}`),

  // Аутентификация и проекты.
  register: (email: string, password: string, fullName?: string) =>
    sendJson<User>('/auth/register', 'POST', {
      email,
      password,
      full_name: fullName ?? null,
    }),
  login: (email: string, password: string) =>
    sendJson<AuthToken>('/auth/login', 'POST', { email, password }),
  me: () => getJson<User>('/auth/me'),
  listProjects: () => getJson<ProjectSummary[]>('/projects'),
  createProject: (key: string, name: string) =>
    sendJson<ProjectSummary>('/projects', 'POST', { key, name }),

  // Каталог виджетов и пресеты дашбордов.
  widgetCatalog: () => getJson<WidgetCatalogItem[]>('/dashboards/widget-catalog'),
  listDashboards: () => getJson<Dashboard[]>('/dashboards'),
  createDashboard: (payload: DashboardCreate) =>
    sendJson<Dashboard>('/dashboards', 'POST', payload),
  deleteDashboard: (id: number) => sendJson<void>(`/dashboards/${id}`, 'DELETE'),

  // AI-оценка проектов.
  listExamples: () => getJson<EstimateExampleOut[]>('/estimation/examples'),
  addExample: (body: EstimateExampleIn) =>
    sendJson<EstimateExampleOut>('/estimation/examples', 'POST', body),
  listTemplates: () => getJson<EstimateTemplate[]>('/estimation/templates'),
  createTemplate: (body: EstimateTemplateIn) =>
    sendJson<EstimateTemplate>('/estimation/templates', 'POST', body),
  createEstimate: (body: EstimateRequest) =>
    sendJson<EstimateResponse>('/estimation/estimate', 'POST', body),
};
