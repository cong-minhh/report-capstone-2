# Advanced Features


Relevant source files

The following files were used as context for generating this wiki page:

- [.gitignore](.gitignore)
- [public/stream-test.html](public/stream-test.html)
- [routes/cacheRoutes.js](routes/cacheRoutes.js)
- [routes/streamRoutes.js](routes/streamRoutes.js)
- [server.js](server.js)
- [services/questionGenerator.js](services/questionGenerator.js)
- [utils/cache.js](utils/cache.js)





This document covers the advanced enhancement features of the NLP Question Generator system that optimize performance, ensure quality, and provide scalability. These features operate as coordinated subsystems within the question generation pipeline.

For information about the core question generation process, see [Question Generation](#5). For API endpoints that control these features, see [API Reference](#6). For configuration of these features, see [Feature Flags](#9.2).

## Overview of Advanced Features

The system provides five categories of advanced features implemented as independent modules within the `MultiProviderQuestionGenerator`:

| Feature Category | Components | Purpose |
|-----------------|------------|---------|
| **Performance Optimization** | `CacheManager`, `ParallelProcessor` | Reduce API costs and generation time |
| **Quality Enhancement** | `QualityScorer`, `Deduplicator`, `DifficultyBalancer` | Improve question quality through iterative refinement |
| **Asynchronous Processing** | `JobQueue`, `JobStore`, `JobProcessor` | Handle long-running requests without blocking |
| **Intelligent Routing** | `ProviderRouter`, `CostTracker` | Optimize provider selection based on cost/performance |
| **Error Resilience** | Retry logic, fallback chains, circuit breakers | Ensure reliable operation |

Each feature can be independently enabled or disabled via environment variables (see [Feature Flags](#9.2)). Features are designed to work together in a coordinated pipeline.

**Sources:** [services/questionGenerator.js:1-50](), [server.js:90-130]()

## Feature Integration Architecture

The `MultiProviderQuestionGenerator` class orchestrates all advanced features through a layered architecture where each enhancement stage can trigger additional generation rounds.

```mermaid
graph TB
    subgraph "MultiProviderQuestionGenerator"
        Constructor["constructor()services/questionGenerator.js:13-50"]
        Initialize["initialize():55-94"]
        Generate["generateQuestions():102-344"]
    end
    
    subgraph "Enhancement Modules"
        Cache["CacheManagerutils/cache.jsenabled: CACHE_ENABLED"]
        Parallel["ParallelProcessorutils/parallelProcessor.jsenabled: PARALLEL_ENABLED"]
        Quality["QualityScorerutils/qualityScorer.jsenabled: QUALITY_SCORING_ENABLED"]
        Dedup["Deduplicatorutils/deduplicator.jsenabled: DEDUP_ENABLED"]
        Balance["DifficultyBalancerutils/difficultyBalancer.jsenabled: DIFFICULTY_BALANCE_ENABLED"]
    end
    
    subgraph "Core Generation"
        ProviderMgr["ProviderManagerproviders/providerManager.js"]
        Router["ProviderRouterSmart routing enabled:SMART_ROUTING_ENABLED"]
    end
    
    subgraph "Async Processing"
        JobQueue["JobQueueutils/jobQueue.jsenabled: QUEUE_ENABLED"]
        JobStore["JobStorestorage/jobStore.jsSQLite persistence"]
        JobProcessor["JobProcessorutils/jobProcessor.jsworkers: QUEUE_WORKERS"]
    end
    
    Constructor --> Cache
    Constructor --> Parallel
    Constructor --> Dedup
    Constructor --> Balance
    
    Initialize --> Quality
    Initialize --> Cache
    Initialize --> ProviderMgr
    
    Generate --> Cache
    Generate --> Parallel
    Generate --> ProviderMgr
    Generate --> Quality
    Generate --> Dedup
    Generate --> Balance
    
    ProviderMgr --> Router
    
    JobQueue --> JobStore
    JobQueue --> JobProcessor
    JobProcessor --> Generate
```

**Sources:** [services/questionGenerator.js:13-94](), [server.js:90-125]()

## Enhancement Pipeline Flow

The enhancement pipeline processes questions through multiple quality improvement stages. Each stage can regenerate questions to meet quality thresholds.

```mermaid
flowchart TD
    Input["Input Text + Options"]
    
    CacheCheck{"CacheManager.get()utils/cache.js:105-152"}
    CacheHit["Return cached result:129-151"]
    
    ParallelCheck{"ParallelProcessor.shouldUseParallel()numQuestions >= threshold"}
    
    Sequential["providerManager.generateQuestions():163"]
    Parallel["parallelProcessor.generateParallel():144-157"]
    
    QualityScore{"QualityScorer.scoreAndImprove():171-199"}
    QualityRegen["Regenerate lowquality questionsmaxRetries attempts"]
    
    Deduplicate{"Deduplicator.deduplicate():203-279"}
    DedupReplenish["Replenish removedquestionsup to 3 attempts"]
    
    BalanceCheck{"DifficultyBalancer.balance()difficulty === 'mixed':286-329"}
    BalanceRegen["Regenerate specificdifficultiesmaxRetries attempts"]
    
    CacheStore["cacheManager.set():332-335"]
    Output["Return result withenhancement metadata"]
    
    Input --> CacheCheck
    CacheCheck -->|Hit| CacheHit
    CacheCheck -->|Miss| ParallelCheck
    
    ParallelCheck -->|Yes| Parallel
    ParallelCheck -->|No| Sequential
    
    Parallel --> QualityScore
    Sequential --> QualityScore
    
    QualityScore -->|enabled & score  QualityScore
    QualityScore -->|passed| Deduplicate
    
    Deduplicate -->|duplicates removed| DedupReplenish
    DedupReplenish --> Deduplicate
    Deduplicate -->|OK| BalanceCheck
    
    BalanceCheck -->|enabled & imbalanced| BalanceRegen
    BalanceRegen --> BalanceCheck
    BalanceCheck -->|balanced| CacheStore
    
    CacheStore --> Output
```

**Sources:** [services/questionGenerator.js:102-344]()

## Feature Configuration Matrix

Each advanced feature is controlled by environment variables and constructor options:

| Feature | Enable Flag | Additional Configuration | Default |
|---------|-------------|-------------------------|---------|
| **Caching** | `CACHE_ENABLED` | `CACHE_TTL_DAYS`, `CACHE_MAX_ENTRIES`, cache DB path | Enabled, 30 days TTL, 1000 max entries |
| **Parallel Processing** | `PARALLEL_ENABLED` | `PARALLEL_THRESHOLD`, `PARALLEL_CHUNK_SIZE`, `PARALLEL_MAX_WORKERS` | Enabled, threshold=20, chunk=10, workers=5 |
| **Quality Scoring** | `QUALITY_SCORING_ENABLED` | `QUALITY_MIN_SCORE`, `QUALITY_MAX_RETRIES`, `QUALITY_SCORER_PROVIDER`, `QUALITY_QUICK_SCORE` | Enabled, min=6, retries=2, provider=gemini |
| **Deduplication** | `DEDUP_ENABLED` | `DEDUP_THRESHOLD`, `DEDUP_COMPARE_OPTIONS`, `DEDUP_KEEP_BEST` | Enabled, threshold=85%, compare options=true |
| **Difficulty Balancing** | `DIFFICULTY_BALANCE_ENABLED` | `DIFFICULTY_BALANCE_TOLERANCE`, `DIFFICULTY_BALANCE_MAX_RETRIES` | Enabled, tolerance=0.10, retries=2 |
| **Job Queue** | `QUEUE_ENABLED` | `QUEUE_WORKERS` | Enabled, 3 workers |
| **Smart Routing** | `SMART_ROUTING_ENABLED` | `ROUTING_PRIORITY` (balanced/cost/performance) | Disabled by default |

**Sources:** [services/questionGenerator.js:26-48](), [server.js:103-129]()

## Feature Initialization Sequence

The server initialization follows a dependency chain to ensure features are properly configured before use:

```mermaid
sequenceDiagram
    participant S as server.js
    participant PM as ProviderManager
    participant QG as MultiProviderQuestionGenerator
    participant CM as CacheManager
    participant QS as QualityScorer
    participant JS as JobStore
    participant JQ as JobQueue
    participant JP as JobProcessor
    
    S->>PM: new ProviderManager()
    S->>PM: initialize()
    Note over PM: Load all AI providersInitialize router
    
    S->>QG: new MultiProviderQuestionGenerator({})
    S->>QG: providerManager = pm (manual override)
    S->>QG: initialize()
    
    QG->>PM: Check if initialized
    QG->>CM: initialize()
    Note over CM: Create SQLite DBCreate cache table
    
    QG->>PM: getProvider(scorerProviderName)
    QG->>QS: new QualityScorer({ scorerProvider })
    Note over QS: Initialize with Geminifor cost efficiency
    
    S->>JS: new JobStore({ enabled })
    S->>JS: initialize()
    Note over JS: Create jobs tableSet up indexes
    
    S->>JQ: new JobQueue({ enabled, maxConcurrent, jobStore })
    S->>JQ: restore()
    Note over JQ: Load pending jobsfrom database
    
    S->>JP: new JobProcessor(jobQueue, questionGenerator)
    S->>JP: start()
    Note over JP: Start worker threads
```

**Sources:** [server.js:48-130](), [services/questionGenerator.js:55-94]()

## Request-Level Feature Control

Features can be enabled or disabled per-request using options passed to `generateQuestions()`:

```mermaid
graph LR
    subgraph "Request Options"
        Opts["generateQuestions(text, options)"]
        
        NoCache["options.noCache = trueSkip cache read/write"]
        ParallelOpt["options.parallel = falseDisable parallel processing"]
        QualityOpt["options.qualityCheck = falseSkip quality scoring"]
        DedupOpt["options.deduplicate = falseSkip deduplication"]
        BalanceOpt["options.balanceDifficulty = falseSkip difficulty balancing"]
    end
    
    subgraph "Feature Gates in Code"
        CacheGate["if (options.noCache !== true)services/questionGenerator.js:127-138"]
        ParallelGate["if (options.parallel !== false):117-164"]
        QualityGate["if (options.qualityCheck !== false):170-199"]
        DedupGate["if (options.deduplicate !== false):202-279"]
        BalanceGate["if (options.balanceDifficulty !== false):285-329"]
    end
    
    NoCache --> CacheGate
    ParallelOpt --> ParallelGate
    QualityOpt --> QualityGate
    DedupOpt --> DedupGate
    BalanceOpt --> BalanceGate
```

**Sources:** [services/questionGenerator.js:102-344]()

## Feature Coordination Example

Features coordinate through the main generation method. Here's how they interact for a typical request:

**Scenario:** Generate 25 questions with mixed difficulty

1. **Cache Check** ([services/questionGenerator.js:127-138]()): Check for cached result with key based on text + options + provider
2. **Parallel Processing** ([services/questionGenerator.js:140-164]()): Since 25 > threshold (20), split into 3 chunks of 10, 10, 5 questions
3. **Provider Selection** (via `ProviderManager`): If smart routing enabled, select optimal provider per chunk
4. **Quality Scoring** ([services/questionGenerator.js:170-199]()): Score all 25 questions, regenerate those with score = PARALLEL_THRESHOLD` (default 20) ([services/questionGenerator.js:117]())
- **Chunk Division:** Split into chunks of size `PARALLEL_CHUNK_SIZE` (default 10) ([services/questionGenerator.js:33]())
- **Concurrent Execution:** Process up to `PARALLEL_MAX_WORKERS` chunks simultaneously (default 5) ([services/questionGenerator.js:34]())
- **Progress Streaming:** `generateQuestionsWithProgress()` provides real-time progress updates ([services/questionGenerator.js:353-376]())

**Sources:** [services/questionGenerator.js:31-36, 117-164, 353-376]()

## Smart Routing Overview

The `ProviderRouter` selects optimal AI providers based on cost, performance, and availability. See [Smart Routing](#7.4) for detailed information.

**Routing Strategies:**
- **balanced:** Default, balances cost and performance
- **cost:** Prioritize cheapest providers
- **performance:** Prioritize fastest/most capable providers

**Configuration:**
- Enable via `SMART_ROUTING_ENABLED=true`
- Set strategy via `ROUTING_PRIORITY` environment variable
- Track costs via `CostTracker` component

**Sources:** [services/questionGenerator.js:615-633]()

## Error Handling & Resilience Overview

The system implements multiple resilience patterns. See [Error Handling & Resilience](#7.5) for detailed information.

**Patterns Implemented:**
- **Retry Logic:** Each provider implements retry with exponential backoff
- **Model Fallback:** Providers fall back to lower-tier models (e.g., GPT-4o → GPT-4 → GPT-3.5-turbo)
- **Provider Fallback:** Smart routing switches providers on failure
- **Graceful Degradation:** Features can be disabled if they fail
- **Error Recovery:** Enhancement stages continue even if individual features fail ([services/questionGenerator.js:340-343]())

**Sources:** [services/questionGenerator.js:340-343]()

## Feature Performance Impact

Understanding the performance characteristics of each feature:

| Feature | Impact on Generation Time | API Cost Impact | Quality Impact |
|---------|---------------------------|-----------------|----------------|
| **Caching** | -95% (cache hit) | -100% (cache hit) | Neutral |
| **Parallel Processing** | -40% to -60% (large batches) | Neutral | Neutral |
| **Quality Scoring** | +20% to +50% (if retries needed) | +10% to +30% | High positive |
| **Deduplication** | +5% to +15% (if replenishment) | +5% to +15% | Moderate positive |
| **Difficulty Balancing** | +10% to +30% (if rebalancing) | +10% to +20% | Moderate positive |
| **Job Queue** | Neutral (async) | Neutral | Neutral |

**Note:** Times are approximate and depend on batch size, text complexity, and provider response times.

**Sources:** [services/questionGenerator.js:102-344]()

## Advanced Features API Endpoints

Features expose management endpoints for monitoring and control:

```mermaid
graph TB
    subgraph "Cache Management"
        CacheStats["GET /api/cache/statsroutes/cacheRoutes.js:12"]
        CacheClear["DELETE /api/cacheroutes/cacheRoutes.js:42"]
    end
    
    subgraph "Job Management"
        JobCreate["POST /api/jobs/createroutes/jobRoutes.js"]
        JobStatus["GET /api/jobs/:id/statusroutes/jobRoutes.js"]
        JobResult["GET /api/jobs/:idroutes/jobRoutes.js"]
        JobList["GET /api/jobsroutes/jobRoutes.js"]
    end
    
    subgraph "Provider Management"
        ProviderList["GET /api/providersroutes/api.js"]
        ProviderSwitch["POST /api/switch-providerroutes/api.js"]
        ProviderTest["POST /api/test-connectionroutes/api.js"]
    end
    
    subgraph "Monitoring"
        Health["GET /api/healthroutes/api.js"]
        RoutingStats["GET /api/routing/statsAccessed via questionGenerator"]
    end
```

**Sources:** [routes/cacheRoutes.js:1-69](), [routes/api.js](), [server.js:136-137]()

## Feature Metadata in Responses

When features are active, the response includes detailed metadata about enhancement operations:

```json
{
  "questions": [...],
  "metadata": {
    "source": "gemini",
    "model": "gemini-2.0-flash-exp",
    "generated_at": "2024-01-15T10:30:00.000Z",
    "num_questions": 25,
    "parallelProcessing": {
      "enabled": true,
      "chunks": 3,
      "totalTime": 12500
    },
    "qualityScoring": {
      "enabled": true,
      "allPassed": false,
      "rejected": 3,
      "regenerated": 3,
      "attempts": 2,
      "statistics": {
        "avgScore": 7.2,
        "minScore": 6,
        "maxScore": 9
      }
    },
    "deduplication": {
      "enabled": true,
      "duplicatesFound": 4,
      "duplicatesRemoved": 4,
      "kept": 21,
      "duplicateRate": "16.0%",
      "groups": 4,
      "replenished": true,
      "replenishAttempts": 2,
      "finalCount": 25
    },
    "difficultyBalancing": {
      "enabled": true,
      "balanced": true,
      "attempts": 1,
      "distribution": {
        "easy": 8,
        "medium": 9,
        "hard": 8,
        "percentages": {
          "easy": "32.0%",
          "medium": "36.0%",
          "hard": "32.0%"
        }
      }
    }
  },
  "cached": false
}
```

**Sources:** [services/questionGenerator.js:184-328]()

## Feature Dependencies

Some features depend on or enhance others:

```mermaid
graph TD
    Cache["CacheManagerIndependent"]
    Parallel["ParallelProcessorIndependent"]
    Quality["QualityScorerRequires: ProviderManager"]
    Dedup["DeduplicatorIndependentEnhanced by: Quality scores"]
    Balance["DifficultyBalancerRequires: ProviderManager"]
    JobQueue["JobQueueRequires: JobStore"]
    JobProc["JobProcessorRequires: JobQueue, QuestionGenerator"]
    
    Quality --> Cache
    Dedup --> Cache
    Balance --> Cache
    
    JobProc --> Parallel
    JobProc --> Quality
    JobProc --> Dedup
    JobProc --> Balance
```

**Sources:** [services/questionGenerator.js:1-50](), [server.js:90-130]()

---

For detailed information about each advanced feature, refer to the subsection pages:
- [Caching System](#7.1)
- [Job Queue & Async Processing](#7.2)
- [Parallel Processing](#7.3)
- [Smart Routing](#7.4)
- [Error Handling & Resilience](#7.5)