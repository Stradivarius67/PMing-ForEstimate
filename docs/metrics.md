# Определения метрик

Все метрики считаются движком `app/metrics` поверх рабочих элементов
(`work_items`) и их переходов статусов (`status_transitions`).

## Канонические стадии

Сырые статусы из источников нормализуются в канонические стадии
(`app/services/normalization.py`):

| Стадия        | Примеры сырых статусов                          |
| ------------- | ----------------------------------------------- |
| `backlog`     | Backlog, Icebox, New, (пусто)                   |
| `todo`        | To Do, Open, Ready, Reopened                    |
| `in_progress` | In Progress, In Development, Doing, WIP          |
| `in_review`   | In Review, Code Review, QA, Testing             |
| `done`        | Done, Closed, Resolved, Merged, Shipped          |
| `cancelled`   | Cancelled, Won't Fix, Rejected, Duplicate        |

Неизвестный непустой статус трактуется как `todo`; пустой — как `backlog`.

## Метрики потока

### Lead time

Время **от создания задачи до её завершения**, в днях.

```
lead_time = done_at - created_at      (только для задач в стадии done)
```

- `created_at` — поле задачи или время самого раннего перехода.
- `done_at` — время первого перехода в `done`, иначе `closed_at`.
- Агрегаты: количество, среднее, перцентили **p50 / p85 / p95** (линейная
  интерполяция, как `numpy.percentile`).

### Cycle time

Время **от начала работы до завершения**, в днях.

```
cycle_time = done_at - started_at
```

- `started_at` — первый переход в `in_progress`.
- Задачи, которые не начинались (`in_progress` отсутствует), не учитываются.
- Агрегаты те же, что у lead time.

## Метрики спринта

### Velocity

Объём выполненного по спринтам:

```
completed_points = Σ story_points задач спринта в стадии done
completed_count  = число таких задач
```

### Burndown

Остаток работы по дням спринта относительно идеальной линии:

```
scope      = Σ story_points (или число задач) всех задач спринта
remaining(d) = scope − Σ (выполнено к дню d включительно)
ideal(d)   = scope · (1 − offset(d) / total_days)
```

День завершения задачи — дата перехода в `done` (или `closed_at`).

### Planned vs Actual

Плановый и фактический объём спринта:

```
planned   = все задачи, привязанные к спринту
completed = из них в стадии done
completion_rate = completed_points / planned_points
```

## Качество и нагрузка

### Defect rate

Доля дефектов в наборе задач:

```
defect_rate = (число задач типа bug) / (всего задач)
```

### SLA compliance

Доля задач, уложившихся в целевое время. Порог настраивается глобально и
переопределяется по типу задачи.

```
duration = lead_time (для done) или возраст задачи (для открытых, если include_open)
within   = duration ≤ threshold(type)
compliance_rate = within / total
```

### Загрузка команды (team load)

Нагрузка на участника:

```
wip            = задачи в стадиях in_progress / in_review
assigned_count = все незакрытые назначенные задачи (backlog/todo/in_progress/in_review)
utilization    = wip / capacity     (capacity настраивается, по умолчанию 5)
```
