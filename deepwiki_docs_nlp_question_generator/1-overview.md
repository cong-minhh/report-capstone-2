# Overview


Relevant source files

The following files were used as context for generating this wiki page:

- [README.md](README.md)
- [package.json](package.json)
- [server.js](server.js)





## Purpose and Scope

The NLP Question Generator is an AI-powered educational content generation service that automatically creates high-quality multiple-choice questions from text input or document files. The system integrates with multiple commercial AI providers (Google Gemini, OpenAI, Anthropic, DeepSeek, Kimi) and supports local LLM deployment via Ollama, providing flexibility in model selection based on cost, performance, and availability requirements.

This page provides a high-level overview of the system's architecture, key components, and core capabilities. For detailed configuration instructions, see [Configuration](#2.2). For architecture deep-dives, see [Architecture](#3). For AI provider implementation details, see [AI Provider System](#4).

**Sources:** [README.md:1-68](), [server.js:1-245](), [package.json:1-43]()

## Key Features

The system provides the following capabilities:

| Feature | Description | Configuration |
|---------|-------------|---------------|
| **Multi-Provider Support** | Seven AI providers: Gemini, OpenAI (GPT-4o/4-turbo), Anthropic (Claude 3.5), DeepSeek, Kimi (Global), Kimi CN, Local (Ollama) | `DEFAULT_PROVIDER`, provider-specific API keys |
| **Smart Routing** | Automatic provider selection based on cost, performance, and availability | `SMART_ROUTING_ENABLED`, `ROUTING_PRIORITY` |
| **Quality Enhancement** | AI-powered quality scoring, deduplication, difficulty balancing | `QUALITY_SCORING_ENABLED` |
| **Semantic Caching** | SQLite-based response caching to reduce API costs | `CACHE_ENABLED`, `CACHE_TTL` |
| **Asynchronous Processing** | Job queue system for long-running generation tasks | `QUEUE_ENABLED`, `QUEUE_WORKERS` |
| **Parallel Generation** | Batch processing for large text inputs | `PARALLEL_ENABLED`, `PARALLEL_MAX_CHUNKS` |
| **File Processing** | Support for PDF, DOCX, PPTX, TXT formats | Automatic text extraction |
| **Bloom's Taxonomy** | Questions generated across cognitive levels (Remember, Understand, Apply, Analyze) | Built into prompt engineering |
| **Moodle Integration** | Standardized JSON output compatible with Moodle LMS | Default response format |
| **Dual Interfaces** | REST API and CLI tool for flexible integration | `npm start` (API), `npm run cli` (CLI) |

**Sources:** [README.md:7-15](), [server.js:48-195](), [package.json:9-17]()

## System Architecture

The system follows a layered architecture with clear separation between entry points, core services, AI provider integration, and enhancement utilities.

### High-Level Component Diagram

```mermaid
graph TB
    subgraph Entry["Entry Points"]
        CLI["CLI Tool(cli/cli.js)"]
        API["Express Server:3000"]
    end
    
    subgraph Core["Core Services Layer"]
        QG["MultiProviderQuestionGenerator"]
        PM["ProviderManager"]
        JQ["JobQueue"]
        JS["JobStore"]
        JP["JobProcessor"]
    end
    
    subgraph Providers["AI Provider Layer"]
        BP["BaseAIProvider(abstract)"]
        GP["GeminiProvider"]
        OP["OpenAIProvider"]
        AP["AnthropicProvider"]
        DP["DeepSeekProvider"]
        KP["KimiProvider"]
        KCP["KimiCnProvider"]
        LP["LocalProvider"]
    end
    
    subgraph Enhancement["Enhancement Pipeline"]
        Cache["CacheManager(SQLite)"]
        QS["QualityScorer"]
        DD["Deduplicator"]
        DB["DifficultyBalancer"]
        PP["ParallelProcessor"]
    end
    
    subgraph Storage["Storage"]
        CacheDB[("cache.db")]
        JobDB[("jobs.db")]
        FileStore["uploads/"]
    end
    
    CLI --> QG
    API --> QG
    API --> JQ
    
    QG --> PM
    QG --> Cache
    QG --> QS
    QG --> DD
    QG --> DB
    QG --> PP
    
    PM --> BP
    BP -.implements.-> GP
    BP -.implements.-> OP
    BP -.implements.-> AP
    BP -.implements.-> DP
    BP -.implements.-> KP
    BP -.implements.-> KCP
    BP -.implements.-> LP
    
    JQ --> JS
    JP --> JQ
    JP --> QG
    
    Cache --> CacheDB
    JS --> JobDB
    API --> FileStore
    
    QS --> PM
```

