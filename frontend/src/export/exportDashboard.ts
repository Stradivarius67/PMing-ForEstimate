// Экспорт дашборда в PNG/PDF и метрик в CSV.

import { api } from '../api/client';
import type { Filters } from '../api/types';

function triggerDownload(href: string, filename: string): void {
  const link = document.createElement('a');
  link.href = href;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}

// html2canvas и jspdf грузятся динамически — только при фактическом экспорте,
// чтобы не утяжелять основной бандл.
async function snapshot(element: HTMLElement): Promise<HTMLCanvasElement> {
  const html2canvas = (await import('html2canvas')).default;
  return html2canvas(element, { backgroundColor: '#f5f7fa', useCORS: true });
}

export async function exportToPng(element: HTMLElement, filename = 'dashboard.png'): Promise<void> {
  const canvas = await snapshot(element);
  triggerDownload(canvas.toDataURL('image/png'), filename);
}

export async function exportToPdf(element: HTMLElement, filename = 'dashboard.pdf'): Promise<void> {
  const canvas = await snapshot(element);
  const imgData = canvas.toDataURL('image/png');
  const { jsPDF } = await import('jspdf');
  const pdf = new jsPDF({ orientation: 'landscape', unit: 'pt', format: 'a4' });
  const pageWidth = pdf.internal.pageSize.getWidth();
  const pageHeight = pdf.internal.pageSize.getHeight();
  const ratio = Math.min(pageWidth / canvas.width, pageHeight / canvas.height);
  const w = canvas.width * ratio;
  const h = canvas.height * ratio;
  pdf.addImage(imgData, 'PNG', (pageWidth - w) / 2, 16, w, h);
  pdf.save(filename);
}

function toCsv(rows: (string | number | null)[][]): string {
  return rows
    .map((row) =>
      row
        .map((cell) => {
          const value = cell == null ? '' : String(cell);
          return /[",\n]/.test(value) ? `"${value.replace(/"/g, '""')}"` : value;
        })
        .join(','),
    )
    .join('\n');
}

export async function exportMetricsToCsv(
  filters: Filters,
  filename = 'metrics.csv',
): Promise<void> {
  const [lead, cycle, velocity, defect, sla, team] = await Promise.all([
    api.leadTime(filters),
    api.cycleTime(filters),
    api.velocity(filters),
    api.defectRate(filters),
    api.sla(filters, 5, false),
    api.teamLoad(filters),
  ]);

  const rows: (string | number | null)[][] = [['metric', 'key', 'value']];

  rows.push(['lead_time', 'count', lead.count]);
  rows.push(['lead_time', 'p50', lead.p50]);
  rows.push(['lead_time', 'p85', lead.p85]);
  rows.push(['lead_time', 'p95', lead.p95]);
  rows.push(['cycle_time', 'p50', cycle.p50]);
  rows.push(['cycle_time', 'p85', cycle.p85]);
  rows.push(['defect_rate', 'rate', defect.rate]);
  rows.push(['sla', 'compliance_rate', sla.compliance_rate]);

  for (const v of velocity) {
    rows.push(['velocity', v.sprint_name, v.completed_points]);
  }
  for (const m of team) {
    rows.push(['team_load_wip', m.name, m.wip]);
  }

  const blob = new Blob([toCsv(rows)], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  triggerDownload(url, filename);
  URL.revokeObjectURL(url);
}
