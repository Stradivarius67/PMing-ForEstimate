import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError, api } from './client';

afterEach(() => {
  vi.restoreAllMocks();
});

function mockFetch(status: number, body: unknown) {
  return vi.fn().mockResolvedValue({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response);
}

describe('api client', () => {
  it('строит query-параметры из фильтров', async () => {
    const fetchMock = mockFetch(200, { count: 0, mean: null, p50: null, p85: null, p95: null });
    vi.stubGlobal('fetch', fetchMock);

    await api.leadTime({ projectId: 7, teamId: 3, dateFrom: '2026-01-01' });

    const url = fetchMock.mock.calls[0][0] as string;
    expect(url).toContain('/api/metrics/lead-time');
    expect(url).toContain('project_id=7');
    expect(url).toContain('team_id=3');
    expect(url).toContain('date_from=2026-01-01');
  });

  it('бросает ApiError с detail при не-2xx', async () => {
    vi.stubGlobal('fetch', mockFetch(403, { detail: 'Нет доступа к проекту' }));

    await expect(api.leadTime({ projectId: 1 })).rejects.toMatchObject({
      name: 'ApiError',
      status: 403,
      message: 'Нет доступа к проекту',
    });
    await expect(api.leadTime({ projectId: 1 })).rejects.toBeInstanceOf(ApiError);
  });
});