**Sources:** [server.js:8-163]()

### Component Responsibilities

| Component | Location | Responsibility |
|-----------|----------|----------------|
| **Express Server** | [server.js:12-245]() | HTTP server initialization, middleware setup, route registration |
| **MultiProviderQuestionGenerator** | `services/questionGenerator.js` | Core generation orchestration, enhancement pipeline coordination |
| **ProviderManager** | `providers/providerManager.js` | Provider lifecycle management, smart routing, fallback handling |
| **BaseAIProvider** | `providers/baseProvider.js` | Abstract interface defining provider contract |
| **JobQueue** | `utils/jobQueue.js` | In-memory queue for asynchronous job management |
| **JobStore** | `storage/jobStore.js` | SQLite persistence for job state |
| **JobProcessor** | `utils/jobProcessor.js` | Worker threads for job execution |
| **CacheManager** | `utils/cacheManager.js` | Semantic caching with SQLite backend |
| **QualityScorer** | `utils/qualityScorer.js` | AI-based question quality evaluation |
| **Deduplicator** | `utils/deduplicator.js` | Similarity-based duplicate removal |
| **DifficultyBalancer** | `utils/difficultyBalancer.js` | Distribution balancing for mixed difficulty |
| **ParallelProcessor** | `utils/parallelProcessor.js` | Chunk-based parallel execution |

**Sources:** [server.js:48-195]()

## Question Generation Workflow

The following diagram illustrates the complete request flow from input to standardized output, showing how requests traverse system layers and the enhancement pipeline.

### Request Processing Flow

```mermaid
flowchart TD
    Input["Client Request(text or file)"]
    
    subgraph API["API Layer (routes/api.js)"]
        Auth["AuthenticationcheckApiKey()"]
        Route{"/api/generateor /generate-from-files"}
        FileProc["File Uploadmulter + text extraction"]
    end
    
    subgraph QueueLayer["Job Queue Layer"]
        QueueCheck{QUEUE_ENABLED?}
        SyncPath["SynchronousquestionGenerator.generate()"]
        AsyncPath["jobQueue.addJob()jobProcessor executes"]
    end
    
    subgraph Generation["MultiProviderQuestionGenerator"]
        CacheLookup["cacheManager.get()(semantic cache key)"]
        CacheHit{Cache Hit?}
        
        Validate["Input Validation(50-50000 chars)"]
        Truncate["Truncate if > MAX_TEXT_CHARS"]
        
        ParallelCheck{PARALLEL_ENABLEDand large input?}
        Sequential["Sequential GenerationproviderManager.generate()"]
        Parallel["parallelProcessor.execute()(chunked)"]
    end
    
    subgraph Provider["Provider Execution"]
        SmartRoute{SMART_ROUTING?}
        DefaultProv["Use DEFAULT_PROVIDER"]
        RouterSelect["providerRouter.select()(cost/performance)"]
        
        APICall["provider.generateQuestions()"]
        Parse["safeJSONParse()"]
        Standardize["standardizeResponse()"]
    end
    
    subgraph Enhancement["Quality Enhancement Pipeline"]
        QScore["qualityScorer.score()regenerate if replenish if needed"]
        Balance["difficultyBalancer.balance()ensure distribution"]
    end
    
    Output["Standardized JSON(Moodle-compatible)"]
    CacheStore["cacheManager.set()"]
    
    Input --> Auth
    Auth --> Route
    Route --> FileProc
    Route --> QueueCheck
    FileProc --> QueueCheck
    
    QueueCheck -->|Yes| AsyncPath
    QueueCheck -->|No| SyncPath
    AsyncPath --> CacheLookup
    SyncPath --> CacheLookup
    
    CacheLookup --> CacheHit
    CacheHit -->|Yes| Output
    CacheHit -->|No| Validate
    
    Validate --> Truncate
    Truncate --> ParallelCheck
    
    ParallelCheck -->|Yes| Parallel
    ParallelCheck -->|No| Sequential
    
    Parallel --> SmartRoute
    Sequential --> SmartRoute
    
    SmartRoute -->|Yes| RouterSelect
    SmartRoute -->|No| DefaultProv
    
    RouterSelect --> APICall
    DefaultProv --> APICall
    
    APICall --> Parse
    Parse --> Standardize
    Standardize --> QScore
    
    QScore --> Dedup
    Dedup --> Balance
    Balance --> CacheStore
    CacheStore --> Output
```

