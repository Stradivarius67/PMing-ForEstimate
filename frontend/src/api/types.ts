// Типы ответов API (зеркало pydantic-схем backend).

export interface DurationStats {
  count: number;
  mean: number | null;
  p50: number | null;
  p85: number | null;
  p95: number | null;
}

export interface SprintVelocity {
  sprint_id: number | null;
  sprint_name: string;
  completed_points: number;
  completed_count: number;
}

export interface BurndownPoint {
  day: string;
  remaining: number;
  completed: number;
  ideal: number;
}

export interface PlannedVsActual {
  sprint_id: number | null;
  sprint_name: string;
  planned_points: number;
  completed_points: number;
  planned_count: number;
  completed_count: number;
  completion_rate: number | null;
}

export interface DefectRate {
  total: number;
  defects: number;
  rate: number | null;
}

export interface SlaBreach {
  external_key: string | null;
  duration_days: number;
  threshold_days: number;
}

export interface SlaResult {
  total: number;
  within: number;
  breached: number;
  compliance_rate: number | null;
  breaches: SlaBreach[];
}

export interface MemberLoad {
  member_id: number | null;
  name: string;
  wip: number;
  assigned_count: number;
  capacity: number;
  utilization: number | null;
}

// Глобальные фильтры дашборда.
export interface Filters {
  projectId: number;
  teamId?: number;
  sprintId?: number;
  dateFrom?: string;
  dateTo?: string;
}

// ---------- Конфигурация дашборда (генератор) ----------

export type WidgetType =
  | 'lead_time'
  | 'cycle_time'
  | 'velocity'
  | 'planned_vs_actual'
  | 'burndown'
  | 'sla'
  | 'defect_rate'
  | 'team_load';

export interface WidgetSpec {
  id: string;
  type: WidgetType;
  title?: string | null;
  params: Record<string, unknown>;
}

export interface DashboardConfig {
  widgets: WidgetSpec[];
}

export interface WidgetParamSpec {
  name: string;
  type: 'number' | 'boolean';
  label: string;
  default: unknown;
}

export interface WidgetCatalogItem {
  type: WidgetType;
  label: string;
  default_span: number;
  params: WidgetParamSpec[];
}

export interface Dashboard {
  id: number;
  project_id: number | null;
  name: string;
  config: DashboardConfig;
}

export interface DashboardCreate {
  name: string;
  project_id?: number | null;
  config: DashboardConfig;
}

// ---------- Auth & projects ----------

export interface User {
  id: number;
  email: string;
  full_name: string | null;
  is_active: boolean;
}

export interface AuthToken {
  access_token: string;
  token_type: string;
}

export interface ProjectSummary {
  id: number;
  key: string;
  name: string;
  role: string | null;
}

// ---------- AI-оценка проектов ----------

export interface LineItem {
  task: string;
  role: string;
  hours: number;
  notes?: string | null;
  confidence?: string | null;
}

export interface RoleTotal {
  role: string;
  hours: number;
  rate: number;
  cost: number;
}

export interface Totals {
  currency: string;
  total_hours: number;
  total_cost: number;
  by_role: RoleTotal[];
  optimistic_hours: number;
  likely_hours: number;
  pessimistic_hours: number;
  optimistic_cost: number;
  likely_cost: number;
  pessimistic_cost: number;
}

export interface UsedExample {
  id: number;
  title: string;
  distance: number | null;
}

export interface EstimateRequest {
  requirement_text: string;
  title?: string | null;
  template_id?: number | null;
  project_id?: number | null;
  top_k?: number;
  rates?: Record<string, number> | null;
  currency?: string | null;
  buffer?: number | null;
}

export interface EstimateResponse {
  estimate_id: number | null;
  markdown: string;
  summary: string;
  line_items: LineItem[];
  totals: Totals;
  assumptions: string[];
  risks: string[];
  used_examples: UsedExample[];
}

export interface EstimateExampleIn {
  title: string;
  requirement_text: string;
  content: string;
  meta?: Record<string, unknown> | null;
}

export interface EstimateExampleOut {
  id: number;
  title: string;
}

export interface EstimateTemplateIn {
  name: string;
  description?: string | null;
  body: string;
  is_default?: boolean;
}

export interface EstimateTemplate {
  id: number;
  name: string;
  description: string | null;
  body: string;
  is_default: boolean;
}
