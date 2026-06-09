// Реестр виджетов: тип -> компонент, подпись, ширина по умолчанию.
// Используется и дашбордом (рендер из конфига), и конструктором.

import type { ComponentType } from 'react';
import type { WidgetType } from '../api/types';
import { BurndownWidget } from '../components/widgets/BurndownWidget';
import { DefectRateWidget } from '../components/widgets/DefectRateWidget';
import { DurationWidget } from '../components/widgets/DurationWidget';
import { PlannedVsActualWidget } from '../components/widgets/PlannedVsActualWidget';
import { SlaWidget } from '../components/widgets/SlaWidget';
import { TeamLoadWidget } from '../components/widgets/TeamLoadWidget';
import { VelocityWidget } from '../components/widgets/VelocityWidget';
import { useCycleTime, useLeadTime } from '../hooks/useMetrics';

export interface WidgetRenderProps {
  params: Record<string, unknown>;
  span: number;
}

function LeadTime({ span }: WidgetRenderProps) {
  return <DurationWidget title="Lead time" query={useLeadTime()} span={span} />;
}

function CycleTime({ span }: WidgetRenderProps) {
  return <DurationWidget title="Cycle time" query={useCycleTime()} span={span} />;
}

interface RegistryEntry {
  label: string;
  defaultSpan: number;
  Component: ComponentType<WidgetRenderProps>;
}

export const WIDGET_REGISTRY: Record<WidgetType, RegistryEntry> = {
  lead_time: { label: 'Lead time', defaultSpan: 1, Component: LeadTime },
  cycle_time: { label: 'Cycle time', defaultSpan: 1, Component: CycleTime },
  velocity: {
    label: 'Velocity',
    defaultSpan: 2,
    Component: ({ span }) => <VelocityWidget span={span} />,
  },
  planned_vs_actual: {
    label: 'Planned vs Actual',
    defaultSpan: 2,
    Component: ({ span }) => <PlannedVsActualWidget span={span} />,
  },
  burndown: {
    label: 'Burndown',
    defaultSpan: 2,
    Component: ({ params, span }) => <BurndownWidget params={params} span={span} />,
  },
  sla: {
    label: 'SLA compliance',
    defaultSpan: 1,
    Component: ({ params, span }) => <SlaWidget params={params} span={span} />,
  },
  defect_rate: {
    label: 'Defect rate',
    defaultSpan: 1,
    Component: ({ span }) => <DefectRateWidget span={span} />,
  },
  team_load: {
    label: 'Загрузка команды',
    defaultSpan: 2,
    Component: ({ span }) => <TeamLoadWidget span={span} />,
  },
};

export const WIDGET_TYPES = Object.keys(WIDGET_REGISTRY) as WidgetType[];