**Sources:** [server.js:90-98]()

### Generation Pipeline Stages

1. **Request Ingestion**: API routes handle text input or file uploads (PDF, DOCX, PPTX, TXT) via multer middleware
2. **Queue Decision**: If `QUEUE_ENABLED=true`, requests are queued for asynchronous processing; otherwise processed synchronously
3. **Cache Lookup**: Semantic cache key generated from input text + parameters; returns cached result if available
4. **Input Processing**: Text validated (50-50,000 chars), truncated if exceeds `MAX_TEXT_CHARS` (default 20,000)
5. **Generation Strategy**: Large inputs split into chunks for parallel processing if `PARALLEL_ENABLED=true`
6. **Provider Selection**: `ProviderManager` uses smart routing or default provider configuration
7. **AI Generation**: Provider constructs prompt with Chain of Thought reasoning and Bloom's Taxonomy instructions
8. **Response Processing**: JSON parsing with fallback strategies, response standardization to common schema
9. **Quality Enhancement**: Three-stage pipeline (scoring → deduplication → difficulty balancing)
10. **Caching**: Successful results stored with TTL for future requests

**Sources:** [server.js:90-98]()

## AI Provider Architecture

The system abstracts provider-specific implementations behind a common interface, enabling seamless switching and fallback logic.

### Provider Class Hierarchy

```mermaid
graph TB
    subgraph Interface["Abstract Interface"]
        Base["BaseAIProvider(providers/baseProvider.js)"]
        
        Methods["Core Methods:• validateConfig()• initialize()• generateQuestions(text, options)• testConnection()• isConfigured()"]
        
        Utils["Shared Utilities:• buildPrompt(text, options)• safeJSONParse(response)• standardizeResponse(parsed)• splitTextIntoChunks(text)• getBloomInstructions(difficulty)"]
        
        Base --> Methods
        Base --> Utils
    end
    
    subgraph Commercial["Commercial Providers"]
        Gemini["GeminiProvidermodels: gemini-2.0-flash→ gemini-1.5-pro→ gemini-1.5-flash"]
        
        OpenAI["OpenAIProvidermodels: gpt-4o→ gpt-4-turbo→ gpt-3.5-turbo"]
        
        Anthropic["AnthropicProvidermodels: claude-3-5-sonnet→ claude-3-opus"]
        
        DeepSeek["DeepSeekProvidermodels: deepseek-chat"]
        
        Kimi["KimiProvider(Global)models: moonshot-v1-8k"]
        
        KimiCN["KimiCnProvider(China)models: moonshot-v1-8k"]
    end
    
    subgraph Local["Self-Hosted"]
        LocalProv["LocalProviderOllama integrationconfigurable model"]
    end
    
    subgraph Manager["Provider Management"]
        PM["ProviderManager"]
        Registry["Provider RegistryMap"]
        Router["ProviderRouterSmart Selection"]
        Cost["CostTracker"]
    end
    
    Base -.extends.-> Gemini
    Base -.extends.-> OpenAI
    Base -.extends.-> Anthropic
    Base -.extends.-> DeepSeek
    Base -.extends.-> Kimi
    Base -.extends.-> KimiCN
    Base -.extends.-> LocalProv
    
    PM --> Registry
    PM --> Router
    Router --> Cost
    
    Registry --> Gemini
    Registry --> OpenAI
    Registry --> Anthropic
    Registry --> DeepSeek
    Registry --> Kimi
    Registry --> KimiCN
    Registry --> LocalProv
```

