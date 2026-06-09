// Дашборд: глобальные фильтры + адаптивная сетка виджетов метрик.

import { FilterBar } from '../components/FilterBar';
import { BurndownWidget } from '../components/widgets/BurndownWidget';
import { DefectRateWidget } from '../components/widgets/DefectRateWidget';
import { DurationWidget } from '../components/widgets/DurationWidget';
import { PlannedVsActualWidget } from '../components/widgets/PlannedVsActualWidget';
import { SlaWidget } from '../components/widgets/SlaWidget';
import { TeamLoadWidget } from '../components/widgets/TeamLoadWidget';
import { VelocityWidget } from '../components/widgets/VelocityWidget';
import { useCycleTime, useLeadTime } from '../hooks/useMetrics';

export function DashboardPage() {
  const leadTime = useLeadTime();
  const cycleTime = useCycleTime();

  return (
    <section>
      <h1>Дашборд метрик</h1>
      <FilterBar />

      <div className="widget-grid">
        <DurationWidget title="Lead time" query={leadTime} />
        <DurationWidget title="Cycle time" query={cycleTime} />
        <DefectRateWidget />
        <SlaWidget />
        <VelocityWidget />
        <PlannedVsActualWidget />
        <BurndownWidget />
        <TeamLoadWidget />
      </div>
    </section>
  );
}
