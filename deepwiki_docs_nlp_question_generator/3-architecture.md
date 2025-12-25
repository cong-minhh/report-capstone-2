# Architecture


Relevant source files

The following files were used as context for generating this wiki page:

- [providers/providerManager.js](providers/providerManager.js)
- [server.js](server.js)
- [services/questionGenerator.js](services/questionGenerator.js)





## Purpose and Scope

This document describes the overall system architecture of the NLP Question Generator, including its major components, their interactions, and the architectural patterns employed. It covers the high-level structure, component responsibilities, initialization sequence, and request flow patterns.

For detailed information about specific subsystems:
- Server startup process and first-time setup: see [Server Initialization](#3.1)
- Individual component responsibilities and interfaces: see [Core Components](#3.2)
- Detailed request processing steps: see [Request Flow](#3.3)
- AI provider system details: see [AI Provider System](#4)
- Question generation pipeline: see [Question Generation](#5)

## System Overview

The NLP Question Generator is a multi-layer Node.js application that orchestrates multiple AI providers to generate educational questions from text input. The system follows a service-oriented architecture with clear separation between infrastructure, business logic, and provider abstraction layers.

### High-Level Architecture Diagram

```mermaid
graph TB
    subgraph "Entry Layer"
        Server["server.jsExpress HTTP Server"]
        CLI["cli/cli.jsCommand Line Interface"]
    end
    
    subgraph "Service Layer"
        MPQG["MultiProviderQuestionGeneratorservices/questionGenerator.js"]
        PM["ProviderManagerproviders/providerManager.js"]
        JQ["JobQueueutils/jobQueue.js"]
        JP["JobProcessorutils/jobProcessor.js"]
    end
    
    subgraph "Provider Abstraction Layer"
        Base["BaseAIProviderproviders/baseProvider.js"]
        Gemini["GeminiProvider"]
        OpenAI["OpenAIProvider"]
        Anthropic["AnthropicProvider"]
        DeepSeek["DeepSeekProvider"]
        Kimi["KimiProvider"]
        KimiCN["KimiCnProvider"]
        Local["LocalProvider"]
    end
    
    subgraph "Enhancement Layer"
        Cache["CacheManagerutils/cache.js"]
        Parallel["ParallelProcessorutils/parallelProcessor.js"]
        Quality["QualityScorerutils/qualityScorer.js"]
        Dedup["Deduplicatorutils/deduplicator.js"]
        DiffBal["DifficultyBalancerutils/difficultyBalancer.js"]
        Router["ProviderRouterutils/providerRouter.js"]
    end
    
    subgraph "Storage Layer"
        JobStore["JobStorestorage/jobStore.jsSQLite"]
        CacheDB["SQLite Cache DBcache.sqlite"]
        FileSystem["uploads/File Storage"]
    end
    
    Server --> MPQG
    Server --> JQ
    CLI --> MPQG
    
    MPQG --> PM
    MPQG --> Cache
    MPQG --> Parallel
    MPQG --> Quality
    MPQG --> Dedup
    MPQG --> DiffBal
    
    PM --> Router
    PM --> Base
    Base --> Gemini
    Base --> OpenAI
    Base --> Anthropic
    Base --> DeepSeek
    Base --> Kimi
    Base --> KimiCN
    Base --> Local
    
    JQ --> JobStore
    JP --> JQ
    JP --> MPQG
    Cache --> CacheDB
    Server --> FileSystem
    
    Quality --> PM
```

**Sources:** [server.js:1-245](), [services/questionGenerator.js:1-681](), [providers/providerManager.js:1-542]()

### Component Responsibilities

| Component | Responsibility | Key Methods |
|-----------|---------------|-------------|
| `MultiProviderQuestionGenerator` | Orchestrates question generation pipeline with caching, parallel processing, and quality enhancements | `generateQuestions()`, `initialize()`, `generateQuestionsWithProgress()` |
| `ProviderManager` | Manages AI provider lifecycle, routing, and provider switching | `initialize()`, `loadProviders()`, `generateQuestions()`, `switchProvider()` |
| `JobQueue` | Manages asynchronous job queue with persistence | `addJob()`, `processNext()`, `restore()` |
| `JobProcessor` | Continuously processes queued jobs using workers | `start()`, `processJob()` |
| `BaseAIProvider` | Abstract base class defining provider interface | `generateQuestions()`, `validateConfig()`, `testConnection()` |
| `CacheManager` | Semantic caching with SQLite backend | `get()`, `set()`, `initialize()` |
| `ParallelProcessor` | Chunk-based parallel question generation | `generateParallel()`, `shouldUseParallel()` |
| `QualityScorer` | AI-powered quality assessment and regeneration | `scoreAndImprove()` |
| `Deduplicator` | Removes duplicate questions using similarity | `deduplicate()` |
| `DifficultyBalancer` | Ensures balanced difficulty distribution | `balance()` |
| `ProviderRouter` | Smart routing based on cost/performance | `selectProvider()`, `recordSuccess()` |
| `JobStore` | SQLite-based job persistence | `createJob()`, `updateJob()`, `getPendingJobs()` |

**Sources:** [services/questionGenerator.js:8-94](), [providers/providerManager.js:16-58]()

## Core Architectural Patterns

### 1. Service Locator Pattern

The `ProviderManager` implements a service locator pattern where providers are registered in a `Map` and retrieved by name. This allows runtime provider switching without code changes.

```mermaid
graph LR
    Client["Client Code"]
    PM["ProviderManager"]
    Registry["Map&lt;string, Provider&gt;this.providers"]
    
    Client -->|"switchProvider('openai')"| PM
    PM -->|"this.providers.get(name)"| Registry
    Registry -->|"returns Provider instance"| PM
    PM -->|"this.currentProvider = name"| Client
```

**Sources:** [providers/providerManager.js:16-35](), [providers/providerManager.js:169-202]()

### 2. Strategy Pattern for Providers

All AI providers extend `BaseAIProvider`, implementing a common interface while encapsulating provider-specific API logic. This enables polymorphic provider usage.

```mermaid
classDiagram
    class BaseAIProvider {
        >
        +generateQuestions(text, options)
        +validateConfig()
        +initialize(config)
        +testConnection()
        +buildPrompt(text, options)
        +safeJSONParse(text)
    }
    
    class GeminiProvider {
        +generateQuestions()
        +_callAPI()
    }
    
    class OpenAIProvider {
        +generateQuestions()
        +_callAPI()
    }
    
    class AnthropicProvider {
        +generateQuestions()
        +_callAPI()
    }
    
    class LocalProvider {
        +generateQuestions()
        +_callAPI()
    }
    
    BaseAIProvider  Gen
    Gen --> Quality
    Quality --> Dedup
    Dedup --> Balance
    Balance --> Cache
    Cache --> Output
```

**Sources:** [services/questionGenerator.js:166-339]()

### 4. Dependency Injection

The system uses constructor-based dependency injection, particularly evident in how `MultiProviderQuestionGenerator` receives a `ProviderManager` instance, avoiding tight coupling.

**Sources:** [services/questionGenerator.js:13-26](), [server.js:82-98]()

## Component Initialization Sequence

The system follows a strict initialization order to ensure dependencies are available when needed.

### Initialization Flow Diagram

```mermaid
sequenceDiagram
    participant Main as "server.js"
    participant Setup as "checkSetupNeeded()"
    participant PM as "ProviderManager"
    participant QG as "MultiProviderQuestionGenerator"
    participant JS as "JobStore"
    participant JQ as "JobQueue"
    participant JP as "JobProcessor"
    
    Main->>Setup: Check .env and API keys
    alt Setup needed
        Setup-->>Main: shouldSetup: true
        Main->>Main: Run SetupManager
        Main->>Main: Exit for restart
    end
    
    Main->>PM: new ProviderManager()
    Main->>PM: await initialize()
    PM->>PM: loadProviders()
    PM-->>Main: Providers loaded
    
    Main->>QG: new MultiProviderQuestionGenerator()
    Main->>QG: Set providerManager
    Main->>QG: await initialize()
    QG->>QG: Initialize CacheManager
    QG->>QG: Initialize QualityScorer
    QG-->>Main: Generator ready
    
    Main->>JS: new JobStore()
    Main->>JS: await initialize()
    JS-->>Main: Store ready
    
    Main->>JQ: new JobQueue({jobStore})
    Main->>JQ: await restore()
    JQ->>JS: getPendingJobs()
    JS-->>JQ: Pending jobs
    JQ-->>Main: Queue ready
    
    Main->>JP: new JobProcessor(jobQueue, generator)
    Main->>JP: start()
    JP->>JP: Start worker loops
    JP-->>Main: Processor running
    
    Main->>Main: app.listen(PORT)
```

**Sources:** [server.js:48-187](), [services/questionGenerator.js:55-94](), [providers/providerManager.js:40-58]()

### Initialization Code Flow

The initialization sequence in `server.js` follows this pattern:

1. **Environment Check** [server.js:51-76](): Validates `.env` file existence and API key presence
2. **Provider Manager** [server.js:83-88](): Initializes all AI providers
3. **Question Generator** [server.js:91-98](): Sets up caching and quality scoring
4. **Job Persistence** [server.js:100-105](): Initializes SQLite job store
5. **Job Queue** [server.js:108-116](): Creates queue and restores pending jobs
6. **Job Processor** [server.js:119-121](): Starts worker threads
7. **Route Registration** [server.js:136-137](): Attaches API routes
8. **Server Start** [server.js:165-187](): Listens on configured port

**Sources:** [server.js:48-194]()

## Request Processing Architecture

The system supports both synchronous and asynchronous request processing modes, controlled by the `QUEUE_ENABLED` environment variable.

### Request Flow for Synchronous Processing

```mermaid
flowchart TD
    Request["POST /api/generate"]
    Auth["authMiddlewareroutes/api.js"]
    Validate["Input validationvalidateInput()"]
    Cache["CacheManager.get()"]
    CacheHit{Cache Hit?}
    
    Generate["MPQG.generateQuestions()"]
    ProviderSelect["ProviderManagerselectProvider()"]
    AICall["Provider.generateQuestions()"]
    
    Quality["QualityScorerscoreAndImprove()"]
    Dedup["Deduplicatordeduplicate()"]
    Balance["DifficultyBalancerbalance()"]
    
    CacheStore["CacheManager.set()"]
    Response["JSON Response"]
    
    Request --> Auth
    Auth --> Validate
    Validate --> Cache
    Cache --> CacheHit
    CacheHit -->|Yes| Response
    CacheHit -->|No| Generate
    
    Generate --> ProviderSelect
    ProviderSelect --> AICall
    AICall --> Quality
    Quality --> Dedup
    Dedup --> Balance
    Balance --> CacheStore
    CacheStore --> Response
```

**Sources:** [services/questionGenerator.js:102-344]()

### Request Flow for Asynchronous Processing

```mermaid
sequenceDiagram
    participant Client
    participant API as "POST /api/jobs/create"
    participant JQ as "JobQueue"
    participant JS as "JobStore"
    participant JP as "JobProcessor"
    participant QG as "MultiProviderQuestionGenerator"
    
    Client->>API: POST request with text
    API->>JQ: addJob(jobData)
    JQ->>JS: createJob(data)
    JS-->>JQ: jobId, status: pending
    JQ-->>API: {jobId, status}
    API-->>Client: 202 Accepted {jobId}
    
    Note over JP: Worker continuously polls
    JP->>JQ: processNext()
    JQ->>JS: getNextPendingJob()
    JS-->>JQ: job data
    JQ->>JQ: status = processing
    JQ->>JS: updateJob(status)
    
    JP->>QG: generateQuestions(text, options)
    QG-->>JP: result
    
    JP->>JQ: completeJob(jobId, result)
    JQ->>JS: updateJob(status: completed, result)
    
    Client->>API: GET /api/jobs/:id
    API->>JS: getJob(id)
    JS-->>API: job with result
    API-->>Client: 200 OK {result}
```

**Sources:** [server.js:108-129]()

## Layered Architecture

The system is organized into distinct layers with clear boundaries:

### Layer Hierarchy

```mermaid
graph TB
    subgraph "Layer 1: Entry Points"
        HTTP["Express Serverserver.jsRoutes: routes/api.js, routes/jobRoutes.js"]
        CLI["CLI Interfacecli/cli.js"]
    end
    
    subgraph "Layer 2: Service Orchestration"
        MPQG["MultiProviderQuestionGeneratorservices/questionGenerator.jsMain business logic"]
        PM["ProviderManagerproviders/providerManager.jsProvider lifecycle"]
    end
    
    subgraph "Layer 3: Enhancement Subsystems"
        Cache["CacheManagerutils/cache.js"]
        Parallel["ParallelProcessorutils/parallelProcessor.js"]
        Quality["QualityScorerutils/qualityScorer.js"]
        Dedup["Deduplicatorutils/deduplicator.js"]
        Balance["DifficultyBalancerutils/difficultyBalancer.js"]
        Router["ProviderRouterutils/providerRouter.js"]
    end
    
    subgraph "Layer 4: Provider Implementations"
        Providers["GeminiProviderOpenAIProviderAnthropicProviderDeepSeekProviderKimiProviderKimiCnProviderLocalProvider"]
    end
    
    subgraph "Layer 5: Storage"
        DB["SQLite DatabasesJobStoreCacheManager"]
        Files["File Systemuploads/"]
    end
    
    HTTP --> MPQG
    CLI --> MPQG
    MPQG --> PM
    MPQG --> Cache
    MPQG --> Parallel
    MPQG --> Quality
    MPQG --> Dedup
    MPQG --> Balance
    PM --> Router
    PM --> Providers
    Cache --> DB
    Quality --> PM
    HTTP --> Files
```

**Sources:** [server.js:1-245](), [services/questionGenerator.js:1-681](), [providers/providerManager.js:1-542]()

### Layer Communication Rules

| From Layer | To Layer | Communication Pattern | Example |
|------------|----------|----------------------|---------|
| Entry → Service | Direct method calls | Async function invocation | `questionGenerator.generateQuestions()` |
| Service → Enhancement | Direct instantiation and method calls | Constructor DI, async methods | `new CacheManager()`, `cache.get()` |
| Service → Provider | Via ProviderManager | Abstracted through manager | `providerManager.generateQuestions()` |
| Enhancement → Provider | Via ProviderManager reference | Injected dependency | `qualityScorer.scorerProvider.generateQuestions()` |
| Any → Storage | Direct async calls | SQLite async API | `jobStore.createJob()` |

**Sources:** [services/questionGenerator.js:12-50](), [services/questionGenerator.js:168-199]()

## Key Architectural Decisions

### 1. Multiple Storage Backends

The system uses **separate SQLite databases** for different concerns:
- **Job Store** [storage/jobStore.js](): Persistent job queue state
- **Cache Database** [utils/cache.js](): Semantic caching with TTL

This separation enables independent scaling and maintenance of each subsystem.

**Sources:** [server.js:100-105]()

### 2. Graceful Provider Failure Handling

Provider initialization failures are logged but don't crash the system [providers/providerManager.js:63-162](). The system continues with available providers, implementing a **degraded mode** pattern.

```javascript
// From providerManager.js:loadProviders()
try {
    const geminiProvider = new GeminiProvider(geminiConfig);
    await geminiProvider.initialize(geminiConfig);
    this.providers.set('gemini', geminiProvider);
    console.log('✓ Gemini provider loaded');
} catch (error) {
    console.warn('⚠ Gemini provider failed to load:', error.message);
}
```

**Sources:** [providers/providerManager.js:64-76]()

### 3. Lazy Initialization

Components follow a **lazy initialization** pattern where `initialize()` is idempotent and can be called multiple times safely [services/questionGenerator.js:55-94](). This is checked via an `initialized` flag.

**Sources:** [services/questionGenerator.js:49-59](), [services/questionGenerator.js:102-105]()

### 4. Configuration-Driven Feature Toggles

All enhancement features can be disabled via environment variables or per-request options:
- `CACHE_ENABLED`, `options.noCache`
- `PARALLEL_ENABLED`, `options.parallel`
- `QUALITY_SCORING_ENABLED`, `options.qualityCheck`
- `DEDUP_ENABLED`, `options.deduplicate`
- `DIFFICULTY_BALANCE_ENABLED`, `options.balanceDifficulty`
- `SMART_ROUTING_ENABLED`, `options.useSmartRouting`

**Sources:** [services/questionGenerator.js:26-48](), [services/questionGenerator.js:127-138](), [services/questionGenerator.js:170-199]()

### 5. Shared ProviderManager Instance

The server creates a **single ProviderManager instance** shared across all components via `app.locals` [server.js:83-98](). This ensures consistent provider state and avoids redundant API client initialization.

**Sources:** [server.js:82-98]()

## Configuration Flow

Environment variables flow through the system in this pattern:

```mermaid
graph LR
    ENV[".env FileEnvironment Variables"]
    
    subgraph "Server Level"
        ServerConf["server.jsPORT, NODE_ENVAPI_MODE, SERVER_API_KEY"]
    end
    
    subgraph "Provider Level"
        ProviderConf["ProviderManager*_API_KEYDEFAULT_PROVIDER"]
    end
    
    subgraph "Service Level"
        ServiceConf["MultiProviderQuestionGeneratorCACHE_*, PARALLEL_*QUALITY_*, DEDUP_*DIFFICULTY_*"]
    end
    
    subgraph "Job Queue Level"
        QueueConf["JobQueueQUEUE_ENABLEDQUEUE_WORKERS"]
    end
    
    ENV --> ServerConf
    ENV --> ProviderConf
    ENV --> ServiceConf
    ENV --> QueueConf
```

**Sources:** [server.js:13](), [server.js:170-180](), [providers/providerManager.js:20-34](), [services/questionGenerator.js:26-48](), [server.js:103-111]()

## Summary

The NLP Question Generator employs a **layered, service-oriented architecture** with clear separation of concerns:

- **Entry layer** handles HTTP/CLI requests
- **Service layer** orchestrates business logic
- **Provider layer** abstracts AI service differences
- **Enhancement layer** progressively improves output quality
- **Storage layer** provides persistence

Key architectural strengths include:
1. **Extensibility**: New AI providers can be added by extending `BaseAIProvider`
2. **Resilience**: Provider failures don't crash the system; job persistence survives restarts
3. **Performance**: Caching, parallel processing, and smart routing optimize throughput
4. **Quality**: Multi-stage enhancement pipeline ensures output quality
5. **Flexibility**: Feature toggles enable runtime configuration without code changes

**Sources:** [server.js:1-245](), [services/questionGenerator.js:1-681](), [providers/providerManager.js:1-542]()