**Sources:** [server.js:83-88]()

### Provider Configuration

Each provider requires specific environment variables for initialization:

| Provider | Environment Variable | Model Fallback Chain |
|----------|---------------------|----------------------|
| **Gemini** | `GEMINI_API_KEY` | gemini-2.0-flash → gemini-1.5-pro → gemini-1.5-flash |
| **OpenAI** | `OPENAI_API_KEY` | gpt-4o → gpt-4-turbo → gpt-3.5-turbo |
| **Anthropic** | `ANTHROPIC_API_KEY` | claude-3-5-sonnet → claude-3-opus |
| **DeepSeek** | `DEEPSEEK_API_KEY` | deepseek-chat |
| **Kimi** | `KIMI_API_KEY` | moonshot-v1-8k |
| **Kimi CN** | `KIMICN_API_KEY` | moonshot-v1-8k |
| **Local** | `LOCAL_LLM_API_URL` | Configurable via `LOCAL_LLM_MODEL` |

The `ProviderManager` at [server.js:83-88]() initializes all configured providers during server startup and stores instances in `app.locals.providerManager` for request handling.

**Sources:** [server.js:83-88](), [README.md:9-10]()

## Server Initialization Sequence

The server follows a defensive initialization pattern with automatic setup detection:

### Initialization Flow

```mermaid
flowchart TD
    Start["node server.js"]
    
    CheckSetup["checkSetupNeeded()(.env exists?API keys present?)"]
    SetupNeeded{SetupRequired?}
    
    RunWizard["Interactive Setup Wizard(setup.js)Configure API keys"]
    Exit["Exit - Restart Required"]
    
    Banner["cliUI.printBanner()Display ASCII banner"]
    
    InitPM["ProviderManager.initialize()Load all configured providers"]
    InitQG["MultiProviderQuestionGenerator.initialize()Initialize cache, scorer"]
    InitJS["JobStore.initialize()SQLite: jobs.db"]
    InitJQ["JobQueue.initialize()+ jobQueue.restore()"]
    StartJP["JobProcessor.start()Start worker threads"]
    
    RegisterRoutes["Register API Routes/api/*, /api/jobs/*"]
    ErrorHandler["ErrorHandler.expressErrorHandler"]
    
    Listen["app.listen(PORT)Server Ready"]
    
    Start --> CheckSetup
    CheckSetup --> SetupNeeded
    
    SetupNeeded -->|Yes| RunWizard
    RunWizard --> Exit
    
    SetupNeeded -->|No| Banner
    Banner --> InitPM
    InitPM --> InitQG
    InitQG --> InitJS
    InitJS --> InitJQ
    InitJQ --> StartJP
    StartJP --> RegisterRoutes
    RegisterRoutes --> ErrorHandler
    ErrorHandler --> Listen
```

**Sources:** [server.js:48-195](), [server.js:200-238]()

The initialization at [server.js:48-195]() performs the following steps:

1. **Setup Detection** ([server.js:50-76]()): Checks for `.env` file and valid API keys via `checkSetupNeeded()`
2. **Interactive Setup** ([server.js:69-75]()): Launches setup wizard if configuration missing
3. **Provider Initialization** ([server.js:83-88]()): Creates `ProviderManager` instance, calls `initialize()` to load providers
4. **Service Initialization** ([server.js:91-98]()): Creates `MultiProviderQuestionGenerator`, manually sets `providerManager` reference, initializes caching
5. **Job System Setup** ([server.js:101-129]()): Initializes `JobStore` (SQLite), `JobQueue`, restores pending jobs, starts `JobProcessor` workers
6. **Route Registration** ([server.js:136-137]()): Mounts `/api/jobs` routes after job system is ready
7. **Error Handling** ([server.js:162]()): Registers global error handler middleware
8. **Server Start** ([server.js:165-187]()): Binds to port, displays security status, shows documentation URL

