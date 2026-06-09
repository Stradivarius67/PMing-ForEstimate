// Обёртка-карточка виджета: единая обработка состояний загрузки/ошибки/пустоты.

import type { ReactNode } from 'react';
import type { UseQueryResult } from '@tanstack/react-query';
import { ApiError } from '../api/client';

interface WidgetProps<T> {
  title: string;
  query: UseQueryResult<T>;
  /** Признак «данные есть, но пустые» (например, пустой массив). */
  isEmpty?: (data: T) => boolean;
  /** Колонок сетки занимает виджет (по умолчанию 1). */
  span?: number;
  /** Контролы в шапке, видимые при любом состоянии (например, выбор спринта). */
  controls?: ReactNode;
  children: (data: T) => ReactNode;
}

export function Widget<T>({ title, query, isEmpty, span = 1, controls, children }: WidgetProps<T>) {
  const { data, isLoading, isError, error, refetch, isFetching } = query;

  let body: ReactNode;
  if (isLoading) {
    body = <div className="widget-state">Загрузка…</div>;
  } else if (isError) {
    const message = error instanceof ApiError ? error.message : 'Ошибка загрузки данных';
    body = (
      <div className="widget-state widget-error">
        <p>{message}</p>
        <button onClick={() => refetch()}>Повторить</button>
      </div>
    );
  } else if (data === undefined || (isEmpty && isEmpty(data))) {
    body = <div className="widget-state widget-empty">Нет данных</div>;
  } else {
    body = children(data);
  }

  return (
    <section className="widget" style={{ gridColumn: `span ${span}` }}>
      <header className="widget-header">
        <h3>{title}</h3>
        <div className="widget-header-right">
          {isFetching && !isLoading && <span className="widget-refetch">обновление…</span>}
          {controls}
        </div>
      </header>
      <div className="widget-body">{body}</div>
    </section>
  );
}
