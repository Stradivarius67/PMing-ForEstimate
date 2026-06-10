import type { UseQueryResult } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { Widget } from './Widget';

// Утилита: собираем минимальный UseQueryResult для нужного состояния.
function query<T>(partial: Partial<UseQueryResult<T>>): UseQueryResult<T> {
  return {
    isLoading: false,
    isError: false,
    isFetching: false,
    data: undefined,
    error: null,
    refetch: vi.fn(),
    ...partial,
  } as UseQueryResult<T>;
}

describe('Widget states', () => {
  it('показывает индикатор загрузки', () => {
    render(
      <Widget title="T" query={query({ isLoading: true })}>
        {() => <div>data</div>}
      </Widget>,
    );
    expect(screen.getByText('Загрузка…')).toBeInTheDocument();
  });

  it('показывает ошибку и кнопку повтора', () => {
    const refetch = vi.fn();
    render(
      <Widget title="T" query={query({ isError: true, error: new Error('x'), refetch })}>
        {() => <div>data</div>}
      </Widget>,
    );
    expect(screen.getByText('Ошибка загрузки данных')).toBeInTheDocument();
    screen.getByText('Повторить').click();
    expect(refetch).toHaveBeenCalled();
  });

  it('показывает «Нет данных» для пустого результата', () => {
    render(
      <Widget title="T" query={query<number[]>({ data: [] })} isEmpty={(d) => d.length === 0}>
        {() => <div>data</div>}
      </Widget>,
    );
    expect(screen.getByText('Нет данных')).toBeInTheDocument();
  });

  it('рендерит содержимое при наличии данных', () => {
    render(
      <Widget title="T" query={query({ data: { value: 1 } })}>
        {(d) => <div>value: {d.value}</div>}
      </Widget>,
    );
    expect(screen.getByText('value: 1')).toBeInTheDocument();
  });
});