If initialization fails at any step, the server displays error information and exits with code 1 ([server.js:188-194]()).

**Sources:** [server.js:48-195](), [server.js:200-238]()

## Technology Stack

The system is built on the following technologies:

### Core Dependencies

| Dependency | Version | Purpose |
|------------|---------|---------|
| **express** | 4.18.2 | HTTP server framework |
| **dotenv** | 16.3.1 | Environment variable management |
| **sqlite3** | 5.1.7 | Persistent storage (cache, jobs) |
| **multer** | 1.4.5-lts.1 | File upload handling |
| **cors** | 2.8.5 | Cross-origin resource sharing |

### AI Provider SDKs

| SDK | Purpose |
|-----|---------|
| **@google/generative-ai** (0.2.1) | Google Gemini API client |
| **node-fetch** (2.7.0) | HTTP client for OpenAI, Anthropic, DeepSeek, Kimi APIs |

### Document Processing

| Library | Supported Formats |
|---------|-------------------|
| **pdf-parse** (1.1.1) | PDF text extraction |
| **mammoth** (1.6.0) | DOCX text extraction |
| **officeparser** (4.1.1) | PPTX text extraction |

### Development Tools

| Tool | Purpose |
|------|---------|
| **@scalar/express-api-reference** (0.8.24) | Interactive API documentation at `/docs` |
| **uuid** (13.0.0) | Job ID generation |

**Sources:** [package.json:27-42]()

## API Overview

The system exposes two primary entry points:

### REST API

The Express server at [server.js:12-245]() provides the following endpoint groups:

- **Generation**: `POST /api/generate`, `POST /api/generate-from-files`
- **Jobs**: `POST /api/jobs/create`, `GET /api/jobs/:id`, `GET /api/jobs/:id/status`
- **System**: `GET /api/health`, `GET /api/providers`, `GET /api/current-provider`, `POST /api/switch-provider`
- **Cache**: `GET /api/cache/stats`, `POST /api/cache/clear`
- **Documentation**: `GET /docs` (Scalar UI), `GET /openapi.json`

Authentication mode controlled by `API_MODE` environment variable (public/private). In private mode, requests require `x-api-key` header matching `SERVER_API_KEY`.

### CLI Interface

The command-line tool at `cli/cli.js` provides commands for:

- **Generation**: `generate `, `generate-from-file `
- **Configuration**: `config` (interactive API key management), `test` (provider connection testing)

The CLI shares the same core services (`MultiProviderQuestionGenerator`, `ProviderManager`) as the API server but operates in standalone mode.

**Sources:** [server.js:19-20](), [server.js:136-137](), [package.json:6-17](), [README.md:46-56](), [README.md:60-65]()

## Security Features

The system implements multiple security layers:

1. **API Authentication** ([server.js:170-181]()): Optional `API_MODE=private` requires API key validation
2. **Input Validation**: Text length limits (50-50,000 chars), file size restrictions, format validation
3. **Rate Limiting**: Configurable via `QUEUE_WORKERS` to prevent AI API abuse
4. **Error Sanitization**: `ErrorHandler` class prevents sensitive information leakage in responses
5. **Environment Isolation**: API keys stored in `.env` file, not committed to version control

The server displays security status on startup ([server.js:169-181]()), warning if private mode is enabled without an API key configured.

**Sources:** [server.js:169-181]()

## Next Steps

- **For setup instructions**: See [Installation](#2.1) and [Configuration](#2.2)
- **For API usage**: See [REST API Endpoints](#6.1) and [Quick Start Guide](#2.3)
- **For architecture details**: See [Architecture](#3) and [Core Components](#3.2)
- **For provider integration**: See [AI Provider System](#4) and specific provider pages
- **For advanced features**: See [Advanced Features](#7) for caching, job queues, and parallel processing

**Sources:** [README.md:1-68](), [server.js:1-245]()