# Architecture — Finance AI Manager

## System Layers

```
┌─────────────────────────────────────────────────────────────┐
│  UI Layer (CustomTkinter)                                   │
│  Views consume services only — no business logic            │
├─────────────────────────────────────────────────────────────┤
│  Service Layer                                              │
│  TransactionService, BudgetService, AnalyticsService,     │
│  DashboardService, MLService, AIAssistantService            │
├─────────────────────────────────────────────────────────────┤
│  Intelligence Layer                                         │
│  ┌─────────────────┐  ┌─────────────────┐                  │
│  │ Analytics       │  │ ML Engine       │                  │
│  │ (Pandas cache)  │  │ (sklearn)       │                  │
│  └────────┬────────┘  └────────┬────────┘                  │
│           │                     │                           │
│           └──────────┬──────────┘                           │
│                      ▼                                      │
│           ┌─────────────────┐                             │
│           │ AI Assistant    │                             │
│           │ (LLM + Context) │                             │
│           └─────────────────┘                             │
├─────────────────────────────────────────────────────────────┤
│  Repository Layer (SQLite queries, parameterized)           │
├─────────────────────────────────────────────────────────────┤
│  Database Layer (SQLite, migrations v1–v4, backup/restore)  │
└─────────────────────────────────────────────────────────────┘
```

## Dependency Rules

| Layer | May access | Must NOT access |
|-------|-----------|-----------------|
| UI | Services | Database, ML models, LLM API |
| Services | Repositories, ML, AI, Analytics | UI widgets |
| ML | AnalyticsService DataFrames | SQLite directly |
| AI | AnalyticsService snapshots | SQLite, ML training |
| Repository | DatabaseManager | Services, UI |

## Analytics Pipeline

1. `AnalyticsRepository.fetch_transactions_dataset()` loads rows once
2. `AnalyticsService` caches Pandas DataFrames in memory
3. `get_snapshot()` computes KPIs, growth, budget analysis
4. Cache invalidated via `ServiceContainer.notify_data_changed()`

## ML Pipeline

1. `MLPipeline.generate_report()` fetches data from `AnalyticsService`
2. `FeatureEngineering` builds time/financial/behavioral features
3. `ForecastingService` trains best model (80/20 split), persists via joblib
4. `AnomalyDetectionService` runs Isolation Forest + Z-score
5. `CategorizationModel` trains TF-IDF + classifier on descriptions
6. `MLInsightsGenerator` produces rule-based insights (no LLM)

## AI Pipeline

1. `AIContextBuilder` converts `AnalyticsSnapshot` → compact JSON
2. Context never includes raw database rows
3. `LLMService` streams OpenAI-compatible API responses
4. `AIAssistantService` orchestrates modes, session cache, chat history
5. `fallback.py` provides offline responses from analytics context

## Caching Strategy

| Component | Cache | Invalidation |
|-----------|-------|--------------|
| Analytics DataFrames | In-memory | `invalidate_cache()` |
| Analytics snapshots | Dict by filter key | Data change |
| ML models | joblib files + memory | Retrain / data change |
| ML reports | Session cache | Data change |
| AI responses | Session cache | Data change |
| UI views | Lazy instantiation | App restart |

## Error Handling

- `GlobalErrorHandler` maps exceptions → user messages
- Backend errors logged to rotating `data/logs/financeai.log`
- ML failures → graceful skip with warnings
- LLM failures → retry + offline fallback

## Database

- SQLite with foreign keys enforced
- Schema version 4 (budgets month/year model)
- Indexes on transactions (date, category, type) and budgets (period)
- Backup via SQLite backup API → `data/backups/`

## Configuration

Loaded from `config/app_settings.json` + environment variables:

- `OPENAI_API_KEY` — LLM authentication
- `OPENAI_BASE_URL` — API endpoint (default: AvalAI)
- `LOG_LEVEL` — logging verbosity

## Testing

```
tests/
├── test_transaction_service.py
├── test_budget_service.py
├── test_analytics_service.py
├── test_ml_pipeline.py
├── test_ai_context_builder.py
├── test_llm_service.py      (mocked OpenAI)
└── test_backup_service.py
```

Each test uses an isolated temporary SQLite database via pytest fixtures.

## Packaging

PyInstaller bundles:
- `config/` directory
- `app/assets/`
- Hidden imports for sklearn, plotly, kaleido, customtkinter

Build: `pyinstaller build/financeai.spec`
