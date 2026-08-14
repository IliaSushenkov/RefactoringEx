# Подготовка к техинтервью

> Живой конспект. Дополняем по мере подготовки.
>
> **Вакансия (фокус):** .NET, микросервисы, интеграции, Kafka/RabbitMQ, PostgreSQL, EF Core, REST, Docker, k8s, ELK, unit-тесты, Agile, плюс AI.
>
> **Кандидат:** Ilya Sushankou — Senior .NET Engineer (Alfa Bank, Andersen, MTC).

---

## Оглавление

1. [Pitch и истории](#1-pitch-и-истории)
2. [Match map по вакансии](#2-match-map-по-вакансии)
3. [Архитектура сервисов](#3-архитектура-сервисов)
4. [DWH](#4-dwh)
5. [Kafka, CDC, Outbox](#5-kafka-cdc-outbox)
6. [Мой кейс: сервис → БД → DWH](#6-мой-кейс-сервис--бд--dwh)
7. [Архитектурные / интеграционные паттерны](#7-архитектурные--интеграционные-паттерны)
8. [Паттерны GoF](#8-паттерны-gof)
9. [SOLID + паттерны](#9-solid--паттерны)
10. [Kubernetes (k8s)](#10-kubernetes-k8s)
11. [PostgreSQL](#11-postgresql)
12. [EF Core](#12-ef-core)
13. [ELK / Jenkins / Linux](#13-elk--jenkins--linux)
14. [Data Quality](#14-data-quality)
15. [Mock interview](#15-mock-interview)
16. [Kafka deeper](#16-kafka-deeper)
17. [Gaps к прокачке](#17-gaps-к-прокачке)
18. [Черновик вопросов / TODO](#18-черновик-вопросов--todo)
19. [REST API](#19-rest-api)

---

## 1. Pitch и истории

### Pitch (30–40 сек)

> Senior .NET инженер с 5+ годами в fintech. В Alfa Bank вёл команду из 6 человек, разбил банковский монолит на 10+ микросервисов и построил event-driven архитектуру на Kafka. До этого в Andersen делал payment/fraud сервисы с RabbitMQ и gRPC. Активно использую AI в разработке. Ищу роль, где можно проектировать интеграции и потоки данных между сервисами и аналитикой на современном стеке.

### STAR-истории (отрепетировать)

1. Монолит → микросервис сделок (ниже — развёрнутая история)
2. Kafka / messaging event-driven (зачем, события, идемпотентность, порядок, retry/DLQ)
3. High-load SQL (что тормозило, индексы/планы, результат)
4. Payments + RabbitMQ (async, reliability)
5. AI в engineering (миграция legacy / тесты / архитектура)
6. Сервис с UI → обработка данных → отдельная БД → DWH

### STAR: распил desktop-монолита → микросервис сделок

#### Что поправить в исходной формулировке

| Было | Лучше / осторожнее |
|---|---|---|
| «дескоптный монолит» | **desktop-монолит (WPF)** — как в CV |
| «god классами» | **God classes / God objects**, смешение UI + бизнес + интеграции + БД |
| «SliMMessage Bus» | **SlimMessageBus** — .NET-абстракция над транспортом. На интервью лучше сказать, **что под ним**: Kafka / Rabbit / Redis / другое. Иначе спросят «а брокер какой?» |
| «при сборке прода собирались NuGet с моделями» | Обычно контракты **публикуются в NuGet feed при изменении shared-пакета** (отдельный pipeline или шаг), а сервис на prod **потребляет уже опубликованную версию**. Фраза «на проде собирали NuGet» звучит путано — звучит сильнее: *«контракты выносили в versioned NuGet-пакеты; CI публиковал их в artifactory/feed, сервисы ссылались на конкретную версию»* |
| «в МС только расчёт» | Хорошо: чёткая граница ответственности. Уточни: документы генерировал другой сервис/монолит, а deals считал **график платежей / суммы** |
| Shared NuGet на всё | Не глупость, но trade-off: **OK для contracts/DTO/events**, риск — если в пакет утекает бизнес-логика или все сервисы обязаны обновляться разом. Скажи: *«шарили только контракты сообщений и модели обмена, без доменной логики»* |

Это не глупости — нормальный enterprise-подход. Главное говорить точно про SlimMessageBus и NuGet.

#### История целиком (2–2.5 мин)

**Situation**  
На прошлом проекте был **desktop-монолит (WPF)** с типичными проблемами legacy: God classes, UI смешан с бизнес-логикой и интеграциями, сложно тестировать и релизить куски независимо. Команда шла к разбиению на микросервисы по доменам.

**Task**  
Одним из ключевых доменов был **сервис сделок (deals)**: в него приходили **кредитные заявки**, нужно было обрабатывать данные заявки, в зависимости от **типа заявки** вести по разному flow, считать **графики платежей** для последующего формирования документов, и жить со **своей БД** (database per service). Расчёт графика — ответственность этого МС; генерация документов / другие concerns — снаружи.

**Action**

1. **Выделили bounded context «Сделки»** из монолита: свои модели, своя БД, свой деплой.
2. **Маршрутизация по типу заявки** — разные pipeline/flow (по сути Strategy / pipeline по `ApplicationType`), а не один гигантский `if/else` на все продукты.
3. **Интеграции** — входящие/исходящие через **SlimMessageBus** поверх **Kafka** *(если так и было)*: заявки и результаты расчёта шли событиями/командами, сервис не был жёстко связан sync-вызовами с монолитом.
4. **Контракты** — модели сообщений и DTO вынесли в **отдельные versioned NuGet-пакеты**; CI публиковал пакеты в feed, потребители подключали нужную версию. Так монолит/другие сервисы и deals-МС говорили на одном контракте без копипасты моделей.
5. По мере готовности **переключали куски нагрузки** со старого монолита на МС (strangler), а не big-bang.

**Result** (подставь реальные цифры, если есть)

- Независимый релиз и масштабирование контура сделок
- Изоляция расчёта графиков и данных заявок в отдельной БД
- Проще сопровождать продуктовые flow по типам заявок
- Меньше связанности UI-монолита с тяжёлой доменной логикой

#### Как естественно встроить Kafka (выбери правдивый вариант)

**Вариант A — SlimMessageBus + Kafka как транспорт (самый чистый)**  
Не «вместо SMB», а уточнение:

> Интеграции делали через SlimMessageBus, а транспортом была Kafka: команды/события по заявкам публиковались в топики, deals-сервис обрабатывал их и публиковал результат расчёта дальше (например, для документов).

Почему так хорошо звучит:
- SMB = как писали код (абстракция, handlers, DI)
- Kafka = как гарантировали доставку, масштаб consumers, fan-out

**Вариант B — вход/выход разными событиями**

> Из монолита заявка уходила в Kafka-топик. Deals-МС в consumer group обрабатывал сообщение, считал график, писал в свою БД и публиковал событие вроде `payment-schedule.calculated` — его слушал контур документов / другие сервисы.

Kafka здесь — шина между bounded contexts, а не «база вместо SQL».

**Вариант C — Kafka не на этом МС**  
Не притягивай:

> Для deals транспорт был SlimMessageBus/…; Kafka использовали в другом контуре.

Лучше две честные истории, чем вклейка.

**Вариант D — мотивация «почему не REST?»**

> Не делали тонну sync REST из desktop в МС: нужен async (монолит не ждёт весь расчёт), fan-out результата нескольким потребителям и scale обработчиков. Для этого Kafka + consumer group; SlimMessageBus — удобный API поверх. Ключ сообщения — id заявки/сделки, чтобы порядок внутри одной заявки сохранялся.

#### Короткая версия с Kafka (A+B, 45–60 сек)

> Был WPF-монолит с God classes. Мы вынесли домен сделок в микросервис со своей БД. Кредитные заявки приходили асинхронно: SlimMessageBus поверх Kafka, ключ — id заявки. В зависимости от типа заявки шёл свой flow, сервис считал график платежей, сохранял результат у себя и публиковал событие для контура документов. Контракты сообщений шарили versioned NuGet из CI. Так отвязали тяжёлый расчёт от desktop-монолита и получили независимый scale обработчиков.

#### Чего не говорить про Kafka

- «Использовали Kafka» без роли: producer/consumer, какое событие
- «Kafka хранила заявки вместо БД» — source of truth остаётся БД сервиса
- «SlimMessageBus = Kafka» — SMB над Kafka
- Приписывать Kafka, если её не было на этом контуре

#### Возможные follow-up — заготовки

**Почему не оставили расчёт в монолите?**  
Считался критичным, часто менялся по продуктам/типам заявок, мешал UI-релизам и тестированию.

**Как выбирали границу?**  
По ownership данных сделки/заявки и ответственности «расчёт графика», а не «вынесли класс в отдельный процесс».

**Почему Kafka, а не только sync API?**  
Async между монолитом и МС; fan-out результата; scale consumers; слабая связанность.

**Как SlimMessageBus и Kafka связаны?**  
SMB — абстракция в .NET-коде (handlers, publish/send); Kafka — брокер и топики под капотом.

**Для чего SlimMessageBus поверх Kafka?**  
См. блок «Ответ: зачем SMB поверх Kafka» ниже.

**Что если контракт NuGet поменяли?**  
Semantic versioning; breaking changes — major; потребители обновляются осознанно; ideally events backward compatible.

**Как тестировали flow по типам заявок?**  
Unit на расчёт графика + интеграционные на message handlers / pipeline по типу.

**Порядок и целостность при нескольких инстансах?**  
Ключ сообщений по id заявки/сделки, идемпотентность обработчиков, транзакции в своей БД.

#### Ответ: зачем SlimMessageBus поверх Kafka

**30 сек:**

> Kafka отвечает за транспорт: топики, партиции, consumer groups, ретеншн, доставка. SlimMessageBus — за DX в .NET: publish/send в коде, message handlers, DI, сериализация, единый API. Бизнес-код зависит от сообщений и handlers, а не от Confluent.Kafka producer/consumer boilerplate. Брокер при этом остаётся Kafka.

**Чуть подробнее (если копнут):**

| Слой | Ответственность |
|---|---|
| **Kafka** | Надёжная доставка, порядок в partition, scale consumers, хранение лога |
| **SlimMessageBus** | Абстракция в приложении: `Publish`/`Send`, `IConsumer<T>`, routing на handlers, DI, сериализация |

Зачем не писать «голой» Kafka client library:
1. **Меньше инфраструктурного шума** в домене — handlers вместо ручного poll/consume loop
2. **Единый стиль** команд/событий across сервисов
3. **Тестируемость** — проще подменять bus в unit/integration tests
4. **Гибкость** — теоретически сменить/добавить транспорт за адаптером (на практике чаще остаётесь на Kafka, но код не пронизан low-level client API)
5. **Cross-cutting** — retry/error handling/serialization ближе к одному месту

Честно добавить:
> Это не instead of Kafka и не “ещё одна шина ради шины”. Без Kafka нет гарантий брокера; без SMB команда писала бы больше glue-кода вокруг consumer/producer.

Не говорить:
- «SlimMessageBus быстрее Kafka»
- «SMB заменяет consumer groups / партиции»
- «Мы не хотели разбираться в Kafka» — звучит слабо

#### Шаблон под тебя (заполни пробелы перед интервью)

- Транспорт под SlimMessageBus: _______________ (если Kafka — какие топики/события)
- Событие на вход: _______________ (например, ApplicationReceived)
- Событие на выход: _______________ (например, ScheduleCalculated)
- Ключ Kafka: _______________ (applicationId / dealId)
- Сколько типов заявок / продуктов: _______________
- Кто генерил документы после расчёта: _______________
- Метрика результата: _______________

---

## 2. Match map по вакансии


| Требование                     | Статус | Комментарий                                 |
| ------------------------------ | ------ | ------------------------------------------- |
| C# / .NET                      | ✅      | Alfa + Andersen + MTC                       |
| Микросервисы с нуля → prod     | ✅      | 10+ сервисов из монолита                    |
| Kafka                          | ✅      | Event-driven в Alfa                         |
| RabbitMQ                       | ✅      | Andersen                                    |
| REST API                       | ✅      | Swagger/OpenAPI; теория — §19               |
| Docker + CI/CD                 | ✅      | MTC + Alfa                                  |
| Unit/integration tests         | ✅      |                                             |
| Agile/Scrum                    | ✅      |                                             |
| AI                             | ✅ плюс | Отдельный блок в CV                         |
| PostgreSQL                     | ⚠️     | Есть MS SQL/Oracle                          |
| EF Core / ORM                  | ⚠️     | Не акцентирован в CV                        |
| ELK                            | ⚠️     | Есть Grafana                                |
| k8s                            | ❌      | Нет в CV                                    |
| Linux                          | ⚠️     | Не акцентирован                             |
| Data quality / validation      | ⚠️     | Близко: fraud/risk                          |
| Jira / Confluence / Jenkins    | ⚠️     | CI/CD есть                                  |
| Интеграции + DWH через брокеры | ⚠️     | Kafka/Rabbit есть, DWH — через отдельную БД |


---

## 3. Архитектура сервисов

### Короткий ответ на «Какая архитектура была и почему?»

Доменно-ориентированные микросервисы + event-driven (Kafka), не «микросервисы ради микросервисов».

**Почему:**

1. Масштабирование и ownership — независимые релизы по доменам
2. Fault isolation — падение одного куска не валит весь процесс
3. Слабая связанность — async через Kafka вместо длинных sync-цепочек

**Как устроено:**

- Сервисы по бизнес-доменам (bounded context), не по техническим слоям
- REST — там, где нужен immediate response
- Kafka — длинные workflow, fan-out, развязка
- Database per service — чужие данные через API/события

**Почему не монолит:** мешал независимым релизам и изоляции нагрузки.  
**Почему не pure sync microservices:** получается distributed monolith.  
**Почему Kafka, а не только Rabbit:** log событий, replay, много независимых consumers.

### Andersen (коротко)

Микросервисы payment/fraud/risk: latency-sensitive — gRPC; фон и разгрузка — RabbitMQ + Redis.

### Чего не говорить

- «Так принято»
- Названия без trade-offs
- «Kafka для всего»

### Follow-up

- **Границы:** по business capabilities и ownership данных
- **Distributed monolith:** минимум sync-цепочек, события, без shared DB
- **Consistency:** eventual там, где бизнес позволяет; sync + идемпотентность/outbox для критичного

### Слои внутри одного сервиса (мой пример)

Типичная структура solution:

```
Core
  Application
  Contracts
  Domain
Infrastructure
  Infrastructure
  Persistence
SolutionItems
Tests
Web.API
```

Это **Clean Architecture** (луковица / Ports & Adapters): зависимости идут **внутрь**. `Web.API` и `Infrastructure` знают про `Core`, `Domain` ни про кого снаружи не знает.

```
Web.API  →  Application  →  Domain
                ↑
         Infrastructure / Persistence
```

`Contracts` — общий язык на границе (HTTP/сообщения), не домен.

#### Папка Core — сердце сервиса, без EF, Kafka, HTTP

Сюда нельзя тащить Npgsql, SlimMessageBus, контроллеры. Только бизнес и сценарии.

**Domain**  
Сущности и правила: `Deal`, `PaymentSchedule`, статусы, инварианты («сумма графика = сумма платежей»).  
Нет `DbContext`, нет `[HttpPost]`.  
Вопрос слоя: *что это в бизнесе и какие правила нельзя нарушить?*

**Application**  
Сценарии использования (use cases / CQRS): `CalculateSchedule`, `GetDeal`. Оркестрация: взял заявку → посчитал → сохранил → опубликовал событие.  
Здесь интерфейсы-порты: `IDealRepository`, `IMessageBus`. Реализаций нет.  
Вопрос слоя: *что система делает по запросу?*

**Contracts**  
Контракты наружу: DTO API, события Kafka, команды. То, что уходило в **versioned NuGet**.  
Не доменные entity: внешняя форма данных. Меняется осторожно — ломает клиентов.

#### Папка Infrastructure — как это устроено «в железе»

Реализует порты из Application. Сюда можно EF, Kafka, SMTP, HTTP-клиенты.

**Persistence**  
БД: `DbContext`, Fluent API, репозитории, миграции, Code First.  
`IDealRepository` → `DealRepository` на EF Core.

**Infrastructure**  
Всё остальное внешнее: SlimMessageBus/Kafka, REST-клиенты, файлы, почта, Redis.  
Иногда persistence кладут сюда же — у вас вынесено отдельно: «хранилище» vs «интеграции». Это нормально.

#### Остальное

| Папка | Роль |
|---|---|
| **Web.API** | Вход: контроллеры, middleware, auth, Swagger, DI, `Program.cs`. Тонкий слой: HTTP → команда Application. Не считает график платежей. |
| **Tests** | Unit на Domain/Application, интеграционные на Persistence/API. |
| **SolutionItems** | Не runtime: `.editorconfig`, `nuget.config`, Docker/CI, README. |

#### Как назвать на интервью

> Clean Architecture: Domain и Application в центре, инфраструктура и API снаружи. Бизнес не зависит от EF и Kafka — они подключаются через интерфейсы.

Близкие имена, не спорьте о ярлыке:

- **Onion** — то же, слои «луковицей»
- **Hexagonal / Ports & Adapters** — Application задаёт порты, Infrastructure — адаптеры
- **N-layer** — нет: там UI → BLL → DAL, и BLL часто знает про DAL. У вас наоборот: DAL зависит от абстракций Core

#### Кто кого вызывает (заявка пришла по HTTP)

1. `Web.API` принимает REST, мапит в command
2. `Application` гоняет сценарий, проверяет правила `Domain`
3. `Persistence` пишет в Postgres
4. `Infrastructure` публикует событие в Kafka
5. Наружу уходит форма из `Contracts`

По Kafka то же самое: consumer в Infrastructure/API → тот же Application handler. Домен не знает, REST это или сообщение.

#### Зачем так

1. Домен тестируется без БД
2. Можно сменить EF на Dapper / Kafka на другой транспорт, не трогая расчёт
3. Границы владения: схема БД в Persistence, контракты — в Contracts (NuGet)
4. Database per service: Persistence только этой БД, чужие данные — через Contracts + Infrastructure

**Типичная ошибка:** entity из Domain отдать в API или тащить `DbContext` в Application. Тогда это уже не Clean, а слоёный монолит с папками.

---

## 4. DWH

**DWH (Data Warehouse)** — хранилище для аналитики, не для онлайн-транзакций.


|         | OLTP (сервисы)                | DWH                 |
| ------- | ----------------------------- | ------------------- |
| Зачем   | Обслужить пользователя сейчас | Отчёты, BI, история |
| Данные  | Текущее состояние             | Накопленная история |
| Запросы | Короткие, точечные            | Тяжёлые агрегации   |
| Пример  | Баланс счёта                  | Выручка за 3 года   |


**Фраза:** операционные сервисы в DWH напрямую не ходят; данные уходят асинхронно (брокер/ETL), DWH — для отчётности.

Типичные задачи .NET рядом с DWH:

- публиковать события после изменений
- гарантировать доставку (at-least-once, идемпотентность)
- контроль качества данных (пропуски, дубли, аномалии)

---

## 5. Kafka, CDC, Outbox

### Типовой поток

```
Микросервис обновил свою БД
        ↓
событие в Kafka
        ↓
отдельный consumer / ETL / пайплайн
        ↓
DWH
```

Сервис сам в DWH обычно **не пишет**. Он меняет свои данные и надёжно сообщает об этом.

### Dual Write Problem

Нельзя надёжно сделать раздельно: `UPDATE` в БД + `Produce` в Kafka. Между шагами процесс может упасть.

### Transactional Outbox

В одной транзакции:

1. бизнес-изменение
2. запись в таблицу `outbox`

Отдельный publisher читает outbox → Kafka.

Гарантия: если данные закоммичены — событие когда-нибудь уйдёт (at-least-once).

### Inbox (Idempotent Consumer)

Consumer хранит обработанные `eventId`. Дубли пропускает. Нужен, потому что на практике at-least-once.

### CDC (Change Data Capture) — «изменилась строка → событие»

```
БД (WAL / transaction log)
  → Debezium Connector
  → Kafka topic
  → consumer → DWH
```

Приложение может не вызывать Produce явно.

**Postgres (идея настройки):**

- `wal_level = logical`
- publication на нужные таблицы
- Debezium Postgres Connector в Kafka Connect
- топик вида `app.public.orders`
- событие: `before` / `after` / `op` (`c`/`u`/`d`)

### Что выбрать


| Ситуация                                | Лучше                                |
| --------------------------------------- | ------------------------------------ |
| Любое изменение таблицы → аналитика     | CDC / Debezium                       |
| Доменное событие после бизнес-операции  | Outbox + Kafka                       |
| UI-обработка → финальная запись для DWH | Outbox или CDC по таблице результата |


### Фраза на интервью

> Для стриминга изменений таблицы — CDC (Debezium читает WAL). Для доменных событий и строгой связки с транзакцией — Transactional Outbox.

---

## 6. Мой кейс: сервис → БД → DWH

```
Источник (БД)
  → микросервис (+ UI)
  → пользователи обрабатывают данные
  → результат в БД микросервиса
  → отдельная БД (буфер/контракт для аналитики)
  → DWH забирает оттуда
```

Это валидная схема: **не прямой write в DWH**, а промежуточный store.


| Текущий вариант                | Через Kafka                  |
| ------------------------------ | ---------------------------- |
| DWH/ETL читает из отдельной БД | Consumer читает события      |
| Обмен через таблицы            | Обмен через события          |
| Проще, если один потребитель   | Лучше для многих подписчиков |


**Как объяснить:**

> Микросервис с UI: пользователи обрабатывают данные, результат в БД сервиса. Для отчётности данные попадают в отдельную БД, из которой DWH забирает витрину. Сервис не ходит в DWH напрямую.

**Почему не Kafka (выбрать правдивое):**

- один потребитель — брокер был избыточен
- нужен финальный вид после ручной обработки
- требование data-команды читать из БД
- / думали про переход на события

---

## 7. Архитектурные / интеграционные паттерны

### Database per Service

У сервиса своя БД. Чужие данные — через API/события/ETL, не shared tables между сервисами.

### Dual Write Problem

См. выше — причина Outbox/CDC.

### Transactional Outbox / Inbox

См. раздел 5.

### CDC

См. раздел 5.

### Pub/Sub

Один publisher, много независимых subscribers (Kafka topic / Rabbit exchange).

### Competing Consumers

Несколько инстансов одной consumer group делят нагрузку. В Kafka: масштаб ≈ число partition.

### Event-Driven Architecture

Системы реагируют на факты (`SomethingHappened`).

- Event — факт
- Command — сделай
- Query — спроси

### Choreography vs Orchestration

- **Choreography:** сервисы слушают события друг друга
- **Orchestration:** есть process manager / saga orchestrator

### Saga

Длинный бизнес-процесс без 2PC: локальные транзакции + компенсации при ошибке.

### CQRS

**CQRS (Command Query Responsibility Segregation)** — разные модели на запись и на чтение.

- **Command** — изменить состояние: `CalculateSchedule`, `ApproveDeal`. Модель под инварианты, транзакции, EF tracking.
- **Query** — отдать данные: список заявок, отчёт. Модель под чтение: проекции, `AsNoTracking`, иногда отдельная таблица/БД/DWH.

Это **не** обязательно две базы и **не** Event Sourcing. ES — отдельный паттерн: источник истины — лог событий.

**Зачем:**

1. Write сложный (график, статусы), read простой и частый (список в UI)
2. Не тащить весь доменный граф в GET
3. Read можно масштабировать отдельно (реплика, витрина, DWH)

**Как ложится на мой опыт:**

```
Write: deals-сервис, своя OLTP БД, расчёт графика, SaveChanges
Read UI: AsNoTracking + DTO, не полный Include
Read аналитика: отдельная БД-буфер / DWH — крайний read-side
```

В solution это часто: commands/queries в `Core/Application`, write через Persistence, read — проекции или отдельный контур.

**30 сек:**

> CQRS — разделяем команды и запросы: разные модели, иногда разные хранилища. Write оптимизируем под целостность, read — под выдачу. У нас расчёт сделки жил в OLTP, отчёты — в отдельном контуре, сервис в DWH напрямую не писал. Event Sourcing для этого не нужен.

**Когда не надо:** простой CRUD. Полный CQRS с двумя БД с первого дня — оверкилл; достаточно разных моделей в одном сервисе (write-entity vs query-DTO).

**С REST:** `POST/PUT` ≈ commands, `GET` ≈ queries. Не обязательно разные URL-пространства, но разные handlers — да.

**Чего не говорить:** «CQRS = две базы» / «CQRS = Event Sourcing» / «у нас CQRS, потому что есть Kafka».

### Event Sourcing

Источник истины — лог событий. Не обязателен при обычном event-driven.

### Strangler Fig

Постепенный вывод из монолита (мой кейс Alfa).

### Anti-Corruption Layer

Адаптер между legacy/внешней моделью и чистым доменом.

### API Composition / BFF

Сборка данных из нескольких сервисов на gateway/BFF-слое.

### Retry / Timeout / Circuit Breaker / Bulkhead

Защита sync-интеграций от каскадных падений.

### DLQ (Dead Letter Queue)

Сообщения, которые N раз не обработались → отдельная очередь на разбор.

### Семантика доставки

- At-most-once — могу потерять
- At-least-once — будут дубли (практический стандарт)
- Exactly-once — сложно; часто = at-least-once + идемпотентность

### Claim Check

В брокер — ссылка/id, тяжёлый payload — в storage.

---

## 8. Паттерны GoF

### 8.1 Порождающие (Creational)

Как создавать объекты.


| Паттерн              | Суть                              | Пример                                   |
| -------------------- | --------------------------------- | ---------------------------------------- |
| **Singleton**        | Один экземпляр                    | Лучше через DI `AddSingleton`, не руками |
| **Factory Method**   | Создание через метод/подкласс     | `CreateProcessor(PaymentMethod)`         |
| **Abstract Factory** | Семейство связанных объектов      | UI factory: Button+Checkbox              |
| **Builder**          | Пошаговая сборка сложного объекта | Fluent host/request builder              |
| **Prototype**        | Клонирование                      | Копия настроенного объекта               |


### 8.2 Структурные (Structural)

Как собирать структуры.


| Паттерн       | Суть                              | Пример                               |
| ------------- | --------------------------------- | ------------------------------------ |
| **Adapter**   | Несовместимый интерфейс → нужный  | Legacy/банк API → `IPaymentGateway`  |
| **Bridge**    | Абстракция ⊥ реализация           | Remote × Device                      |
| **Composite** | Дерево: лист и группа одинаково   | Меню, оргструктура                   |
| **Decorator** | Добавить поведение обёрткой       | Retry/logging/cache, middleware      |
| **Facade**    | Простой вход в сложную подсистему | `PlaceOrder()` внутри много сервисов |
| **Flyweight** | Шаринг общего состояния           | Текстуры/типы vs координаты          |
| **Proxy**     | Контроль доступа к объекту        | Lazy, remote, protection, cache      |


### 8.3 Поведенческие (Behavioral)

Как объекты взаимодействуют.


| Паттерн                     | Суть                            | Пример                        |
| --------------------------- | ------------------------------- | ----------------------------- |
| **Strategy**                | Семья алгоритмов за интерфейсом | Card/PayPal/Bank payment      |
| **Observer**                | Подписчики на изменения         | `event`, domain notifications |
| **Command**                 | Запрос как объект               | MediatR commands, undo/queue  |
| **Chain of Responsibility** | Цепочка обработчиков            | ASP.NET middleware            |
| **State**                   | Поведение зависит от состояния  | Order: New→Paid→Shipped       |
| **Template Method**         | Каркас алгоритма в базе         | Export: Read/Transform/Write  |
| **Iterator**                | Обход коллекции                 | `IEnumerable`                 |
| **Mediator**                | Связь через посредника          | MediatR                       |
| **Memento**                 | Снимок для undo                 | Черновики, редактор           |
| **Visitor**                 | Новая операция над структурой   | AST, валидация дерева         |
| **Interpreter**             | Простой язык/правила как дерево | Правила фильтров              |
| **Null Object**             | Пустое поведение вместо null    | `NullLogger`                  |


### Похожие — не путать


| Пара                 | Разница                                                       |
| -------------------- | ------------------------------------------------------------- |
| Strategy vs State    | Strategy выбирает клиент; State меняется изнутри              |
| Adapter vs Facade    | Adapter стыкует интерфейсы; Facade упрощает подсистему        |
| Adapter vs Decorator | Adapter меняет интерфейс; Decorator сохраняет и добавляет     |
| Proxy vs Decorator   | Proxy контролирует доступ; Decorator усиливает поведение      |
| Chain vs Decorator   | Chain — кто обработает; Decorator — слои обычно все участвуют |
| Template vs Strategy | Template — наследование; Strategy — композиция                |
| Mediator vs Observer | Mediator централизует связи; Observer рассылает подписчикам   |
| Command vs Strategy  | Command — действие/запрос; Strategy — алгоритм                |


### Что чаще спрашивают Senior .NET

Strategy, Factory, Adapter, Decorator, Facade, Observer, Command, Chain of Responsibility, State, Template Method, Mediator, Singleton (и почему лучше DI).

---

## 9. SOLID + паттерны

SOLID — принципы. Паттерны — способы их соблюдать.

### S — Single Responsibility

Один модуль = одна причина изменения.

**Паттерны:** Facade (тонкий вход), Command, Mediator, Strategy (вынос алгоритма).

### O — Open/Closed

Открыт для расширения, закрыт для модификации.

**Паттерны:** Strategy, Decorator, Factory, Observer, Chain of Responsibility, Visitor.

Пример: новый `CryptoPaymentProcessor` без правки ядра `OrderService`.

### L — Liskov Substitution

Подтип подставляется без поломки контракта.

Нельзя: `throw NotSupportedException` в реализации интерфейса «на все методы».  
**Паттерны:** корректные Strategy/State/Null Object; аккуратное наследование (Template Method).

### I — Interface Segregation

Лучше много узких интерфейсов, чем один жирный.

**Паттерны:** мелкие Command handlers, узкие Adapter’ы, узкие порты (`IOrderReader` / `IOrderWriter`).

### D — Dependency Inversion

Завись от абстракций, не от деталей. Детали подключаются снаружи (DI).

**Паттерны:** Strategy, Abstract Factory, Adapter, Proxy/Decorator, Mediator.

DI-контейнер ≠ DIP, но помогает.

### Карта принцип → паттерны


| SOLID | Паттерны                                       |
| ----- | ---------------------------------------------- |
| S     | Facade, Command, Mediator                      |
| O     | Strategy, Decorator, Factory, Observer, CoR    |
| L     | Strategy/State/Null Object без сюрпризов       |
| I     | Узкие порты, Command, мелкие Adapter           |
| D     | Strategy, Abstract Factory, Adapter, Proxy, DI |


### Типичная схема сервиса

```
Endpoint → IOrderService → OrderService
                ↓
     IPaymentProcessor (Strategy)
     IOrderRepository
     IOrderEventPublisher
```

### SOLID на уровне системы


| Принцип | В архитектуре                             |
| ------- | ----------------------------------------- |
| S       | Один сервис ≈ один bounded context        |
| O       | Новый Kafka consumer без правки publisher |
| L       | Совместимость контрактов API/событий      |
| I       | Маленькие API/events                      |
| D       | Порт внутри; адаптер к Kafka/DWH снаружи  |


### Ответ 30 сек

> SOLID — принципы дизайна. SRP — одна ось изменений. OCP — расширяем без ломки ядра (Strategy/Decorator). LSP — реализации честно соблюдают контракт. ISP — узкие интерфейсы. DIP — бизнес зависит от абстракций, детали через DI. Паттерны — практический способ это соблюдать: платежные процессоры = Strategy + OCP + DIP.

---

## 10. Kubernetes (k8s)

### 10.1 Что это такое

**Kubernetes** — оркестратор контейнеров: система, которая запускает, масштабирует, обновляет и восстанавливает контейнерные приложения на кластере машин.

Цепочка:

```
Код → Docker-образ → k8s запускает N копий образа на кластере
```


| Без k8s                                         | С k8s                                      |
| ----------------------------------------------- | ------------------------------------------ |
| Сами решаем, на каком сервере крутить контейнер | Планировщик сам кладёт pod на node         |
| Упал контейнер — чиним руками                   | Самовосстановление (restart / reschedule)  |
| Scale = руками ещё один сервер/контейнер        | `replicas: 5` или HPA по CPU/RPS           |
| Деплой скриптами «как получится»                | Декларативные манифесты + rollout/rollback |


**Аналогия:** Docker = «упаковать и запустить один процесс».  
k8s = «управлять сотней таких процессов на ферме серверов по желаемому состоянию».

**Desired state:** ты описываешь «хочу 3 реплики orders-api», k8s постоянно приводит факт к этому желаемому состоянию.

### 10.2 Базовые понятия


| Объект            | Что это                                                                                        |
| ----------------- | ---------------------------------------------------------------------------------------------- |
| **Cluster**       | Набор машин (nodes) + control plane                                                            |
| **Node**          | Рабочая машина (VM/bare metal), на ней крутятся pod’ы                                          |
| **Pod**           | Минимальная единица деплоя: 1+ контейнеров, общая сеть/volumes. Обычно 1 app-контейнер = 1 pod |
| **Deployment**    | Управляет ReplicaSet’ами: сколько копий, как обновлять                                         |
| **ReplicaSet**    | Держит нужное число одинаковых pod’ов (обычно не трогаешь руками)                              |
| **Service**       | Стабильная точка доступа к pod’ам (IP/DNS не прыгает при рестартах)                            |
| **Ingress**       | HTTP(S) вход снаружи в сервисы (роутинг по host/path)                                          |
| **ConfigMap**     | Конфиг несекретный (connection strings non-secret, feature flags)                              |
| **Secret**        | Чувствительные данные (пароли, токены) — base64, лучше ещё и шифровать/использовать vault      |
| **Namespace**     | Логическая изоляция: `dev` / `stage` / `prod` или по командам                                  |
| **Volume / PVC**  | Постоянное/общее хранилище для pod’ов                                                          |
| **HPA**           | Horizontal Pod Autoscaler — автомасштаб по метрикам                                            |
| **Job / CronJob** | Разовые и по расписанию задачи (миграции, ETL)                                                 |


**Control plane (упрощённо):**

- API Server — вход для `kubectl`/CI
- etcd — хранит состояние кластера
- Scheduler — куда положить pod
- Controller Manager — reconciliation loops (Deployment, ReplicaSet…)

**На node:**

- kubelet — агент node
- container runtime (containerd и т.п.)
- kube-proxy — сетевые правила для Service

### 10.3 Практический минимальный деплой .NET API

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: orders-api
  labels:
    app: orders-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: orders-api
  template:
    metadata:
      labels:
        app: orders-api
    spec:
      containers:
        - name: orders-api
          image: registry.company/orders-api:1.2.3
          ports:
            - containerPort: 8080
          envFrom:
            - configMapRef:
                name: orders-api-config
            - secretRef:
                name: orders-api-secret
          resources:
            requests:
              cpu: "100m"
              memory: "256Mi"
            limits:
              cpu: "500m"
              memory: "512Mi"
          readinessProbe:
            httpGet:
              path: /health/ready
              port: 8080
            initialDelaySeconds: 5
            periodSeconds: 10
          livenessProbe:
            httpGet:
              path: /health/live
              port: 8080
            initialDelaySeconds: 15
            periodSeconds: 20
---
# service.yaml
apiVersion: v1
kind: Service
metadata:
  name: orders-api
spec:
  selector:
    app: orders-api
  ports:
    - port: 80
      targetPort: 8080
  type: ClusterIP
```

**Что здесь важно для интервью:**

- `replicas` — сколько копий
- `resources.requests/limits` — планирование и защита node от OOM
- `readinessProbe` — готов ли принимать трафик (из Service убирают «не готовые»)
- `livenessProbe` — жив ли процесс (иначе restart)
- Service даёт стабильный DNS: `orders-api.namespace.svc.cluster.local`

### 10.4 Типичный путь релиза

```
git push
  → Jenkins/GitHub Actions
  → build + unit tests
  → docker build & push image:tag
  → kubectl apply / helm upgrade
  → Deployment делает rolling update
  → при проблеме: rollback на предыдущий ReplicaSet
```

**Rolling update:** новые pod’ы поднимаются постепенно, старые гасятся — без полного даунтайма.  
**Rollback:** `kubectl rollout undo deployment/orders-api`.

Часто используют **Helm** (шаблоны чартов) или **Kustomize** вместо сырых yaml.

### 10.5 Service types и вход снаружи


| Type             | Когда                                               |
| ---------------- | --------------------------------------------------- |
| **ClusterIP**    | Только внутри кластера (сервис↔сервис) — default    |
| **NodePort**     | Порт на каждой node (редко в prod)                  |
| **LoadBalancer** | Облачный LB снаружи                                 |
| **Ingress**      | HTTP роутинг: `api.company.com/orders` → orders-api |


Микросервисы внутри кластера ходят друг к другу через **ClusterIP Service**, снаружи — через Ingress/LB.

### 10.6 Конфиг и секреты

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: orders-api-config
data:
  ASPNETCORE_ENVIRONMENT: Production
  Kafka__BootstrapServers: kafka:9092
---
apiVersion: v1
kind: Secret
metadata:
  name: orders-api-secret
type: Opaque
stringData:
  ConnectionStrings__Default: "Host=...;Password=..."
```

В pod: `envFrom` / `env.valueFrom`.  
**Практика:** секреты не в git; CI/CD или sealed-secrets/vault/ESO.

### 10.7 Probes — частый вопрос


| Probe         | Вопрос                          | Если fail                        |
| ------------- | ------------------------------- | -------------------------------- |
| **Liveness**  | Процесс завис?                  | Restart контейнера               |
| **Readiness** | Можно ли слать трафик?          | Убрать из Service endpoints      |
| **Startup**   | Долгий старт (.NET cold start)? | Дать время до включения liveness |


Для .NET: `/health/live` и `/health/ready` через Health Checks (ready может ждать БД/Kafka).

### 10.7a Зачем несколько копий одного сервиса (replicas)

Одна и та же логика в N одинаковых pod’ах за Service (load balancer).

**Зачем:**

1. **Нагрузка** — 1 инстанс не тянет RPS/CPU; 3–10 делят трафик
2. **Отказоустойчивость** — упал 1 pod → остальные продолжают; при `replicas: 1` простой на рестарт
3. **Zero/near-zero downtime deploy** — rolling update: часть новых уже up, часть старых ещё обслуживает
4. **Параллелизм** — особенно для CPU-bound и для Kafka consumers (часто 1 consumer-инстанс ≈ работа с partition’ами в группе)

**Когда не нужно много реплик:**

- мало трафика / внутренний admin-инструмент
- сервис **stateful** и плохо шарится (локальный кэш без sticky/redis, in-memory singleton-состояние)
- consumer, который должен быть строго один (редко; чаще делают leader election или 1 replica осознанно)

**Фраза:** «Replicas нужны не “чтобы было”, а для capacity, availability и безопасного выката».

### 10.7b Целостность и порядок при нескольких репликах

Несколько копий = один и тот же код, разные процессы. Параллелизм безопасен, только если явно ответить на 3 вопроса:

1. **Что должно быть упорядочено?** (все события мира или события одного aggregate/entity?)
2. **Кто может трогать одну сущность одновременно?**
3. **Что если сообщение/запрос придёт дважды?**

#### 1) Порядок: партиционирование по ключу (самый частый ответ для Kafka)

Глобальный порядок при N consumers **невозможен** без узкого места.  
Обычно нужен **порядок в рамках сущности**: все события `OrderId=42` строго по порядку, а разные заказы — параллельно.

```
Kafka topic
  partition 0: Order-1, Order-4, Order-7   → consumer instance A
  partition 1: Order-2, Order-5           → consumer instance B
  partition 2: Order-3, Order-6, Order-8   → consumer instance C

produce key = orderId  ⇒  один order всегда в одной partition
одна partition в consumer group читается только одним consumer’ом
⇒ порядок внутри order сохраняется, между orders — параллелизм
```

**Правило:** `message key` = id сущности, для которой важен порядок  
(`orderId`, `accountId`, `clientId`).

RabbitMQ аналог: один queue на ключ / consistent hash exchange / shard по entity id.

#### 2) Целостность данных в БД

Реплики независимы → гонки решаются **в данных**, не «надеждой на один инстанс».


| Приём                                                       | Зачем                                                       |
| ----------------------------------------------------------- | ----------------------------------------------------------- |
| **Транзакции**                                              | Несколько записей одной операции атомарно                   |
| **Optimistic concurrency** (`xmin`/rowversion/`UPDATED_AT`) | Два реплики не перетрут чужое обновление молча              |
| **Pessimistic lock / `SELECT FOR UPDATE`**                  | Критичная секция на одну строку                             |
| **Unique constraints / upsert**                             | Защита от дублей на уровне БД                               |
| **Idempotency key / Inbox**                                 | Повторная доставка не создаёт вторую операцию               |
| **Aggregate boundary**                                      | Одна транзакция меняет один aggregate (заказ), не «полмира» |


Пример optimistic concurrency:

```csharp
UPDATE orders SET status = 'Paid', version = version + 1
WHERE id = @id AND version = @expectedVersion;
-- 0 rows ⇒ конфликт, retry/reload
```

#### 3) Идемпотентность обязательна

При at-least-once (Kafka/Rabbit/retry/сеть) одно и то же событие может обработаться дважды **на разных репликах**.

```
Обработчик:
  if already_processed(eventId) → return
  apply business change
  mark processed(eventId)   // лучше в той же транзакции, что и данные
```

Или натуральная идемпотентность: `UPDATE ... SET status='Paid' WHERE id=@id AND status='New'`.

#### 4) API-реплики (не только consumers)

Несколько pod’ов принимают HTTP:

- не хранить бизнес-состояние in-memory как source of truth
- sticky sessions обычно **не** решение для целостности
- состояние в БД/Redis; порядок операций на одном ресурсе — через версии/локи/очередь по ключу

Если нужен строгий «один писатель» на сущность — outbox/queue с key=`entityId`, а API только ставит команду.

#### 5) Когда параллелить нельзя (и не надо)

- Глобальная нумерация документов без sequence/DB
- Баланс счёта без транзакций/оптимистичных версий
- Обработка, где важен порядок всего топика целиком → тогда **1 partition + 1 consumer** (масштаб = 0, зато порядок полный)

#### Фраза на интервью

> Параллелим по ключу сущности: в Kafka ключ = entity id, одна partition — один consumer в группе, порядок внутри сущности сохраняется. Целостность держим транзакциями, optimistic concurrency и идемпотентностью — потому что при нескольких репликах дубли и гонки неизбежны.

### 10.8 Зачем k8s на работе (типичный fintech / микросервисы)

Задачи, которые k8s закрывает в окружении как у тебя (10+ сервисов, Kafka, интеграции):

1. **Единый способ деплоя** всех микросервисов
2. **Масштаб** отдельных сервисов под нагрузку (платежи vs редкий admin-UI)
3. **Self-healing** — pod упал → новый на другой node
4. **Rolling updates** без «ночного окна», если сервис stateless
5. **Изоляция env** — namespaces dev/stage/prod
6. **Плотность** — лучше утилизация серверов, чем 1 VM = 1 сервис
7. **Стандарт для платформы** — одни и те же манифесты/чарты для команд

### 10.9 Как говорить про опыт на интервью (честно)

В CV k8s явно нет; Docker + CI/CD есть. Вакансия: «написание деплойных конфигов, как минимум».

**Если реально писал/правил манифесты (даже немного):**

> На платформе сервисы крутились в Kubernetes. Я участвовал на стороне приложения: Dockerfile, health endpoints, ресурсы, ConfigMap/Secret для настроек, деплойные манифесты/Helm values. Понимаю Deployment/Service/probes/rolling update; глубокий cluster admin — зона platform-команды.

**Если деплоили через платформу, а yaml трогал мало:**

> Практический опыт сильнее в Docker и CI/CD: образы, пайплайны, конфиги окружений. Сервисы уходили в оркестратор (k8s/OpenShift — уточни факт). Понимаю модель Pod/Deployment/Service, probes, конфиги; готов быстро закрыть gap по написанию манифестов — как раз требование вакансии на базовом уровне.

**Не врать:** «я администрировал etcd и писал операторы» — если не делал.  
**Можно честно усилить:** «как lead понимал, зачем сервису replicas/HPA/probes, и требовал это от пайплайна».

### 10.10 Связь с твоими кейсами


| Твой опыт               | Как это ложится на k8s                                                               |
| ----------------------- | ------------------------------------------------------------------------------------ |
| 10+ микросервисов       | Каждый сервис = Deployment + Service                                                 |
| Kafka consumers         | Отдельные Deployment’ы; scale по lag (часто KEDA)                                    |
| CI/CD                   | Build image → deploy манифест/Helm                                                   |
| Grafana monitoring      | Метрики с pod’ов + probes + ресурсы                                                  |
| UI + API сервис под DWH | Stateless API в Deployment; БД обычно **вне** кластера (managed SQL) или StatefulSet |


**Важно:** Postgres/SQL Server в prod часто **не** в k8s, а managed/VM. В k8s — приложение, consumers, иногда Redis.

### 10.11 Частые вопросы на скрине

1. **Pod vs Container vs Deployment?**
  Container в Pod; Deployment управляет числом Pod’ов и апдейтами.
2. **Зачем Service, если есть Pod IP?**
  Pod IP эфемерный; Service — стабильный DNS + балансировка.
3. **Readiness vs Liveness?**
  Ready = в балансировке; Live = не пора ли перезапустить.
4. **requests vs limits?**
  requests — для scheduling; limits — потолок (CPU throttle / OOM kill).
5. **Как обновить без даунтайма?**
  Rolling update + readiness; иногда blue/green или canary.
6. **Где хранить секреты?**
  Secret/external vault; не в образе и не в git.
7. **Что будет, если упала node?**
  Pod’ы пересоздадут на живых nodes (если хватает ресурсов).

### 10.12 Мини-шпаргалка команд

```bash
kubectl get pods -n prod
kubectl describe pod orders-api-xxx
kubectl logs -f deploy/orders-api
kubectl apply -f deployment.yaml
kubectl rollout status deploy/orders-api
kubectl rollout undo deploy/orders-api
kubectl scale deploy/orders-api --replicas=5
kubectl get svc,ingress
```

### 10.13 Ответ 40 сек

> Kubernetes оркестрирует контейнеры: описываем желаемое состояние — сколько реплик, какой образ, какие пробы и ресурсы — и кластер поддерживает его. Для микросервиса обычно Deployment + Service + ConfigMap/Secret, снаружи Ingress. Это даёт self-healing, rolling updates и независимый scale сервисов. На практике .NET-инженер пишет Dockerfile, health checks, деплойные манифесты/Helm values и интегрирует это в CI/CD; администрирование control plane — чаще platform-команда.

---


---

## 11. PostgreSQL

> Вакансия: PostgreSQL + высоконагруженные запросы. У тебя сильнее MS SQL/Oracle — на интервью честно: «опыт SQL глубокий, Postgres — целевой стек, отличия знаю и опираюсь на общие принципы оптимизации».

### 11.1 Что сказать за 30 сек

> PostgreSQL — объектно-реляционная СУБД с сильным SQL, MVCC, богатыми индексами и хорошей экосистемой под микросервисы и аналитику. Для OLTP-сервиса проектирую схему и индексы под access patterns, смотрю планы через `EXPLAIN (ANALYZE, BUFFERS)`, учитываю MVCC/vacuum. Отличия от SQL Server знаю: concurrency model, `LIMIT`, sequences/identity, частичные/GIN/GiST индексы, партиционирование декларативное.

### 11.2 Postgres vs SQL Server (то, что спросят у тебя)

| Тема | SQL Server | PostgreSQL |
|---|---|---|
| Concurrency | Часто lock-oriented + row versioning (RCSI опционально) | **MVCC по умолчанию**: читатели не блокируют писателей |
| «Грязь» после UPDATE/DELETE | Свой механизм | Старые версии строк → нужен **VACUUM** |
| Пагинация | `OFFSET/FETCH`, раньше `TOP` | `LIMIT/OFFSET`; для больших offset — keyset pagination |
| Автоинкремент | `IDENTITY` | `GENERATED ... AS IDENTITY` или `SERIAL`/sequence |
| Строки | Часто case-insensitive collation по умолчанию | Идентификаторы case-sensitive, если в кавычках; `ILIKE` для case-insensitive |
| Изоляция default | Read Committed | Read Committed |
| JSON | JSON/NVARCHAR | Отличный **JSONB** + GIN |
| План запроса | Actual Execution Plan | `EXPLAIN (ANALYZE, BUFFERS)` |
| Партиции | Partitioned tables | Native declarative partitioning |
| Расширения | Свои | `pg_stat_statements`, PostGIS, и т.д. |

**Фраза:** «Перенос опыта оптимизации с SQL Server валиден: индексы, селективность, не делать SELECT *, беречь round-trips. Специфика Postgres — MVCC, vacuum, типы индексов, JSONB».

### 11.3 MVCC — как работает

**Multi-Version Concurrency Control:** при UPDATE Postgres не переписывает строку «на месте» как единственную версию, а создаёт **новую версию строки**; старая остаётся видна транзакциям, которые начали раньше.

Следствия:
1. `SELECT` обычно **не блокируется** `UPDATE` (и наоборот) на одном row-level в типичных сценариях
2. Таблица раздувается (**bloat**), если мёртвые версии не убирать
3. Нужен **VACUUM** (обычно autovacuum), чтобы помечать место мёртвых tuple’ов переиспользуемым
4. Долгие транзакции / долгие `idle in transaction` мешают vacuum → bloat и деградация

**xmin / xmax (упрощённо):** у каждой версии строки метаданные «кто создал / кто удалил» — по ним видно, видна ли строка текущему снимку.

### 11.4 VACUUM и ANALYZE

| Команда | Зачем |
|---|---|
| **VACUUM** | Убрать мёртвые версии, обновить visibility map, дать место переиспользовать |
| **VACUUM FULL** | Переписать таблицу компактно (тяжёлый lock) — редко, осознанно |
| **ANALYZE** | Собрать статистику для планировщика |
| **autovacuum** | Фоново делает vacuum/analyze |

На интервью:
> После частых UPDATE/DELETE без нормального vacuum будет bloat и медленные seq scans/index scans. Смотрю `pg_stat_user_tables` (n_dead_tup), настраиваю autovacuum для горячих таблиц.

### 11.5 Индексы (практика под high-load)

| Тип | Когда |
|---|---|
| **B-tree** | Default: `=`, `<`, `>`, `BETWEEN`, `ORDER BY`, PK/UK |
| **Partial** | Индекс только на горячий срез: `WHERE status = 'Active'` |
| **Composite** | Левый префикс важен: `(client_id, created_at)` |
| **Covering / INCLUDE** | Index-only scan: ключи + INCLUDE(колонки) |
| **GIN** | JSONB, массивы, full-text |
| **GiST** | Гео/range/сложные типы |
| **BRIN** | Очень большие append-only таблицы, естественно упорядоченные (логи, time-series) |
| **Hash** | Редко; в основном равенство |

Правила:
- Индекс под **реальный WHERE/JOIN/ORDER BY**, не «на все колонки»
- Писать дорого: каждый индекс замедляет INSERT/UPDATE
- Избегать функций на колонке в WHERE без expression index: `WHERE lower(email)=...` → индекс по `lower(email)`
- Кардинальность: индекс на `boolean` часто бесполезен без partial

Пример partial:
```sql
CREATE INDEX ix_applications_open
ON applications (created_at)
WHERE status IN ('New', 'InProgress');
```

### 11.6 EXPLAIN — главный инструмент

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT *
FROM orders o
JOIN order_items i ON i.order_id = o.id
WHERE o.client_id = 42
  AND o.created_at >= DATE '2026-01-01';
```

Смотреть:
- **Seq Scan vs Index Scan vs Index Only Scan**
- **Rows** estimated vs actual — если сильно врёт, статистика/нужен ANALYZE или другой индекс
- **Buffers** — hit/read (много read с диска = больно)
- **Sort / Nested Loop / Hash Join / Merge Join**
- Фильтр после чтения кучи строк — плохой access pattern

Типичные фиксы:
1. Добавить/поправить индекс
2. Переписать запрос (убрать `OR`, функции на колонке, `SELECT *`)
3. Keyset pagination вместо большого `OFFSET`
4. Материализовать горячий срез / денормализация осознанно
5. Партиционирование по времени/ключу

### 11.7 Высоконагруженные запросы — чеклист

1. Понять access pattern: точка / диапазон / агрегация
2. Индекс под фильтр + сортировку
3. Не тащить лишние колонки/JOIN’ы
4. Пагинация: `WHERE (created_at, id) < (@ts, @id) ORDER BY created_at DESC, id DESC LIMIT 50`
5. Батчи вместо N+1 (связка с EF Core)
6. Connection pooling (в .NET часто **Npgsql + pooling**; в k8s ещё PgBouncer)
7. Таймауты команд, retry только на transient
8. Для отчётов — read replica / DWH, не убивать OLTP

### 11.8 Транзакции и изоляция

Уровни: Read Uncommitted (в PG почти как RC), **Read Committed** (default), Repeatable Read, Serializable.

Частые аномалии:
- **lost update** — лечится optimistic concurrency (`version`) или `SELECT FOR UPDATE`
- **write skew** — иногда нужен Serializable или явные ограничения

```sql
BEGIN;
SELECT * FROM accounts WHERE id = 1 FOR UPDATE;
-- меняем баланс
COMMIT;
```

### 11.9 Партиционирование

Декларативно: parent table + partitions (RANGE по дате / LIST / HASH).

Когда:
- огромные таблицы логов/событий/истории заявок
- запросы почти всегда режут по ключу партиции (дата)
- проще drop старых партиций, чем гигантский DELETE

Когда не надо:
- таблица небольшая
- запросы не фильтруют по partition key → получишь scan по всем

### 11.10 JSONB (часто плюс на интервью)

```sql
CREATE INDEX ix_payload_gin ON events USING GIN (payload);
SELECT * FROM events WHERE payload @> '{"type":"DealCalculated"}';
```

Хорошо для гибких атрибутов; плохо как замена нормальной модели для всех JOIN/constraint’ов.

### 11.11 Связка с .NET / микросервисами

- Провайдер: **Npgsql**
- ORM: EF Core (следующий блок подготовки)
- Миграции: EF migrations / Flyway / Liquibase
- На сервис — своя БД/схема (database per service)
- Для DWH: CDC (Debezium читает WAL logical decoding) — поэтому `wal_level=logical` на источнике

### 11.12 Как связать с твоим опытом

> В банке оптимизировал тяжёлые запросы на MS SQL/Oracle: смотрел планы, индексы, схемы под high-load. В Postgres подход тот же — `EXPLAIN (ANALYZE)`, индексы под access pattern — плюс учитываю MVCC и vacuum. Схема deals-сервиса со своей БД и расчётами графиков — классический OLTP-контур, где важны точечные запросы по id заявки и индексы под статусы/даты.

### 11.13 Частые вопросы — короткие ответы

**Чем Postgres отличается от SQL Server?**  
MVCC + vacuum, другой набор индексов, сильный JSONB, `EXPLAIN`, declarative partitioning; SQL-опыт переносится.

**Что такое MVCC?**  
Несколько версий строки для читателей/писателей без лишних read-write блокировок; цена — мёртвые tuple’ы и vacuum.

**Зачем VACUUM?**  
Переиспользовать место мёртвых версий, поддерживать visibility map, здоровье планировщика вместе с ANALYZE.

**Как найти медленный запрос?**  
`pg_stat_statements` + `EXPLAIN (ANALYZE, BUFFERS)` + метрики приложения.

**Почему индекс не используется?**  
Низкая селективность, неверный тип/порядок колонок, функция на колонке, устаревшая статистика, дешевле seq scan на маленькой таблице.

**OFFSET тормозит — что делать?**  
Keyset/seek pagination по (sorted_key, id).

**Как масштабировать чтение?**  
Индексы → кэш → read replica → вынести аналитику в DWH.

### 11.14 Мини-шпаргалка SQL

```sql
-- план
EXPLAIN (ANALYZE, BUFFERS) SELECT ...;

-- статистика таблицы / мёртвые строки
SELECT relname, n_live_tup, n_dead_tup, last_autovacuum
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC;

-- кто держит долгие транзакции
SELECT pid, state, age(clock_timestamp(), xact_start) AS xact_age, query
FROM pg_stat_activity
WHERE xact_start IS NOT NULL
ORDER BY xact_start;

-- полезный индекс под фильтр+сорт
CREATE INDEX CONCURRENTLY ix_apps_client_created
ON applications (client_id, created_at DESC);
```

`CREATE INDEX CONCURRENTLY` — без долгого полного лока на запись (важно в prod).

### 11.15 Ответ про high-load (готовая история-каркас)

> Был медленный список/отчёт: смотрел план, видел Seq Scan / тяжёлый Sort / завышенный OFFSET. Добавил составной/частичный индекс под фильтр, переписал пагинацию на keyset, убрал лишние JOIN/колонки, проверил `EXPLAIN ANALYZE` и метрики. Для аналитики отдельно — не грузить OLTP, а уводить в витрину/DWH.

### 11.16 Почему большой OFFSET тормозит и чем заменить (keyset)

**Проблема `OFFSET n LIMIT 50`:**  
БД всё равно должна **найти и пропустить** первые `n` строк подходящего результата, потом отдать 50. На странице 1 это дёшево; на странице 100000 (`OFFSET 5000000`) — очень дорого: много чтения/сортировки впустую.

```sql
-- плохо на глубоких страницах
SELECT * FROM applications
WHERE client_id = 42
ORDER BY created_at DESC, id DESC
OFFSET 100000 LIMIT 50;
```

**Keyset / seek pagination:** помним **последнюю увиденную позицию** `(created_at, id)` и просим «следующие после неё», без пропуска миллионов строк.

```sql
-- страница после курсора (@ts, @id) = created_at/id последней строки предыдущей страницы
SELECT * FROM applications
WHERE client_id = 42
  AND (created_at, id) < (@ts, @id)
ORDER BY created_at DESC, id DESC
LIMIT 50;
```

Нужен индекс под это, например:
```sql
CREATE INDEX ix_apps_client_created_id
ON applications (client_id, created_at DESC, id DESC);
```

В API курсор часто отдают клиенту (opaque token / encode ts+id), а не номер страницы.

| | OFFSET | Keyset |
|---|---|---|
| Страница 1 | ок | ок |
| Глубокая страница | тормозит | стабильно быстро |
| «Перейти на стр. 50» | просто | сложнее (нужен курсор/поиск) |
| Стабильность при INSERT в середину | плывут строки | обычно стабильнее |

**Фраза на интервью:** «OFFSET заставляет БД отбросить N строк; keyset продолжает с последнего ключа — O(страница), а не O(смещение)».

### 11.17 Разбор мини-квиза (2026-08-05)

| # | Оценка | Комментарий |
|---|---|---|
| 1 MVCC | ✅ почти | Верно про новую версию строки. Добавь: читатели не блокируют писателей; цена — мёртвые версии |
| 2 VACUUM | ✅ | Да, убирает последствия MVCC (мёртвые tuple), даёт место переиспользовать + visibility map. Добавь: без него bloat и деградация |
| 3 EXPLAIN | — | Вопрос был кривой; см. пояснение ниже |
| 4 Composite | ✅ идея | Селективность важна, но главное — **совпадение с WHERE/ORDER** и левый префикс. Seq scan на маленькой таблице — норма |
| 5 OFFSET | ❌ → ✅ | Разобрано в §11.16 |
| 6 vs SQL Server | ⚠️ | JSONB — да. Case-insensitive — осторожно: в SS часто CI collation по умолчанию, в PG обычно case-sensitive + `ILIKE`. Лучше ещё: MVCC/vacuum, EXPLAIN |
| 7 Индекс deals | ⚠️ | Лучше **partial + composite**, не только INCLUDE. См. эталон ниже |

**Эталон к Q3 (что имелось в виду):**  
Смотришь `EXPLAIN (ANALYZE, BUFFERS)`: если Seq Scan читает миллионы heap blocks, а фильтр отсекает почти всё в конце — это плохой access pattern → нужен индекс. Если таблица крошечная и Seq Scan дешёвый — индекс не обязателен. Смотри **actual time, rows removed by filter, shared read**.

**Эталон к Q7:**
```sql
CREATE INDEX ix_apps_client_open_created
ON applications (client_id, created_at DESC)
WHERE status IN ('New', 'InProgress');
```
Composite по `(client_id, created_at)` + **partial** по горячим статусам.  
`INCLUDE (col1, col2)` — если хочешь index-only scan и часто тащишь эти колонки в SELECT; это дополнение, не замена правильному ключу индекса.

---


---

## 12. EF Core

> Вакансия явно: ORM (Entity Framework Core). На интервью ждут: tracking, N+1, как писать эффективные запросы, migrations, когда уходить в raw SQL / Dapper.

### 12.1 Что это и зачем (30 сек)

> EF Core — ORM для .NET: мапит классы на таблицы, LINQ → SQL, change tracking, migrations. Ускоряет CRUD и эволюцию схемы. Цена — нужно понимать, какой SQL генерируется, иначе легко словить N+1 и лишний tracking на read-only сценариях.

### 12.2 DbContext и Unit of Work

`DbContext` ≈ unit of work + identity map на время запроса/scope.

```csharp
public class DealsDbContext : DbContext
{
    public DbSet<Application> Applications => Set<Application>();
    public DbSet<PaymentSchedule> Schedules => Set<PaymentSchedule>();
}
```

В ASP.NET обычно: `AddDbContext` / `AddDbContextPool` со scoped lifetime — **один context на HTTP-request**, не singleton.

### 12.3 Change Tracking

По умолчанию загруженные сущности **отслеживаются**: EF запоминает original values и при `SaveChanges` генерирует UPDATE только для изменённых полей.

Состояния: `Added`, `Unchanged`, `Modified`, `Deleted`, `Detached`.

**Read-only / API read → отключай tracking:**

```csharp
var apps = await db.Applications
    .AsNoTracking()
    .Where(x => x.ClientId == clientId)
    .ToListAsync();
```

Зачем: меньше памяти и CPU, нет сюрпризов с «случайным» UPDATE.

**Фраза:** «Tracking нужен для write-пути; на запросах списка/отчёта — `AsNoTracking` или проекции в DTO».

### 12.4 N+1 — классика собеседования

```csharp
// ПЛОХО: 1 запрос на applications + N запросов на Items
var apps = await db.Applications.ToListAsync();
foreach (var a in apps)
{
    Console.WriteLine(a.Items.Count); // lazy loading или доп. запросы
}
```

Как лечить:

```csharp
// 1) Include / ThenInclude (осторожно с декартовым взрывом)
var apps = await db.Applications
    .AsNoTracking()
    .Include(a => a.Items)
    .Where(a => a.ClientId == id)
    .ToListAsync();

// 2) Проекция (часто лучше)
var apps = await db.Applications
    .AsNoTracking()
    .Where(a => a.ClientId == id)
    .Select(a => new AppDto
    {
        Id = a.Id,
        ItemCount = a.Items.Count
    })
    .ToListAsync();

// 3) Split queries при больших Include-графах (EF Core 5+)
.AsSplitQuery()
```

Как поймать: логирование SQL (`LogTo`, interceptor, `ToQueryString()`, MiniProfiler, APM).

### 12.5 Include vs Projection vs Explicit loading

| Подход | Когда |
|---|---|
| **Include** | Нужен полный граф сущностей для изменения |
| **Select DTO** | Read API — лучший default |
| **Explicit** `Entry(...).Collection.LoadAsync()` | Догрузить точечно |
| **Lazy loading** | В web API обычно **избегать** (скрытый N+1) |

### 12.6 Как EF генерирует SQL — на что смотреть

```csharp
var q = db.Applications
    .Where(x => x.Status == Status.New)
    .OrderByDescending(x => x.CreatedAt)
    .Take(50);

Console.WriteLine(q.ToQueryString()); // увидеть SQL до выполнения
```

Опасности:
- Клиентская оценка (`ClientEvaluation`) — часть фильтра в памяти (в современных EF чаще exception)
- `ToList()` слишком рано → потом фильтр в памяти
- Вызов произвольных C#-методов в LINQ, которые не транслируются

### 12.7 Raw SQL — когда и как

Когда ORM мешает:
- сложный отчёт / CTE / window functions
- тонкий план, который LINQ портит
- bulk update/delete миллионов строк
- хинты / специфичный Postgres SQL

```csharp
// сущности (tracking возможен)
var list = await db.Applications
    .FromSqlInterpolated($"SELECT * FROM applications WHERE client_id = {clientId}")
    .AsNoTracking()
    .ToListAsync();

// не сущности — чаще ADO/Dapper или:
await db.Database.ExecuteSqlInterpolatedAsync(
    $"UPDATE applications SET status = {status} WHERE id = {id}");
```

**Важно:** `FromSqlInterpolated` / параметры — защита от SQL injection; не склеивать строку руками.

Связка: **EF для домена/CRUD**, **Dapper/raw** для тяжёлых read/bulk — нормальный senior-подход.

### 12.8 Migrations

```bash
dotnet ef migrations add AddPaymentSchedule
dotnet ef database update
```

В микросервисах:
- миграции **в составе сервиса** (своя БД)
- apply: на старте (осторожно в prod) или **job/init container / pipeline step**
- `MigrateAsync()` в prod — осознанно (локи, права, zero-downtime)

**Фраза:** «Схема эволюционирует через EF migrations; накат — отдельным шагом CI/CD, не сюрпризом на всех репликах сразу».

### 12.8a Code First vs Database First

Оба — способы связать **модель в коде** и **схему в БД**. В EF Core это про то, **кто источник правды**.

#### Code First

Источник правды — **C# сущности + Fluent API**. Схему БД получаем **миграциями**.

```
классы → migration → SQL → Postgres
```

```csharp
builder.ToTable("applications");
builder.HasKey(x => x.Id);
builder.HasIndex(x => new { x.ClientId, x.CreatedAt });
```

```bash
dotnet ef migrations add AddPaymentSchedule
dotnet ef database update   # в prod лучше отдельным job/CI, не на всех репликах сразу
```

Плюсы: схема живёт в Git вместе с сервисом, code review DDL, database per service, эволюция по фичам.  
Минусы: легко забыть индекс/constraint, миграции на проде нужно катить осторожно.

**Для микросервисов с нуля — обычный выбор.** Persistence в Clean Architecture почти всегда Code First: модели в Domain, mapping/migrations в Persistence.

#### Database First (в EF — Scaffold)

Источник правды — **уже существующая БД**. Модели генерируют из схемы:

```bash
dotnet ef dbcontext scaffold "Host=...;Database=..." Npgsql.EntityFrameworkCore.PostgreSQL
```

Плюсы: legacy, DBA владеет схемой, отчётные БД, Oracle/старый SQL Server.  
Минусы: реген затирает ручные правки, домен подстраивается под таблицы, слабее ownership схемы у сервиса.

**Scaffolded / Database First** в современном EF Core — это не EDMX из старого EF6. EDMX почти не используют.

#### Что сказать на интервью

> Для нового микросервиса — Code First: сущности и Fluent API в репозитории сервиса, миграции — артефакт сервиса, накат из CI. Database First — когда БД уже есть (монолит, чужая схема, витрина DWH). Смешивать владение схемой между командами опасно: у каждого МС своя БД и свой способ эволюции.

**Model First** (UML → код+БД) могут спросить из старых учебников — на практике в .NET почти не встречается. Достаточно: «сейчас это Code First vs scaffold из существующей БД».

Коротко:

> REST — как клиент говорит с сервисом. CQRS — как внутри разделяем запись и чтение. Code First / DB First — кто владеет схемой: код или уже живая база.

### 12.9 Mapping и конфигурация

Предпочтительно Fluent API / `IEntityTypeConfiguration<T>`:

```csharp
builder.ToTable("applications");
builder.HasKey(x => x.Id);
builder.Property(x => x.Status).HasConversion<string>().HasMaxLength(32);
builder.HasIndex(x => new { x.ClientId, x.CreatedAt });
builder.HasQueryFilter(x => !x.IsDeleted); // soft delete — помнить про фильтры!
```

Global query filters удобны, но легко забыть при отчётах/интеграциях → `IgnoreQueryFilters()`.

### 12.10 Производительность — чеклист senior

1. `AsNoTracking` на read
2. Проекции вместо широких Include
3. Нет N+1 (логировать SQL в dev)
4. Пагинация `Skip/Take` ≈ OFFSET — для глубоких страниц лучше keyset (сырой SQL или аккуратный LINQ)
5. `SaveChanges` батчит изменения; для huge insert — bulk (extensions / `COPY` / raw)
6. Не держать долгий DbContext
7. Правильные индексы в БД (EF индекс в модели ≠ гарантия идеального плана)
8. Compiled queries — иногда для горячих путей
9. Connection pooling (Npgsql) + не открывать connection storm из k8s реплик (PgBouncer)

### 12.11 Транзакции

```csharp
await using var tx = await db.Database.BeginTransactionAsync();
// несколько SaveChanges / операций
await tx.CommitAsync();
```

Или `SaveChanges` один раз в конце use-case — часто достаточно.

Связка с Outbox: в одной транзакции БД пишем бизнес-данные + outbox-строку, потом publisher шлёт в Kafka.

### 12.12 Optimistic concurrency

```csharp
builder.Property(x => x.RowVersion).IsRowVersion(); // SQL Server
// Postgres часто: xmin или явный version/xmin token / bytea rowversion pattern
builder.Property(x => x.Version).IsConcurrencyToken();
```

При конфликте — `DbUpdateConcurrencyException` → reload/retry/сообщение пользователю.

### 12.13 Когда НЕ использовать EF (как единственный инструмент)

- Массовые ETL / миллионы строк
- Сверхкритичный SQL, который уже вылизан в `EXPLAIN`
- Простые микросервисы с 2–3 запросами — иногда Dapper достаточнее
- Hot path с микросекундными требованиями

**Не догма:** EF плох не сам по себе; плох «EF вслепую».

### 12.14 EF Core + PostgreSQL (Npgsql)

- Провайдер: `Npgsql.EntityFrameworkCore.PostgreSQL`
- JSONB: `OwnsOne` / `Property().HasColumnType("jsonb")`
- Batching, `RETURNING`, хорошая поддержка современных фич
- При проблемах смотри **реальный SQL** + `EXPLAIN` в Postgres

### 12.15 Связь с твоими кейсами

> В deals-сервисе типичный write-путь: загрузить заявку (tracking) → посчитать график → сохранить schedule + статус → `SaveChanges`. Для списков заявок в UI — `AsNoTracking` + DTO. Для тяжёлых отчётов/выборок в аналитику — не тащить через полный граф EF, а SQL/проекции или отдельный контур DWH.

### 12.16 Частые вопросы — короткие ответы

**Что такое change tracking?**  
EF следит за загруженными сущностями и генерирует INSERT/UPDATE/DELETE при SaveChanges.

**Зачем AsNoTracking?**  
Read-only быстрее и безопаснее: без снимков и случайных апдейтов.

**Что такое N+1?**  
1 запрос на список + по запросу на каждую связанную сущность. Лечится Include/проекцией/split query / запретом lazy.

**Include vs Select?**  
Include — граф сущностей; Select — только нужные поля в SQL, обычно лучше для API.

**Когда raw SQL?**  
Сложный SQL, bulk, когда LINQ генерирует плохой план.

**Как применять migrations в микросервисах?**  
На сервис своя БД; миграции артефакта сервиса; накат из CI/job, осторожно с параллельными репликами.

**EF vs Dapper?**  
EF — продуктивность + UoW + mapping; Dapper — тонкий и предсказуемый SQL. Часто вместе.

**Code First vs Database First?**  
Новый МС — Code First + migrations. Существующая/чужая БД — scaffold (DB First). Источник правды должен быть один.

### 12.17 Ответ 40 сек

> EF Core использую как основной ORM: LINQ, tracking на write, migrations. На чтении — AsNoTracking и проекции в DTO, чтобы не ловить N+1 и лишний overhead. SQL периодически смотрю через ToQueryString/логи; для сложных и bulk-операций ухожу в raw SQL или Dapper. С Postgres работаю через Npgsql, индексы и планы проверяю уже на стороне БД.

---


---

## 13. ELK / Jenkins / Linux

> В вакансии: ELK, Jenkins, Linux-среда. Для Senior .NET обычно хватает уверенного «пользователя»: что это, зачем, базовые команды/пайплайн, связка с микросервисами — не админ-экспертиза.

### 13.1 ELK (Elastic Stack)

**ELK** = **E**lasticsearch + **L**ogstash + **K**ibana.  
Часто говорят **EFK**: Elasticsearch + **Fluentd/Fluent Bit** + Kibana (в k8s чаще Fluent Bit, чем Logstash).

| Компонент | Роль |
|---|---|
| **Elasticsearch** | Поисковый движок / хранилище документов (логи как JSON-документы) |
| **Logstash** | Пайплайн обработки: принять → распарсить → обогатить → отправить в ES |
| **Kibana** | UI: поиск логов, дашборды, алерты |
| **Beats / Fluent Bit** | Лёгкие агенты на нодах/в pod’ах, которые **собирают** логи и шлют дальше |

#### Зачем в микросервисах

При 10+ сервисах и нескольких репликах `kubectl logs` / файлы на VM не масштабируются. Нужен **централизованный поиск**:

```
Pod/сервис → stdout / файл
  → Fluent Bit / Filebeat
  → (опционально Logstash)
  → Elasticsearch
  → Kibana (запрос по traceId, userId, service)
```

#### Типичные задачи .NET-инженера

1. Писать **структурированные логи** (Serilog → JSON), не строки «Error happened»
2. Прокидывать **correlation/trace id** между сервисами и в логи
3. В Kibana искать: `service: deals-api AND level: Error AND traceId: ...`
4. Не логировать секреты/PII
5. Понимать: логи ≠ метрики ≠ трейсы

#### ELK vs Grafana (у тебя в CV Grafana)

| | ELK/Kibana | Grafana (+Prometheus) |
|---|---|---|
| Главное | **Логи** (иногда ещё метрики в ES) | **Метрики**/дашборды (часто Prometheus) |
| Вопрос | «Почему упал заказ X?» | «Какой RPS/latency/CPU?» |
| На практике | Часто **оба**: метрики в Grafana, логи в ELK |

**Фраза на интервью:**  
> Grafana смотрел для метрик и bottlenecks. ELK/Kibana — для централизованных логов: найти ошибку по correlation id across сервисов. В .NET — структурированный logging (Serilog) в stdout, сборщик в кластере уносит в Elasticsearch.

#### Частые вопросы ELK

**Что такое ELK?**  
Стек централизованных логов: сбор → индексация в Elasticsearch → поиск в Kibana.

**Зачем не только файлы на сервере?**  
Много реплик/хостов; нужен единый поиск и ретеншн.

**Что логировать?**  
События бизнес/тех с контекстом (ids), уровень, без секретов; лучше JSON.

---

### 13.2 Jenkins

**Jenkins** — CI/CD сервер: автоматически собирает, тестирует, публикует и деплоит по пайплайну.

Связка с твоим опытом: в CV есть CI/CD; в вакансии явно Jenkins. Даже если был GitHub Actions/GitLab CI — модель та же.

#### Зачем

```
git push → Jenkins job/pipeline
  → restore + build
  → unit/integration tests
  → docker build + push
  → (NuGet publish для contracts)
  → deploy (k8s/Helm/SSH)
```

#### Declarative Pipeline (то, что ждут «видел»)

```groovy
pipeline {
  agent any
  stages {
    stage('Build') {
      steps {
        sh 'dotnet restore && dotnet build -c Release'
      }
    }
    stage('Test') {
      steps {
        sh 'dotnet test -c Release --no-build'
      }
    }
    stage('Publish image') {
      steps {
        sh 'docker build -t registry/deals-api:${GIT_COMMIT} .'
        sh 'docker push registry/deals-api:${GIT_COMMIT}'
      }
    }
    stage('Deploy') {
      steps {
        sh 'helm upgrade --install deals-api ./chart -n prod'
      }
    }
  }
}
```

Ключевые понятия:
- **Job / Pipeline** — сценарий сборки
- **Agent / node** — где выполняется (Jenkins agent с Docker/.NET SDK)
- **Stage / Step** — этапы
- **Credentials** — секреты не в репо
- **Webhook** из Git — запуск на push/PR
- **Artifacts** — nuget, test results, образ

#### NuGet contracts (из твоей истории)

Отдельный job/stage: `dotnet pack` → push в NuGet feed → сервисы подтягивают версию.  
Либо monorepo pipeline публикует пакеты при изменении `Contracts/`.

#### Jenkins vs другие

| | Jenkins | GitHub Actions / GitLab CI |
|---|---|---|
| Где живёт | Часто self-hosted в корпоративной сети | Ближе к git-хостингу |
| Плюс | Гибкость, плагины, on-prem | Проще YAML as code |
| Суть | Одна и та же идея CI/CD | |

**Фраза:**  
> Поднимал/поддерживал CI/CD: build, test, публикация артефактов (в т.ч. NuGet-контракты), сборка Docker-образов и выкат. В экосистеме вакансии это Jenkins; модель stages та же.

#### Частые вопросы Jenkins

**Что делает Jenkins у вас?**  
Собирает на push, гоняет тесты, публикует артефакты/образы, деплоит.

**Как хранить секреты?**  
Jenkins Credentials / vault, не в Jenkinsfile в открытом виде.

**Как откатить?**  
Предыдущий image tag + helm/kubectl rollout undo; pipeline отдельно на rollback или ручной job.

---

### 13.3 Linux (подробно)

Микросервисы, Docker и k8s почти всегда на Linux. Вакансия: «опыт работы в Linux-среде» — для .NET это уровень **уверенного пользователя/отладчика**, не kernel-админа.

#### 13.3.1 Зачем это .NET-инженеру

- Prod-образы ASP.NET — **Linux** (`mcr.microsoft.com/dotnet/aspnet:8.0`)
- В поде/VM нужно понять: жив ли процесс, слушает ли порт, что в логах, хватает ли CPU/RAM/диска
- Права на файлы, env, DNS до Postgres/Kafka — частые причины «у меня локально работает»
- CI-агенты Jenkins тоже часто Linux

**Фраза:**  
> Разрабатываю на Windows/macOS, но runtime и отладка prod — Linux: контейнеры, процессы, сеть, journalctl/kubectl logs, права и ресурсы.

#### 13.3.2 Как устроено (минимум модели)

```
User space:   dotnet / nginx / bash
     ↕
Kernel:       процессы, память, сеть, диски, права
     ↕
Hardware / VM / node k8s
```

Всё в Linux — **файл** (в т.ч. устройства, сокеты в `/proc`, `/sys`).  
Процесс = запущенная программа с PID, своей памятью, открытыми файлами/сокетами.

**Shell:** `bash` / `sh`. В тонких контейнерах часто только `sh` (нет bash).

#### 13.3.3 Файловая система и навигация

Важные пути:

| Путь | Что там |
|---|---|
| `/` | Корень |
| `/home/<user>` | Домашняя пользователя |
| `/etc` | Конфиги системы/сервисов |
| `/var/log` | Логи (если пишут на диск) |
| `/tmp` | Временное |
| `/proc` | Живое состояние ядра/процессов (не «настоящие» файлы на диске) |
| `/app` или `/publish` | Частый путь приложения в Docker |

Команды:
```bash
pwd                          # где я
ls -la                       # список, скрытые, права
cd /app
cat appsettings.json         # весь файл
less appsettings.json        # листать (q — выход)
head -n 50 file; tail -n 50 file
tail -f /var/log/app.log     # следить в реальном времени
mkdir -p /app/data
cp -r src dst; mv a b; rm -rf dir
find /app -name "*.dll"
grep -Rni "kafka" /app/config
du -sh /app/*                # размер каталогов
df -h                        # свободное место на томах
```

`grep` флаги: `-r` рекурсивно, `-n` номера строк, `-i` без регистра.

#### 13.3.4 Права доступа (часто сыпет на собесе и в prod)

`ls -l`:
```text
-rwxr-xr-x  1 app  app  1234 Jan 1 12:00 myapp
│└─┬─┘└─┬─┘└─┬─┘
│  │    │    └─ others
│  │    └────── group
│  └─────────── owner
└────────────── тип (- файл, d каталог, l ссылка)
```

`rwx` = read / write / execute.

```bash
chmod 755 script.sh          # rwxr-xr-x
chmod u+x run.sh             # добавить execute владельцу
chown app:app /app/data      # сменить владельца
id                           # кто я (uid/gid)
sudo <cmd>                   # от root (если разрешено)
```

В контейнерах сейчас часто **non-root**. Если volume смонтирован от root, а процесс uid=1000 — будет `Permission denied`. Это классика.

#### 13.3.5 Переменные окружения

В Linux/.NET конфиг часто из env (12-factor):

```bash
echo $ASPNETCORE_ENVIRONMENT
env | sort
export ConnectionStrings__Default="Host=..."
```

В Docker/k8s: `ENV` / ConfigMap / Secret → env процесса.  
Проверка внутри контейнера: `env` или `printenv`.

#### 13.3.6 Процессы и сигналы

```bash
ps aux | grep dotnet
ps -ef | grep deals
top                          # CPU/MEM live
htop                         # удобнее, если установлен
pgrep -a dotnet
kill -15 <pid>               # SIGTERM — корректное завершение (как хочет .NET)
kill -9 <pid>                # SIGKILL — сразу убить (только если завис)
```

| Сигнал | Смысл |
|---|---|
| **SIGTERM (15)** | «Завершись нормально» — k8s шлёт при остановке pod |
| **SIGKILL (9)** | Убить без cleanup |
| **SIGINT (2)** | Ctrl+C |

**Связь с k8s:** при stop pod получает SIGTERM → `Stopping` в ASP.NET → ждём `terminationGracePeriodSeconds` → потом SIGKILL.

Потоки/нагрузка:
```bash
free -h                      # RAM + swap
uptime                       # load average
```

Load average — не «% CPU», а очередь runnable-процессов (1 / 5 / 15 мин). На 4 CPU load ~4 = «забито».

#### 13.3.7 Сеть

```bash
curl -i http://127.0.0.1:8080/health
curl -sf http://orders-api/health   # -f: fail на HTTP error
ss -tlnp                             # TCP listen + process
# State Recv-Q Send-Q Local Address:Port  Peer  Process
lsof -i :8080                        # кто держит порт (если есть lsof)
ping -c 3 postgres.prod.svc
dig orders-api.prod.svc.cluster.local
nslookup kafka
```

`ss` заменил устаревший `netstat` во многих дистрибутивах.

Типичные проверки связности из пода:
```bash
# есть ли DNS имя зависимости
getent hosts postgres
# открывается ли порт
nc -zv postgres 5432          # если netcat есть
```

Firewall (знать на уровне «существует»): `iptables`/`nftables`, в облаке ещё Security Groups — «порт закрыт снаружи» ≠ «процесс не слушает».

#### 13.3.8 Логи и journald

**Приложение в VM (systemd):**
```bash
systemctl status myapi
systemctl start|stop|restart myapi
systemctl enable myapi           # автозапуск
journalctl -u myapi -n 100 --no-pager
journalctl -u myapi -f           # follow
journalctl -u myapi --since "1 hour ago"
```

**Файлы:**
```bash
tail -f /var/log/syslog
tail -f /var/log/myapi/app.log
```

**Контейнер / k8s:** логи пишут в **stdout/stderr** → runtime собирает → `docker logs` / `kubectl logs`.  
На node они лежат у container runtime; руками в `/var/log/pods/...` лезут реже.

#### 13.3.9 Диск и inode

```bash
df -h                            # место по filesystem
df -i                            # inode — «много мелких файлов» тоже может кончиться
du -sh /*  2>/dev/null | sort -h
```

Сервис «внезапно» падает: часто **диск 100%** (логи, temp, Docker layers).  
В k8s — ещё emptyDir/ephemeral storage limits.

#### 13.3.10 Пайпы, редиректы, exit codes (база shell)

```bash
cmd1 | cmd2                      # stdout cmd1 → stdin cmd2
cmd > out.txt                    # перезаписать
cmd >> out.txt                   # дописать
cmd 2> err.txt                   # stderr
cmd >/dev/null 2>&1              # выбросить всё
echo $?                          # код выхода предыдущей команды (0 = ok)
```

Это нужно, чтобы читать чужие скрипты в CI и one-liners в debug.

#### 13.3.11 Пакетные менеджеры

| Семейство | Команды |
|---|---|
| Debian/Ubuntu | `apt update`, `apt install -y curl` |
| RHEL/CentOS/Fedora | `yum` / `dnf install curl` |
| Alpine (часто в образах) | `apk add curl` |

В **prod-контейнере** часто нет `curl`/`ss` — либо multi-stage с tools, либо ephemeral debug container, либо ставить временно (в prod осторожно).

#### 13.3.12 Systemd unit (что такое сервис на VM)

Файл вроде `/etc/systemd/system/myapi.service`:
```ini
[Service]
WorkingDirectory=/opt/myapi
ExecStart=/usr/bin/dotnet /opt/myapi/MyApi.dll
Restart=always
Environment=ASPNETCORE_ENVIRONMENT=Production
```

```bash
systemctl daemon-reload
systemctl restart myapi
```

В k8s вместо unit — Deployment; идея та же: «как запустить и перезапустить процесс».

#### 13.3.13 Docker на Linux (связка с приложением)

```bash
docker ps -a
docker logs -f --tail 200 myapi
docker exec -it myapi sh         # зайти внутрь
docker inspect myapi             # IP, env, mounts
docker stats
docker build -t myapi:1 .
docker run --rm -p 8080:8080 -e ASPNETCORE_ENVIRONMENT=Development myapi:1
```

Образ Linux ≠ Windows container. На Mac/Windows Docker Desktop крутит Linux VM под капотом.

#### 13.3.14 kubectl как «Linux remote» (частый рабочий режим)

```bash
kubectl get pods -n prod
kubectl describe pod deals-api-xxx
kubectl logs -f deploy/deals-api -n prod
kubectl exec -it deploy/deals-api -n prod -- sh
kubectl top pod -n prod          # CPU/mem, если metrics-server есть
```

Внутри пода — те же `ps`, `curl`, `env`, если бинарники есть в образе.

#### 13.3.15 Типовые сценарии отладки (выучить как чеклист)

**A. Сервис не отвечает**
1. Процесс/pod Running? `ps` / `kubectl get pods`
2. Порт слушает? `ss -tlnp` + `curl localhost:8080/health`
3. Логи: exception при старте (конфиг, миграции, DNS)
4. Ресурсы: OOMKilled? `describe pod`, `free`, `df`
5. Зависимость: Postgres/Kafka резолвятся и пускают?

**B. Permission denied на файл/volume**  
`ls -la`, сравнить uid процесса (`id`) с владельцем файлов; поправить `chown` или securityContext.

**C. «Работает локально, в Linux-контейнере нет»**  
Частые причины: case-sensitive FS (`AppSettings.json` vs `appsettings.json`), неправильный путь, CRLF в скриптах, missing env, timezone, зависимость от Windows-only path.

**D. Высокий CPU**  
`top`, какой PID; потом уже application profiling / метрики Grafana.

**E. Диск полный**  
`df -h`, `du -sh`, ротация логов, чистка Docker (`docker system df` — осторожно в prod).

#### 13.3.16 .NET-специфика на Linux

- Слушать порт: в контейнерах часто `ASPNETCORE_URLS=http://+:8080`
- Cultures/ICU, время: `TZ=Europe/Warsaw`
- HTTPS сертификаты — отдельные volume/secrets
- Native deps редко, но бывают
- Dump/trace: `dotnet-dump`, `dotnet-counters` — если tools есть в образе или sidecar

#### 13.3.17 Что сказать на интервью (40–60 сек)

> С Linux работаю как с runtime-средой сервисов: контейнеры и отладка на VM/в поде. Уверенно: файловая система и права, процессы и сигналы (SIGTERM при деплое), сеть (`ss`, `curl`, DNS), ресурсы (`df`, `free`, `top`), логи через `journalctl`/`kubectl logs`. Типовой разбор инцидента: жив ли процесс → health/порт → логи → CPU/RAM/диск → доступность зависимостей. Prod ASP.NET у нас на Linux-образах; конфиг через env.

#### 13.3.18 Частые вопросы — короткие ответы

**Чем Linux отличается для .NET-разработчика?**  
Prod почти всегда Linux-контейнеры; case-sensitive FS; другой способ сервисов (systemd/k8s), логи в stdout/journald.

**SIGTERM vs SIGKILL?**  
15 — мягкая остановка с cleanup; 9 — убить сразу.

**Как найти, кто слушает 8080?**  
`ss -tlnp | grep 8080` или `lsof -i :8080`.

**Как смотреть логи сервиса на VM?**  
`journalctl -u <service> -f`.

**Почему в контейнере Permission denied?**  
Процесс не root, файлы/volume принадлежат другому uid.

**Load average — это что?**  
Средняя длина очереди процессов, желающих CPU; сравнивай с числом ядер.

**Как проверить доступ до БД из пода?**  
DNS (`getent hosts`), порт (`nc`/`curl` если postgres-protocol иначе nc), потом connection string/логи приложения.

#### 13.3.19 Мини-шпаргалка «на один экран»

```bash
# кто/где
id; pwd; ls -la; env | sort

# процесс и ресурсы
ps aux | grep -i dotnet
top; free -h; df -h

# сеть
ss -tlnp; curl -i http://127.0.0.1:8080/health

# логи
journalctl -u myapi -n 100 --no-pager
kubectl logs -f deploy/myapi -n prod

# внутрь контейнера
docker exec -it myapi sh
kubectl exec -it deploy/myapi -n prod -- sh
```

---

### 13.4 Как связать три темы одной картиной

```
Developer git push
  → Jenkins: build/test/docker/nuget/deploy
  → Linux nodes / k8s
  → приложение пишет JSON-логи в stdout
  → Fluent Bit → Elasticsearch
  → инженер ищет в Kibana + смотрит Grafana-метрики
```

**30 сек на все три:**  
> Linux — среда runtime (контейнеры/VM): процессы, сеть, логи. Jenkins — CI/CD: от коммита до образа и деплоя. ELK — централизованные логи для расследования инцидентов между микросервисами. Метрики у меня чаще через Grafana; логи — через ELK-стек.

### 13.5 Честные формулировки под твой CV

- **Grafana есть** → метрики/прод bottlenecks  
- **ELK** → если не было: «работал со структурированными логами и централизованным поиском; готов закрыть gap по Kibana-запросам, концепцию ELK понимаю»  
- **Jenkins** → если был другой CI: «пайплайны строил; синтаксис Jenkinsfile читаю/пишу на declarative уровне»  
- **Linux** → Docker/k8s подразумевают; перечислить команды выше

---


---

## 14. Data Quality

> Вакансия прямо: «опыт реализации функционала контроля качества и валидации данных на наличие отклонений» + обмены сервисы ↔ DWH через Kafka/RabbitMQ.  
> Это не «поставить NOT NULL в таблице», а **системный контроль**, что данные полные, согласованные, вовремя и без аномалий — особенно на границах интеграций.

### 14.1 Что такое Data Quality (30 сек)

> Data Quality — степень пригодности данных для использования: бизнес-операций и аналитики. Контролируем правила (валидность, полнота, уникальность, согласованность, свежесть) и **отклонения** от ожиданий: пропуски, дубли, скачки, рассинхрон между сервисом и DWH. При отклонениях — не «тихо проглотить», а reject / quarantine / алерт / reconciliation.

### 14.2 Измерения качества (фреймворк на интервью)

| Измерение | Вопрос | Пример |
|---|---|---|
| **Accuracy** | Верно ли значение? | Сумма графика = сумма платежей |
| **Completeness** | Все ли обязательные поля/события на месте? | У заявки есть clientId, productType |
| **Consistency** | Согласованы ли данные между системами? | Статус в deals-МС = статус в DWH |
| **Timeliness / Freshness** | Не устарели ли? | Событие доехало в DWH < N минут |
| **Uniqueness** | Нет ли дублей? | Один `applicationId` / один `eventId` |
| **Validity** | Соответствует ли формату/домену? | enum статуса, IBAN, дата не в будущем |
| **Integrity** | Ссылки/связи целы? | schedule ссылается на существующую заявку |

Запомни 4–5 слов — этого хватает для скрина.

### 14.3 Где контролировать качество (слои)

```
1. UI / API input validation          ← не пустить мусор
2. Domain rules в сервисе             ← бизнес-инварианты
3. DB constraints                     ← последний рубеж OLTP
4. Event contract (schema)            ← на выходе в Kafka/Rabbit
5. Consumer validation                ← на входе другого сервиса
6. DQ checks в пайплайне → DWH        ← batch/stream rules
7. Reconciliation / мониторинг        ← сравнение контуров + алерты
```

**Правило:** чем раньше поймал — тем дешевле. Но **на границе с DWH** проверки обязательны: туда стекаются данные из многих источников.

### 14.4 Валидация vs детекция отклонений

| | Validation (правила) | Anomaly / deviation detection |
|---|---|---|
| Суть | «Должно удовлетворять контракту» | «Выглядит ненормально относительно базы/истории» |
| Пример | `amount > 0`, обязательные поля | Сегодня заявок 0 при обычных 10k; сумма ×100 |
| Реакция | 400 / DLQ / reject | Алерт, карантин, ручной разбор |

Вакансия просит **оба**: валидацию **и** отклонения.

### 14.5 Практические техники

#### A. Input / domain validation
- FluentValidation / DataAnnotations на API
- Инварианты домена: нельзя посчитать график без ставки/срока
- Типизация вместо «магических строк»

#### B. DB constraints (OLTP)
```sql
CHECK (amount > 0),
UNIQUE (application_id),
FOREIGN KEY ...,
NOT NULL
```
Constraints — не замена бизнес-валидации, а страховка.

#### C. Контракты событий (Kafka)
- Versioned schema (NuGet contracts / Avro / Json Schema / Schema Registry)
- Обязательные поля, совместимость (backward/forward)
- `eventId`, `occurredAt`, `aggregateId` всегда

#### D. Idempotency / дедуп
- Inbox по `eventId`
- Natural key upsert в DWH (`application_id`)
- Иначе «качество» убивают дубли at-least-once доставки

#### E. Dead Letter / Quarantine
- Невалидное сообщение → DLQ / quarantine-таблица, **не** ломает весь пайплайн
- Алерт + возможность replay после фикса

#### F. Data quality checks в пайплайне (типично перед/в DWH)
Примеры правил:
- `% null` в обязательном поле < threshold
- row count сегодня ≈ вчера ± X%
- сумма `amount` по источнику = сумме в staging
- нет статусов вне enum
- freshness: `max(loaded_at) > now() - interval '30 minutes'`
- referential: все `deal_id` из фактов есть в измерении deals

Инструменты (знать названия): Great Expectations, Deequ, dbt tests, custom SQL jobs, Kafka Streams/ksqlDB rules — в .NET часто **свои workers + SQL checks + метрики**.

#### G. Reconciliation (сверка)
Периодически сравниваем контуры:
```
count/sum по applications в OLTP (deals DB)
  vs
count/sum в staging/DWH за тот же период
```
Расхождение → инцидент DQ, не «ну потом».

#### H. Аудит и lineage (кратко)
Откуда запись, каким event’ом пришла, какой version контракта — помогает разбирать отклонения.

### 14.6 Поток «сервис → брокер → DWH» с DQ

```
Deals MS:
  validate domain
  save OLTP
  publish event (schema + eventId)
        ↓
Kafka
        ↓
Loader / consumer:
  schema validate
  idempotent upsert
  business DQ rules
  on fail → DLQ + metric
        ↓
Staging / DWH
        ↓
Scheduled DQ jobs + reconciliation
  → Grafana/alert / Kibana
```

Связь с твоим кейсом (UI → таблица → отдельная БД → DWH):
```
После ручной обработки:
  1) валидация «запись готова к отчётности»
  2) запись в operational/staging table
  3) DQ: обязательные поля, статус в допустимом наборе, нет дубля business key
  4) DWH забирает только «прошедшие» / или забирает всё + карантин по флагу
  5) сверка количества обработанных за день vs ушедших в DWH
```

Если позже Kafka: те же проверки, только триггер — событие, не batch pull.

### 14.7 Какие «отклонения» ловят чаще всего

1. **Дубли** событий/строк  
2. **Пропуски** (событие потеряли / late data)  
3. **Out-of-order** (сначала Calculated, потом Created)  
4. **Schema drift** (новое поле / переименовали без версии)  
5. **Semantic drift** (статус `Done` раньше ≠ сейчас)  
6. **Spike/drop** объёма  
7. **Orphans** — дочерние без родителя  
8. **Несходимость сумм** OLTP vs DWH  

### 14.8 Метрики и алерты (что показать зрелость)

- `dq_validation_fail_total{rule=...}`
- `dq_dlq_depth`
- `dq_freshness_lag_seconds`
- `dq_reconciliation_diff{entity=applications}`
- доля карантина / reject rate

Алерт: не только «сервис 500», но и «в DWH 0 строк за час в рабочее время».

### 14.9 Роли: что делает .NET-инженер vs data-команда

| .NET / сервисная команда | Data / DWH |
|---|---|
| Валидация API/домена | Витрины, бизнес-DQ на складе |
| Качественные события + schema | Batch tests, warehouse rules |
| Idempotency, DLQ consumer | Reconciliation отчёты |
| Не слать мусор наружу | Не принимать мусор внутрь |

На интервью полезно сказать: **качество — ответственность на обеих сторонах контракта**.

### 14.10 Как связать с твоим опытом (формулировки)

**Deals / кредитные заявки:**  
> Считали график только при валидном наборе входных параметров по типу заявки; невалидный flow не пускали в расчёт. Контракты сообщений — versioned NuGet. На приёме событий — идемпотентность, чтобы дубли не портили данные.

**UI-сервис → отдельная БД → DWH:**  
> После обработки пользователем данные проходили проверки готовности (обязательные поля, допустимые статусы) и только тогда попадали в контур, откуда DWH читает. Это отделяло «черновик/в работе» от «пригодно для отчётности». Сверки/мониторинг объёмов — контроль отклонений.

**Fraud/risk (Andersen):**  
> Близкий опыт: скоринг/правила на отклонениях в финансовых потоках — другая доменная ось, но та же идея threshold + реакция на anomaly.

Не приписывай Great Expectations, если не было — говори правилами, SQL-проверками, валидаторами, DLQ, сверками.

### 14.11 Мини-дизайн на вопрос «как бы сделал DQ для заявок в DWH?»

1. Контракт события `ApplicationReadyForDwh` + schema  
2. Producer: валидация + outbox  
3. Consumer: schema + upsert по `application_id` + inbox  
4. Правила: NOT NULL business keys, enum status, amount > 0, schedule sum invariant  
5. Fail → DLQ + метрика  
6. Каждый час: reconciliation count/sum OLTP vs DWH  
7. Freshness alert по lag  
8. Дашборд DQ в Grafana + лог причины reject в ELK  

### 14.12 Частые вопросы — короткие ответы

**Что такое data quality?**  
Пригодность данных: полнота, корректность, согласованность, уникальность, свежесть.

**Где проверять?**  
На входе сервиса, в домене, в БД, на событии, в consumer/DWH и сверкой между контурами.

**Что делать с плохой записью?**  
Не молча чинить «как получится» в проде без следа: reject/DLQ/quarantine + алерт + возможность replay.

**Чем DQ отличается от обычной валидации API?**  
API — локальный запрос; DQ ещё про потоки, дубли, лаг, согласованность систем и аномалии объёма.

**Как поймать потерю сообщений в Kafka?**  
Idempotent consumers + lag/freshness metrics + reconciliation с источником + DLQ monitoring (и outbox на publish).

**At-least-once и качество?**  
Дубли портят uniqueness → дедуп по eventId/business key обязателен.

### 14.13 Ответ 40 сек

> Data quality — контроль, что данные полные, валидные, уникальные и согласованные между сервисом и DWH. Делаю это слоями: валидация на входе и в домене, constraints в БД, контракты событий, проверки на consumer с DLQ для брака, плюс сверки и мониторинг freshness/объёмов для ловли отклонений. Цель — не допустить, чтобы мусор или тихие потери доехали до отчётности.

---


---

## 15. Mock interview

> Цель: прогнать сценарий как на техскрине под вакансию (.NET, микросервисы, Kafka/Rabbit, Postgres, EF, Docker/k8s, DQ/DWH, AI plus).  
> Режим: сначала сам по таймеру с эталонами ниже; затем live с интервьюером (чат/друг).

### 15.1 Формат (рекомендуемый)

| Блок | Время | Что проверяют |
|---|---|---|
| Intro + pitch | 5 мин | Кто ты, fit |
| Deep dive по опыту | 15–20 мин | STAR deals/монолит, Kafka, DWH |
| Техтеории | 20–25 мин | .NET, Postgres, EF, k8s, DQ |
| Mini system design | 20–25 мин | сервисы → Kafka → DWH |
| Вопросы кандидата | 5 мин | Зрелость |

Общий dry-run: **60–75 мин**.

### 15.2 Правила самопроверки

1. Ответ 30–90 сек, потом детали по запросу  
2. Сначала вывод, потом обоснование  
3. Не врать про стек; говорить trade-offs  
4. После каждого ответа: эталон → чего не хватило  
5. Записывать слабые места в changelog/TODO

### 15.3 Intro — твой pitch (эталон)

> Я Senior .NET инженер с 5+ годами в fintech. В Alfa вёл команду из 6, распиливал desktop/legacy-монолит на микросервисы; один из ключевых — сервис сделок: кредитные заявки, flow по типу, расчёт графиков, своя БД, обмен через SlimMessageBus/Kafka, контракты в NuGet. Есть опыт payment/fraud с RabbitMQ, оптимизации SQL, CI/CD/Docker. Активно использую AI в разработке. Интересна роль с интеграциями и потоками данных в DWH на современном стеке.

### 15.4 Блок A — опыт (вопросы + эталоны)

**A1. Расскажите про самый сложный сервис, который выносили из монолита.**  
→ STAR deals: WPF God classes → МС сделок, своя БД, flow по типу заявки, расчёт графиков, SMB + Kafka, NuGet contracts, strangler.

**A2. Почему микросервис, а не модуль в монолите?**  
→ Независимый релиз/scale, изоляция расчётного контура, тестируемость, ownership данных.

**A3. Как общались сервисы? Зачем SlimMessageBus поверх Kafka?**  
→ Kafka = транспорт (топики, CG, доставка). SMB = handlers/DI/DX в .NET. Не instead of.

**A4. Как обеспечивали порядок/целостность при нескольких репликах?**  
→ Key = applicationId/dealId → одна partition → один consumer в группе; idempotency; транзакции/optimistic concurrency в БД.

**A5. Как данные доходили до отчётности/DWH?**  
→ Либо отдельная БД-буфер после валидации готовности; либо event → consumer → staging/DWH. Сервис в DWH напрямую не пишет.

**A6. Что с AI на практике?**  
→ Конкретный кейс: тесты/рефакторинг/разбор legacy; review человеком; не слепой merge.

### 15.5 Блок B — техника (быстрые вопросы)

**B1. SOLID одним примером.**  
→ Платежные процессоры: Strategy + OCP + DIP; OrderService зависит от `IPaymentProcessor`.

**B2. N+1 в EF Core — что это и как лечить?**  
→ 1+N запросов; Include / лучше проекция DTO / AsNoTracking / запрет lazy.

**B3. MVCC и VACUUM в Postgres.**  
→ Версии строк → читатели/писатели; vacuum убирает мёртвые tuple, иначе bloat.

**B4. Почему OFFSET плох на больших страницах?**  
→ Скипает N строк дорого; keyset по `(created_at, id)`.

**B5. Outbox зачем?**  
→ Dual-write problem: БД+событие атомарно через outbox, потом publish в Kafka.

**B6. At-least-once vs exactly-once.**  
→ На практике at-least-once + идемпотентный consumer (inbox/upsert).

**B7. Deployment vs Pod vs Service в k8s.**  
→ Pod — инстанс; Deployment — реплики/rollout; Service — стабильный DNS/LB.

**B8. Readiness vs Liveness.**  
→ Ready: в балансировке; Live: не пора ли restart.

**B9. Data Quality — что проверяете перед DWH?**  
→ Validity/completeness/uniqueness; DLQ на брак; freshness; reconciliation count/sum с OLTP.

**B10. ELK vs Grafana.**  
→ Логи vs метрики; оба нужны.

**B11. Что такое REST и когда не REST?**  
→ Ресурсный HTTP API; immediate response. Async/fan-out — Kafka. Контроллер тонкий → Application.

**B12. CQRS?**  
→ Разные модели write/read. Не обязан быть ES и не обязан быть две БД. DWH — крайний read-side.

**B13. Code First vs DB First?**  
→ Новый МС — код + migrations. Живая/чужая БД — scaffold.

**B14. Какие слои в сервисе?**  
→ Clean Architecture: Domain/Application/Contracts в Core; Persistence + интеграции в Infrastructure; Web.API — вход. Зависимости внутрь.

### 15.6 Блок C — System design (главное задание)

**Задача:**  
Спроектировать контур: пользователь/оператор обрабатывает кредитные заявки; результат нужен в DWH для отчётности. Есть несколько микросервисов, нагрузка растёт, нужна валидация качества и устойчивость к дублям/потерям.

**Ожидаемый каркас ответа (15–20 мин):**

```
[UI / API Deals]
   validate + save OLTP (Postgres)
   write Outbox (same TX)
        ↓
[Outbox Publisher] → Kafka topic (key=applicationId)
        ↓
   ┌────┴────┐
[Docs/others] [DWH Loader]
                 validate schema
                 idempotent upsert → staging
                 fail → DLQ
                 ↓
               DWH
                 ↓
        DQ jobs: freshness, null%, reconciliation vs OLTP
        alerts → Grafana; details → ELK
```

Обязательно проговорить:
1. Границы сервисов + database per service  
2. Почему async (Kafka), не только REST  
3. Outbox / idempotency / DLQ  
4. DQ слоями  
5. Scale: replicas + partitions  
6. Deploy: Docker + k8s (Deployment/Service/probes)  
7. Наблюдаемость: logs/metrics/traces  

**Усложнения от интервьюера:**
- «События приходят out-of-order» → версионирование/агрегат, ignore stale  
- «DWH отстаёт на часы» → lag metrics, backpressure, scale loader, check consumer group  
- «Нужен exactly-once» → «эффективно: outbox + idempotent sink»  
- «Добавить новый тип заявки» → OCP: новый strategy/flow без ломки ядра  

### 15.7 Блок D — behavioral / soft

**D1. Конфликт в команде по архитектуре?**  
→ Факты/trade-offs/spike/ADR; не ego.

**D2. Как вели команду 6 человек?**  
→ Ownership, code review, стандарты, mentorship, delivery.

**D3. Ошибка в prod — что делали?**  
→ Detect → mitigate → RCA → fix + тест/алерт; без blame.

**D4. Почему хотите к нам?**  
→ Интеграции, event-driven, DWH, современный стек, AI as plus — связать с опытом.

### 15.8 Вопросы работодателю (возьми 3–4)

1. Как сейчас устроен поток в DWH — CDC, application events, batch?  
2. Кто владеет DQ-правилами — платформа или продуктовые команды?  
3. Какой стек брокеров в prod (Kafka/Rabbit) и кто администрирует?  
4. Как выглядит on-call и метрики успеха команды?  
5. Где AI уже применяется у вас в SDLC?  

### 15.9 Чеклист оценки (сам себе 1–5)

| Критерий | Оценка |
|---|---|
| Pitch чёткий | /5 |
| STAR deals с Kafka/SMB | /5 |
| Postgres/EF уверенность | /5 |
| k8s базовые объекты | /5 |
| DQ + DWH связка | /5 |
| System design структура | /5 |
| Честность по gaps (k8s depth и т.д.) | /5 |
| Вопросы работодателю | /5 |

Слабые ≤3 — повторить соответствующий § конспекта.

### 15.10 Скрипт live mock (для интервьюера)

1. «Расскажите о себе»  
2. «Разберите вынос сервиса сделок»  
3. «Почему Kafka и как порядок?»  
4. «EF N+1 + AsNoTracking»  
5. «MVCC/VACUUM»  
6. «Нарисуйте путь в DWH с DQ»  
7. «k8s: как выкатите deals-api на 3 реплики»  
8. «Вопросы ко мне»

Стоп-слова кандидата (минус): «ну это стандартно», «Kafka для всего», «exactly-once из коробки без оговорок», выдуманный admin etcd.

### 15.11 Мини-mock на 20 минут (если мало времени)

1. Pitch (1 мин)  
2. STAR deals (3 мин)  
3. SMB vs Kafka (2 мин)  
4. Outbox + DQ (3 мин)  
5. Postgres EXPLAIN/индекс (3 мин)  
6. k8s probes/replicas (3 мин)  
7. System design verbally 5 мин  

### 15.12 Статус темы

- [x] Скрипт и эталоны mock подготовлены  
- [ ] Прогнать **мини-mock 20 мин** вслух  
- [ ] Прогнать **полный mock 60 мин**  
- [ ] Зафиксировать слабые ответы и добить  

---


---

## 16. Kafka deeper

> Добивка Must-теории под вакансию. База уже есть в §5 (Outbox/CDC) и в STAR deals. Здесь — то, что спрашивают на mid/senior скрине: внутренности, семантика, масштаб, связка с DWH.

### 16.1 Что такое Kafka (30 сек)

> Kafka — распределённый **лог событий** (commit log): producers пишут в **topics**, messages хранятся на диске с retention, consumers читают в своём темпе. Сильна в high-throughput, fan-out многих подписчиков, replay и масштабе через **partitions**.

Не очередь «удалили после чтения» как классический MQ по умолчанию — а **лог, который можно перечитывать**.

### 16.2 Topic, partition, offset, key

```
Topic: deals.application.events
  Partition 0: [msg0][msg1][msg2] ...   ← упорядоченный лог
  Partition 1: [msg0][msg1] ...
  Partition 2: ...
```

| Понятие | Смысл |
|---|---|
| **Topic** | Именованный поток событий |
| **Partition** | Шард топика; **внутри partition порядок гарантирован** |
| **Offset** | Позиция сообщения в partition |
| **Key** | Определяет partition (hash); для порядка по сущности — `applicationId` |
| **Broker** | Узел кластера Kafka |
| **Replication** | Копии partition на других broker’ах (отказоустойчивость) |

**Правило порядка:**  
глобальный порядок по всему топику — нет (если partitions > 1).  
Порядок по ключу сущности — да, если один key → одна partition.

### 16.3 Producer

```
app → producer.send(topic, key, value)
```

Важные настройки (идеи, не зубрите все имена вслепую):
- **acks=all** — ждать записи в ISR (надёжнее)
- **idempotent producer** — меньше дублей при retry producer’а
- сериализация: JSON / Avro / Protobuf
- размер batch, linger — throughput vs latency

Ошибки: retry, но тогда на consumer нужна идемпотентность всё равно.

### 16.4 Consumer Group

```
Topic (3 partitions)
Consumer Group "dwh-loader"
  instance A → P0
  instance B → P1
  instance C → P2
```

Правила:
- В **одной group** каждая partition достаётся **максимум одному** consumer’у
- Масштаб group ≈ число partitions (лишние инстансы будут простаивать)
- **Разные groups** независимо читают один топик (fan-out: DWH + notifications + fraud)

**Rebalance:** когда consumer добавился/умер — partitions переназначаются. Во время rebalance возможны паузы и повторная обработки → снова идемпотентность.

**Commit offset:**
- auto-commit — проще, риск потерять/повторить при неаккуратном порядке
- manual commit **после** успешной обработки — привычный паттерн at-least-once

### 16.5 Семантика доставки

| Семантика | Смысл | Практика |
|---|---|---|
| **At-most-once** | Могу потерять, без дублей | Редко для критичных данных |
| **At-least-once** | Не потеряю, будут дубли | **Стандарт**; + idempotent consumer |
| **Exactly-once** | Ровно один эффект | Сложно end-to-end; часто = at-least-once + идемпотентный sink / transactional API в узких сценариях |

**Фраза на интервью:**  
> В интеграциях с DWH проектирую at-least-once и делаю обработку идемпотентной: eventId inbox или upsert по business key.

### 16.6 Kafka vs RabbitMQ (у тебя оба в опыте)

| | Kafka | RabbitMQ |
|---|---|---|
| Модель | Distributed log | Message broker (очереди/exchanges) |
| Replay | Да, по retention | Обычно сообщение ушло из очереди |
| Fan-out | Много consumer groups на топик | Exchange (fanout/topic) → queues |
| Throughput | Очень высокий, большие логи | Отличен для task queues, routing |
| Порядок | Внутри partition | В пределах queue (с оговорками prefetch/concurrency) |
| Типичный кейс | Event streaming, CDC, DWH feed | Команды, jobs, request workflows |

**Фраза:**  
> Kafka — для event streams и аналитического/интеграционного bus. Rabbit — для рабочих очередей и гибкого routing. На deals/DWH-потоках чаще Kafka; на async задачах payments — Rabbit.

### 16.7 Schema / контракты

Без контракта consumer ломается молча.

Варианты:
- Versioned **NuGet** DTO (твой кейс)
- **Schema Registry** + Avro/Protobuf (часто в Kafka-экосистеме)
- Правило совместимости: backward / forward

В событии всегда полезны: `eventId`, `eventType`, `occurredAt`, `aggregateId`, `version`.

### 16.8 Retry и DLQ

```
Main topic → consumer fail
  → retry (ограниченно, backoff)
  → DLQ topic
  → алерт + ручной/авто replay
```

Не ретраить бесконечно poison message — заблокируешь partition (особенно если один поток обработки).

### 16.9 Outbox / CDC → Kafka → DWH (сборная картина)

**Application path:**
```
TX: update + outbox
Publisher → Kafka
Loader: validate + upsert staging/DWH
```

**CDC path:**
```
DB WAL → Debezium → Kafka → Loader → DWH
```

| | Outbox | CDC |
|---|---|---|
| Событие | Доменное (`ScheduleCalculated`) | Техническое row change |
| Контроль | Явный в коде | Авто из таблицы |
| Когда | Бизнес-интеграции | Зеркалирование таблиц / legacy |

### 16.10 Lag и операционный мониторинг

- **Consumer lag** — насколько consumer отстаёт от конца лога (кри метрика)
- Если lag растёт: scale consumers (до #partitions), ускорить обработку, проверить DB sink, poison messages
- Алерт: lag > threshold / freshness DQ

### 16.11 Идемпотентность consumer (повтор)

```csharp
// псевдологика
if (await inbox.ExistsAsync(eventId)) return;
await using var tx = ...
await ApplyBusinessAsync(...);
await inbox.AddAsync(eventId);
await tx.CommitAsync();
// затем commit Kafka offset
```

Или натурально: `INSERT ... ON CONFLICT (application_id) DO UPDATE` при условии версии/`occurredAt`.

### 16.12 Compacted topics (кратко)

`cleanup.policy=compact` — хранит последний message per key (как snapshot).  
Полезно для changelog/состояний; для «всех событий истории» — обычный delete retention.

### 16.13 Типичные грабли

1. Ключ не задали → порядок по сущности пропал  
2. Partitions = 1 → нечего масштабировать  
3. Partitions = 100 при 2 consumers → ok, но лишний overhead без нужды  
4. Долгая обработка + auto-commit → потери/дубли  
5. Shared mutable state между consumers без БД  
6. Большой payload в Kafka вместо claim-check (ссылка на storage)  
7. Один «божественный» топик на всё без схем  

### 16.14 Связка с твоим deals STAR

> Заявка публиковалась с ключом id заявки в Kafka (через SlimMessageBus). Deals-сервис в consumer group обрабатывал flow по типу, писал в свою БД, публиковал результат расчёта. Несколько инстансов масштабировали обработку; порядок внутри заявки сохранялся partition’ом. Для DWH/документов — отдельные consumers на событиях результата.

### 16.15 FAQ — короткие ответы

**Зачем partitions?**  
Параллелизм и масштаб; порядок внутри partition.

**Как выбрать число partitions?**  
От целевого parallelism и throughput; менять потом больно (увеличивать можно, уменьшить почти нет).

**Что будет, если consumer упал?**  
Group rebalance; другой consumer продолжит с committed offset (возможен reprocess → idempotency).

**Можно ли удалить сообщение из середины?**  
Практически нет; retention/compaction, не random delete.

**Kafka гарантирует exactly-once в DWH?**  
Не магически end-to-end. Строим эффективный exactly-once через идемпотентный upsert + аккуратный publish (outbox).

**Чем consumer group отличается от pub-sub?**  
Несколько groups = pub-sub. Одна group = competing consumers (деление partitions).

### 16.16 Ответ 45 сек

> Kafka — распределённый лог: топик делится на partitions, порядок гарантирован внутри partition. Для порядка по заявке кладу id в key. Consumers в group масштабируются до числа partitions; разные groups независимо читают один поток. Доставка у нас at-least-once, поэтому consumer идемпотентный. В DWH данные уходят loader’ом с валидацией и upsert; брак — в DLQ; смотрим lag и freshness. SlimMessageBus — API в коде поверх этого транспорта.

---

## 17. Gaps к прокачке

> **Must-теория по вакансии: закрыта** (Postgres, EF, k8s, DQ, ELK/Jenkins/Linux, Kafka deeper). Дальше — проговорить вслух, добить STAR-шаблоны и mock (завтра).

### Статус подготовки (сводка)

| Блок | Статус | Комментарий |
|---|---|---|
| Pitch + архитектура МС | ✅ теория | Отрепетировать вслух |
| STAR: монолит → deals + SMB/Kafka | ✅ черновик | Дозаполнить шаблон (топики, ключ, метрики) |
| DWH / Outbox / CDC | ✅ теория | Нужен разбор на своём UI→DWH кейсе |
| GoF + SOLID | ✅ теория | Нужны квиз + разбор кода |
| k8s | ✅ теория | Нужна мини-практика yaml/kind |
| PostgreSQL | ✅ теория | Нужны упражнения EXPLAIN + отличия SS на языке |
| EF Core | ✅ теория | Нужен мини-квиз / разбор N+1 на коде |
| Kafka deeper | ✅ теория | Проговорить partitions/CG/at-least-once + DWH |
| Data quality | ✅ теория | Проговорить слойную схему + свой UI→DWH кейс |
| ELK / Jenkins / Linux | ✅ теория | Linux расширен подробно (§13.3); проговорить чеклист debug |
| Mock interview | ✅ материалы | Осталось прогнать вслух / live |
| Live coding / system design | ⚠️ практика | Каркас в §15.6; прогнать завтра на mock |
| REST / CQRS / слои / Code First | ✅ теория | §3 слои, §7 CQRS, §12.8a, §19 REST |

### Must (ещё закрыть)

- [x] PostgreSQL: отличия от SQL Server, индексы, EXPLAIN, MVCC, vacuum, партиции *(теория записана)*
- [x] EF Core: tracking, N+1, raw SQL, migrations, when not ORM *(теория записана)*
- [x] Kafka deeper: partitions, consumer groups, delivery semantics, schema registry, CDC→DWH *(теория записана)*
- [x] k8s basics: Deployment/Service/ConfigMap/Secret, probes, resources, yaml *(теория записана; нужна практика на minikube/kind)*
- [x] Data quality: validation, anomaly, DLQ, reconciliation с DWH *(теория записана)*
- [x] REST, CQRS, Code First/DB First, слои Clean Architecture *(теория записана)*

### Nice

- [x] ELK vs Grafana
- [x] Jenkins pipeline пример
- [x] Linux basics: процессы, сеть, journalctl, docker на Linux
- [ ] Поднять локально kind/minikube и задеплоить .NET API из `RefactoringExercise`

---

## 18. Черновик вопросов / TODO

### Приоритет 1 — gaps вакансии
- [x] Конспект + Q&A: **PostgreSQL**
- [x] Конспект + Q&A: **EF Core**
- [x] Углубить **Kafka** (partitions, keys, delivery, DLQ, CDC→DWH)
- [x] **Data quality / validation** под интеграции и DWH
- [x] Коротко: **ELK**, **Jenkins**, **Linux**
- [x] **REST**, **CQRS**, **Code First / DB First**, слои Clean Architecture

### Приоритет 2 — свои истории
- [ ] Заполнить шаблон STAR deals: транспорт, топики, ключ, документы, метрика
- [ ] Уточнить: k8s / OpenShift / Docker+VM на Alfa/Andersen
- [ ] Outbox vs CDC на примере UI-сервиса → БД → DWH
- [ ] STAR: AI / high-load SQL / payments+RabbitMQ

### Приоритет 3 — практика
- [ ] System design: сервисы → Kafka → DWH + валидация
- [ ] Saga на примере платежа/заявки
- [ ] SOLID-разбор `RefactoringExercise` + мини-квиз
- [ ] k8s-манифесты для demo API
- [x] Материалы mock interview (§15)
- [ ] Прогнать мини-mock 20 мин / полный 60 мин

### Приоритет 4 — soft
- [ ] Вопросы работодателю
- [ ] Лидство / Agile STAR
- [ ] Pitch на таймер 40 сек

---

## 19. REST API

> Вакансия: «разработка с нуля и поддержка API (REST)». Не путать с «REST = JSON». На скрине ждут: ресурсы, глаголы, коды, идемпотентность, версионирование, когда REST, а когда Kafka.

### 19.1 Что это (30 сек)

**REST** — стиль HTTP API: ресурсы по URL, действия — глаголами HTTP, клиент и сервер слабо связаны через контракт.

> REST — HTTP API вокруг ресурсов. URL — сущность, глагол — операция, ответ — JSON и код. Для deals: создать/получить заявку — REST, потому что нужен immediate response. Расчёт графика и fan-out в документы — Kafka: клиент не должен ждать весь pipeline.

### 19.2 Глаголы

| Глагол | Смысл | Пример |
|---|---|---|
| `GET` | прочитать, без побочных эффектов | `GET /deals/123` |
| `POST` | создать / запустить операцию | `POST /deals` |
| `PUT` | заменить целиком | `PUT /deals/123` |
| `PATCH` | изменить часть | `PATCH /deals/123` |
| `DELETE` | удалить | `DELETE /deals/123` |

### 19.3 Что ждут на senior-скрине

- **ресурс**, не RPC вида `/calculatePaymentSchedule`
- **статус-коды**: `200/201`, `400` валидация, `404`, `409` конфликт, `500`
- **идемпотентность**: повтор `GET/PUT/DELETE` безопасен; `POST` — нет, поэтому `Idempotency-Key` или бизнес-ключ
- **версионирование**: `/api/v1/...` или заголовок; breaking change — major
- **контракт**: OpenAPI/Swagger
- **stateless**: состояние не в сервере, а в токене/БД

В Clean Architecture контроллеры живут в `Web.API`: тонкий слой HTTP → command/query в Application. Тело запроса/ответа — из `Contracts`, не entity из Domain.

### 19.4 Поддержка API (как в вакансии)

Не только «написал контроллер», а как API живёт после релиза:

- не ломать контракт; deprecate поля, не удалять сразу
- semantic versioning / major на breaking
- логировать 4xx/5xx, корреляция `traceId`
- пагинация (`keyset`, не глубокий `OFFSET`)
- валидация на входе (FluentValidation / DataAnnotations) — первый слой DQ
- обратная совместимость потребителей (как с NuGet-контрактами событий)

### 19.5 REST vs Kafka

| | REST | Kafka |
|---|---|---|
| Когда | immediate response, запрос-ответ | async, fan-out, длинный workflow |
| Связанность | клиент знает URL сервиса | клиент знает топик/событие |
| Пример | `GET /deals/123`, создать заявку из UI | `payment-schedule.calculated` → документы |

Не «REST или Kafka на всё». Обычно оба: синхронный API снаружи, события между bounded contexts.

### 19.6 REST и CQRS

`POST/PUT` ≈ commands, `GET` ≈ queries. Разные модели: write — entity + tracking, read — DTO / `AsNoTracking`. Не обязательно разные хосты.

### 19.7 Чего не говорить

- «REST = JSON»
- «REST = любой HTTP» (SOAP тоже HTTP)
- «микросервисы общаются только REST» — тогда легко distributed monolith
- отдавать доменные entity как тело ответа

### 19.8 Ответ 40 сек

> REST — ресурсный HTTP API: URL, глагол, статус, JSON-контракт (OpenAPI). Пишу и поддерживаю: версионирование, идемпотентность POST, валидация, пагинация, не ломаем клиентов. Синхронные сценарии — REST; долгий расчёт и fan-out — Kafka. В сервисе контроллер тонкий: мапит HTTP в Application, домен наружу не светит.

### 19.9 Частые вопросы

**REST vs SOAP?**  
REST — ресурсы и HTTP-глаголы; SOAP — XML-конверт и RPC-операции. Сейчас в внутренних МС почти всегда REST + события.

**Идемпотентный POST?**  
Ключ идемпотентности или upsert по бизнес-ключу (`applicationId`), иначе ретрай создаст дубль.

**Как версионировать?**  
URL `/v1` проще для клиентов; header — гибче. Breaking = major. События — отдельно, backward compatible поля.

**Где авторизация?**  
Gateway/middleware в Web.API, не в Domain.

---

## Changelog


| Дата       | Что добавили                                                                                                               |
| ---------- | -------------------------------------------------------------------------------------------------------------------------- |
| 2026-08-05 | Старт: pitch, architecture answer, DWH, Kafka/CDC/Outbox, мой DWH-кейс, интеграционные паттерны, GoF, SOLID+паттерны, gaps |
| 2026-08-05 | Kubernetes: понятия, yaml, probes, релизы, как говорить про опыт, FAQ                                                      |
| 2026-08-05 | Replicas, целостность/порядок при параллельной обработке                                                                   |
| 2026-08-05 | STAR: desktop-монолит → МС сделок (SlimMessageBus, NuGet contracts)                                                        |
| 2026-08-05 | Как встроить Kafka в историю МС сделок (варианты A–D)                                                                      |
| 2026-08-05 | PostgreSQL: MVCC, vacuum, индексы, EXPLAIN, vs SQL Server, high-load                                                     |
| 2026-08-05 | Postgres квиз + keyset pagination (OFFSET)                                                                               |
| 2026-08-05 | EF Core: tracking, N+1, projections, raw SQL, migrations, Npgsql                                                           |
| 2026-08-05 | ELK / Jenkins / Linux шпаргалки                                                                                             |
| 2026-08-05 | Linux подробно: FS, права, процессы, сеть, systemd, debug-чеклисты                                                          |
| 2026-08-05 | Data Quality: измерения, слои, DLQ, reconciliation, DWH                                                                     |
| 2026-08-05 | Mock interview: скрипт, эталоны, system design, чеклист                                                                     |
| 2026-08-05 | Kafka deeper: partitions, CG, delivery, vs Rabbit, DWH/DLQ                                                                  |
| 2026-08-14 | REST API; CQRS подробно; Code First vs Database First; слои сервиса (Clean Architecture)                                    |


