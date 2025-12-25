# Development Guide


Relevant source files

The following files were used as context for generating this wiki page:

- [package.json](package.json)
- [providers/baseProvider.js](providers/baseProvider.js)
- [server.js](server.js)





This guide provides technical information for developers who want to contribute to, extend, or maintain the NLP Question Generator codebase. It covers the project architecture from a code perspective, key design patterns, development workflows, and extension points.

For initial setup and configuration, see [Installation](#2.1) and [Configuration](#2.2). For specific implementation details about subsystems, see [Architecture](#3) and [Core Components](#3.2). For adding new AI providers, see [Adding New Providers](#10.2).

---

## Development Environment Setup

### Prerequisites

- **Node.js**: v14.0.0 or higher
- **npm**: v6.0.0 or higher
- **SQLite**: v3.x (included via `sqlite3` package)
- **Git**: For version control

### Initial Setup

1. Clone the repository and install dependencies:
```bash
npm install
```

2. Run the interactive setup wizard to configure API keys:
```bash
npm run setup
```

3. Alternatively, manually create a `.env` file from `env.example` and configure API keys.

### Available Development Scripts

The [package.json:9-17]() defines these npm scripts:

| Script | Command | Purpose |
|--------|---------|---------|
| `npm start` | `node server.js` | Start the HTTP server |
| `npm run dev` | `node server.js` | Development mode (same as start) |
| `npm run setup` | `node setup.js` | Interactive first-time setup wizard |
| `npm run config` | `node cli/cli.js config` | Configure API keys interactively |
| `npm test` | `node cli/cli.js test` | Test provider connections |
| `npm run cli` | `node cli/cli.js` | Run CLI interface |
| `npm run generate-key` | `node utils/generateApiKey.js` | Generate SERVER_API_KEY |

Sources: [package.json:1-43]()

---

## Project Structure

### Directory Layout

```
nlp-question-generator/
├── server.js                    # HTTP server entry point
├── setup.js                     # First-time setup wizard
├── cli/
│   ├── cli.js                  # CLI entry point
│   └── ascii.js                # Terminal UI utilities
├── providers/
│   ├── baseProvider.js         # BaseAIProvider abstract class
│   ├── providerManager.js      # ProviderManager orchestration
│   ├── geminiProvider.js       # Google Gemini implementation
│   ├── openaiProvider.js       # OpenAI GPT implementation
│   ├── anthropicProvider.js    # Claude implementation
│   ├── deepseekProvider.js     # DeepSeek implementation
│   ├── kimiProvider.js         # Kimi (global) implementation
│   ├── kimicnProvider.js       # Kimi China implementation
│   └── localProvider.js        # Local LLM (Ollama) implementation
├── services/
│   └── questionGenerator.js    # MultiProviderQuestionGenerator
├── utils/
│   ├── jobQueue.js             # JobQueue async processing
│   ├── jobProcessor.js         # JobProcessor worker
│   ├── cacheManager.js         # CacheManager with SQLite
│   ├── parallelProcessor.js    # ParallelProcessor batch processing
│   ├── qualityScorer.js        # QualityScorer validation
│   ├── deduplicator.js         # Deduplicator similarity check
│   ├── difficultyBalancer.js   # DifficultyBalancer distribution
│   ├── errorHandler.js         # ErrorHandler utilities
│   └── fileUtils.js            # File upload utilities
├── storage/
│   └── jobStore.js             # JobStore SQLite persistence
├── routes/
│   ├── api.js                  # Main API routes
│   ├── jobRoutes.js            # Job queue endpoints
│   └── streamRoutes.js         # SSE streaming (disabled)
└── public/                      # Static files for testing
```

For detailed module responsibilities, see [Project Structure](#10.1).

Sources: [server.js:1-245](), [package.json:1-43]()

---

## Code Architecture Map

This diagram maps system components to their actual code entities (classes, files, functions):

```mermaid
graph TB
    subgraph "Entry Points"
        ServerJS["server.jsinitializeServer()"]
        CLIJS["cli/cli.jsCLI commands"]
    end
    
    subgraph "Core Service Layer"
        MPQG["services/questionGenerator.jsMultiProviderQuestionGenerator"]
        PM["providers/providerManager.jsProviderManager"]
    end
    
    subgraph "Provider Implementation Layer"
        Base["providers/baseProvider.jsBaseAIProvider"]
        
        Gemini["providers/geminiProvider.jsGeminiProvider"]
        OpenAI["providers/openaiProvider.jsOpenAIProvider"]
        Anthropic["providers/anthropicProvider.jsAnthropicProvider"]
        DeepSeek["providers/deepseekProvider.jsDeepSeekProvider"]
        Kimi["providers/kimiProvider.jsKimiProvider"]
        KimiCN["providers/kimicnProvider.jsKimiCnProvider"]
        Local["providers/localProvider.jsLocalProvider"]
    end
    
    subgraph "Enhancement Layer"
        Cache["utils/cacheManager.jsCacheManager"]
        Quality["utils/qualityScorer.jsQualityScorer"]
        Dedup["utils/deduplicator.jsDeduplicator"]
        Diff["utils/difficultyBalancer.jsDifficultyBalancer"]
        Parallel["utils/parallelProcessor.jsParallelProcessor"]
    end
    
    subgraph "Job System Layer"
        JQ["utils/jobQueue.jsJobQueue"]
        JP["utils/jobProcessor.jsJobProcessor"]
        JS["storage/jobStore.jsJobStore"]
    end
    
    subgraph "HTTP Layer"
        APIRoutes["routes/api.jsExpress Router"]
        JobRoutes["routes/jobRoutes.jsJob endpoints"]
    end
    
    ServerJS --> PM
    ServerJS --> MPQG
    ServerJS --> JQ
    ServerJS --> APIRoutes
    
    CLIJS --> MPQG
    
    APIRoutes --> MPQG
    JobRoutes --> JQ
    
    MPQG --> PM
    MPQG --> Cache
    MPQG --> Quality
    MPQG --> Dedup
    MPQG --> Diff
    MPQG --> Parallel
    
    PM --> Base
    Gemini -.extends.-> Base
    OpenAI -.extends.-> Base
    Anthropic -.extends.-> Base
    DeepSeek -.extends.-> Base
    Kimi -.extends.-> Base
    KimiCN -.extends.-> Base
    Local -.extends.-> Base
    
    JQ --> JS
    JP --> JQ
    JP --> MPQG
```

**Key Code Entities:**

- **Entry Points**: `initializeServer()` in [server.js:48-195](), CLI commands in `cli/cli.js`
- **Core Services**: `MultiProviderQuestionGenerator` class, `ProviderManager` class
- **Base Classes**: `BaseAIProvider` in [providers/baseProvider.js:6-632]()
- **Enhancement Utilities**: Five separate classes for quality improvement
- **Job System**: Three cooperating classes for async processing

Sources: [server.js:1-245](), [providers/baseProvider.js:1-632]()

---

## Server Initialization Sequence

This diagram shows the actual initialization flow with specific function calls and dependencies:

```mermaid
sequenceDiagram
    participant Main as "server.jsrequire.main"
    participant Init as "initializeServer()"
    participant Setup as "checkSetupNeeded()"
    participant PM as "ProviderManager"
    participant QG as "MultiProviderQuestionGenerator"
    participant JS as "JobStore"
    participant JQ as "JobQueue"
    participant JP as "JobProcessor"
    participant Express as "Express App"
    
    Main->>Init: Call initializeServer()
    Init->>Setup: checkSetupNeeded()
    Setup-->>Init: {shouldSetup: bool, reason: string}
    
    alt Setup Needed
        Init->>Init: Run setup wizard
        Init->>Main: process.exit(0)
    end
    
    Init->>PM: new ProviderManager()
    Init->>PM: providerManager.initialize()
    PM-->>Init: Providers loaded
    
    Init->>Init: app.locals.providerManager = providerManager
    
    Init->>QG: new MultiProviderQuestionGenerator({})
    Init->>QG: questionGenerator.providerManager = app.locals.providerManager
    Init->>QG: questionGenerator.initialize()
    QG-->>Init: Generator initialized
    
    Init->>Init: app.locals.questionGenerator = questionGenerator
    
    Init->>JS: new JobStore({enabled: true/false})
    Init->>JS: jobStore.initialize()
    JS-->>Init: Database ready
    
    Init->>JQ: new JobQueue({jobStore, maxConcurrent})
    Init->>JQ: jobQueue.restore()
    JQ->>JS: Load pending jobs
    JS-->>JQ: Pending jobs array
    
    Init->>JP: new JobProcessor(jobQueue, questionGenerator)
    Init->>JP: jobProcessor.start()
    JP-->>Init: Workers started
    
    Init->>Express: app.listen(PORT)
    Express-->>Main: Server running
```

**Critical Initialization Points:**

1. **Setup Check** [server.js:50-76](): Validates `.env` exists and contains at least one API key
2. **Provider Manager** [server.js:83-88](): Must initialize before question generator
3. **Shared Instance** [server.js:95](): `questionGenerator.providerManager` manually set to reuse instance
4. **Job Restoration** [server.js:116](): `jobQueue.restore()` reloads pending jobs after restart
5. **Worker Start** [server.js:121](): `jobProcessor.start()` begins background processing

Sources: [server.js:48-195]()

---

## Key Design Patterns

### 1. Abstract Provider Pattern

All AI providers extend `BaseAIProvider` and implement a standard interface:

**Required Methods:**
- `validateConfig()` - Validate API keys and configuration [baseProvider.js:30-32]()
- `generateQuestions(text, options)` - Core generation method [baseProvider.js:40-42]()
- `testConnection()` - Verify provider availability [baseProvider.js:56-58]()
- `isConfigured()` - Check if provider has valid config [baseProvider.js:77-79]()

**Provided Utilities:**
- `buildPrompt(text, options)` - Chain of Thought prompt engineering [baseProvider.js:529-631]()
- `safeJSONParse(rawResponse)` - Robust JSON parsing [baseProvider.js:87-184]()
- `standardizeResponse(response, numQuestions)` - Normalize output format [baseProvider.js:432-518]()
- `splitTextIntoChunks(text, maxChars)` - Text chunking [baseProvider.js:371-424]()
- `getBloomInstructions(level)` - Bloom's Taxonomy guidance [baseProvider.js:319-363]()

### 2. Dependency Injection

Components receive dependencies through constructor injection:

```javascript
// ProviderManager injected into MultiProviderQuestionGenerator
const questionGenerator = new MultiProviderQuestionGenerator({});
questionGenerator.providerManager = app.locals.providerManager;

// JobStore injected into JobQueue
const jobQueue = new JobQueue({
    enabled: process.env.QUEUE_ENABLED !== 'false',
    maxConcurrent: parseInt(process.env.QUEUE_WORKERS) || 3,
    jobStore: jobStore
});

// JobQueue + QuestionGenerator injected into JobProcessor
const jobProcessor = new JobProcessor(jobQueue, questionGenerator);
```

This pattern enables:
- Testing with mock implementations
- Shared instance management (e.g., single ProviderManager)
- Runtime configuration flexibility

Sources: [server.js:83-125]()

### 3. Middleware Pipeline

Express app uses middleware chain for request processing:

```javascript
app.use(cors());                          // CORS headers
app.use(express.json({ limit: '10mb' })); // JSON body parser
app.use('/api', apiRoutes);               // API routing
app.use(ErrorHandler.expressErrorHandler); // Global error handler
```

API routes further use authentication middleware:
- Public mode: No authentication
- Private mode: `SERVER_API_KEY` validation

Sources: [server.js:16-20](), [server.js:162]()

### 4. Factory Pattern with Registry

`ProviderManager` maintains a registry of provider instances:

```javascript
this.providers = new Map();
// Registry populated with provider name → instance mappings
// e.g., 'gemini' → GeminiProvider, 'openai' → OpenAIProvider
```

Provider selection uses factory pattern:
- `getProvider(name)` - Get specific provider by name
- Smart routing - Automatic selection based on cost/performance

### 5. Builder Pattern

`BaseAIProvider.buildPrompt()` constructs complex prompts using builder pattern:

1. Base template with Chain of Thought instructions
2. Bloom's Taxonomy level insertion via `getBloomInstructions(level)`
3. Difficulty specification
4. Quality standards examples
5. JSON output format specification

Sources: [providers/baseProvider.js:529-631]()

---

## Component Interaction Patterns

### Pattern 1: Question Generation Request Flow

```mermaid
flowchart LR
    Client["Client Request"]
    
    subgraph "routes/api.js"
        Route["/api/generate endpoint"]
    end
    
    subgraph "services/questionGenerator.js"
        GenMethod["generateQuestions()"]
        CacheCheck{"checkCache()"}
        ParallelCheck{"parallel enabled?"}
    end
    
    subgraph "providers/providerManager.js"
        GetProv["getProvider(name)"]
    end
    
    subgraph "providers/geminiProvider.js"
        GenQs["generateQuestions()"]
        BuildPrompt["buildPrompt()"]
        APICall["API call to Gemini"]
        Parse["safeJSONParse()"]
        Standardize["standardizeResponse()"]
    end
    
    subgraph "Enhancement Pipeline"
        Score["qualityScorer.scoreAndFilter()"]
        Dedup["deduplicator.removeDuplicates()"]
        Balance["difficultyBalancer.balance()"]
    end
    
    Client --> Route
    Route --> GenMethod
    GenMethod --> CacheCheck
    CacheCheck -->|miss| ParallelCheck
    ParallelCheck -->|no| GetProv
    GetProv --> GenQs
    GenQs --> BuildPrompt
    BuildPrompt --> APICall
    APICall --> Parse
    Parse --> Standardize
    Standardize --> Score
    Score --> Dedup
    Dedup --> Balance
    Balance --> Client
```

**Key Code Paths:**

1. **Route Handler**: `POST /api/generate` in `routes/api.js`
2. **Service Method**: `MultiProviderQuestionGenerator.generateQuestions()`
3. **Provider Selection**: `ProviderManager.getProvider()`
4. **Provider Execution**: Provider's `generateQuestions()` method
5. **Prompt Building**: `BaseAIProvider.buildPrompt()` [baseProvider.js:529-631]()
6. **Response Parsing**: `BaseAIProvider.safeJSONParse()` [baseProvider.js:87-184]()
7. **Standardization**: `BaseAIProvider.standardizeResponse()` [baseProvider.js:432-518]()
8. **Quality Pipeline**: Sequential calls to scorer, deduplicator, balancer

Sources: [providers/baseProvider.js:87-631]()

### Pattern 2: Async Job Processing

```mermaid
sequenceDiagram
    participant Client
    participant JobRoute as "routes/jobRoutes.jsPOST /api/jobs/create"
    participant JQ as "JobQueue"
    participant JS as "JobStoreSQLite DB"
    participant JP as "JobProcessor(Background Worker)"
    participant QG as "QuestionGenerator"
    
    Client->>JobRoute: POST /api/jobs/create{text, options}
    JobRoute->>JQ: addJob(jobData)
    JQ->>JS: INSERT INTO jobs
    JS-->>JQ: job_id
    JQ-->>JobRoute: {jobId, status: 'pending'}
    JobRoute-->>Client: {jobId: '123...'}
    
    Note over Client: Client can disconnect
    
    JP->>JQ: processJobs() loop
    JQ->>JS: SELECT * FROM jobsWHERE status='pending'
    JS-->>JQ: pending jobs
    
    loop For each job
        JQ->>JP: Process job
        JP->>JQ: updateJobStatus('processing')
        JQ->>JS: UPDATE jobs SET status='processing'
        JP->>QG: generateQuestions(text, options)
        QG-->>JP: result
        JP->>JQ: completeJob(jobId, result)
        JQ->>JS: UPDATE jobs SETstatus='completed',result=...
    end
    
    Client->>JobRoute: GET /api/jobs/:id/status
    JobRoute->>JS: SELECT status FROM jobs
    JS-->>JobRoute: {status: 'completed'}
    JobRoute-->>Client: {status: 'completed'}
    
    Client->>JobRoute: GET /api/jobs/:id
    JobRoute->>JS: SELECT * FROM jobs
    JS-->>JobRoute: Full job data
    JobRoute-->>Client: {result: [...]}
```

**Key Components:**

- **JobQueue** [utils/jobQueue.js](): In-memory queue with SQLite persistence
- **JobStore** [storage/jobStore.js](): SQLite database for job durability
- **JobProcessor** [utils/jobProcessor.js](): Background worker pool
- **Job States**: `pending` → `processing` → `completed` / `failed`

Sources: [server.js:100-137]()

---

## Extension Points

### Adding New AI Providers

See [Adding New Providers](#10.2) for detailed guide. Key steps:

1. Create new file in `providers/` directory
2. Extend `BaseAIProvider` class
3. Implement required methods:
   - `validateConfig()`
   - `generateQuestions(text, options)`
   - `testConnection()`
   - `isConfigured()`
4. Register in `ProviderManager.initialize()`

### Adding New Enhancement Utilities

Current enhancement utilities follow this pattern:

**Interface Contract:**
```javascript
class EnhancementUtility {
    constructor(options = {}) {
        // Initialize with options
    }
    
    async process(questions, options) {
        // Process questions array
        // Return modified questions array
    }
}
```

**Integration:**
Add to `MultiProviderQuestionGenerator` pipeline after generation.

### Adding New API Endpoints

1. Create route handler in `routes/` directory
2. Add middleware if needed (authentication, validation)
3. Register router in [server.js:20]() or [server.js:137]()
4. Document in `openapi.json` for automatic API docs

Sources: [providers/baseProvider.js:6-79](), [server.js:20](), [server.js:137]()

---

## Coding Conventions

### Error Handling

**Pattern**: Throw descriptive errors, catch at boundary

```javascript
// Throw detailed errors in utility functions
if (!apiKey) {
    throw new Error('GEMINI_API_KEY environment variable is not set');
}

// Catch at API boundary
app.use(ErrorHandler.expressErrorHandler);
```

**Error Handler** [utils/errorHandler.js](): Centralized error formatting and logging

### Configuration

**Pattern**: Environment variables with defaults

```javascript
const enabled = process.env.QUEUE_ENABLED !== 'false';
const workers = parseInt(process.env.QUEUE_WORKERS) || 3;
const port = process.env.PORT || 3000;
```

All configuration documented in [Environment Variables](#9.1).

### Logging

**Pattern**: Consistent logging with context

```javascript
console.log(`✓ Provider initialized: ${this.name}`);
console.warn(`⚠ Missing optional config: ${key}`);
console.error(`❌ Initialization failed: ${error.message}`);
```

**CLI UI Utilities** [cli/ascii.js](): Formatted output helpers

### Async/Await

**Pattern**: Prefer async/await over callbacks

```javascript
async function initializeServer() {
    await providerManager.initialize();
    await questionGenerator.initialize();
    await jobStore.initialize();
}
```

Always use try-catch for error handling in async functions.

### Module Exports

**Pattern**: Export class constructors

```javascript
class MyClass { }
module.exports = MyClass;

// Usage
const MyClass = require('./myClass');
const instance = new MyClass();
```

Sources: [server.js:48-195](), [providers/baseProvider.js:1-632]()

---

## Development Workflow

### 1. Local Development

```bash
# Start development server
npm run dev

# Server starts on http://localhost:3000
# API documentation at http://localhost:3000/docs
```

### 2. Testing Changes

```bash
# Test provider connections
npm test

# Or test via CLI
npm run cli generate "Your test text here" --provider gemini --num 5
```

### 3. Configuration Management

```bash
# Interactive configuration
npm run config

# Generate new API key for server authentication
npm run generate-key
```

### 4. Debugging

**Enable verbose logging:**
```bash
NODE_ENV=development npm start
```

**Debug JSON parsing issues:**
The `safeJSONParse()` method [baseProvider.js:87-184]() saves debug files when parsing fails:
- Files named `debug-json-error-{timestamp}.txt`
- Contains original response, processed response, and error context

**Monitor job processing:**
Check SQLite database directly:
```bash
sqlite3 data/jobs.db
SELECT * FROM jobs WHERE status='failed';
```

### 5. Adding Features

**Standard workflow:**
1. Create feature branch
2. Implement changes following existing patterns
3. Test with at least one provider
4. Update API documentation if adding endpoints
5. Update relevant wiki pages

Sources: [package.json:9-17](), [providers/baseProvider.js:173-183]()

---

## Common Development Tasks

### Task 1: Modify Prompt Template

The prompt template is in `BaseAIProvider.buildPrompt()` [baseProvider.js:529-631]().

**Key sections:**
- Chain of Thought instructions [baseProvider.js:549-578]()
- Quality standards examples [baseProvider.js:583-606]()
- JSON output format [baseProvider.js:613-628]()

### Task 2: Adjust Quality Thresholds

Quality scoring configuration is in `QualityScorer` class [utils/qualityScorer.js]().

**Configurable parameters:**
- Minimum quality score threshold
- Maximum retry attempts
- Scoring model selection

### Task 3: Modify Caching Behavior

Cache configuration is in `CacheManager` class [utils/cacheManager.js]().

**Key settings:**
- Cache TTL (time-to-live)
- Cache key generation strategy
- SQLite database location

### Task 4: Add New Difficulty Level

Difficulty validation is in `BaseAIProvider.standardizeResponse()` [baseProvider.js:494-497]().

Currently supports: `easy`, `medium`, `hard`

To add new level:
1. Update validation array [baseProvider.js:494]()
2. Update `DifficultyBalancer` logic [utils/difficultyBalancer.js]()
3. Update prompt instructions [baseProvider.js:577]()

Sources: [providers/baseProvider.js:432-631]()

---

## Testing Strategies

### Provider Connection Testing

```bash
npm test
```

Tests each configured provider's connection and basic functionality.

### API Testing

Use the Scalar API documentation interface at `http://localhost:3000/docs` for interactive testing.

**Manual testing with curl:**
```bash
# Generate questions
curl -X POST http://localhost:3000/api/generate \
  -H "Content-Type: application/json" \
  -d '{"text":"Your text here","numQuestions":5,"provider":"gemini"}'

# Create async job
curl -X POST http://localhost:3000/api/jobs/create \
  -H "Content-Type: application/json" \
  -d '{"text":"Your text here","numQuestions":10}'

# Check job status
curl http://localhost:3000/api/jobs/{jobId}/status
```

### Unit Testing

Currently no automated test framework. Manual testing recommended for:
- Individual provider implementations
- Enhancement utilities (quality scorer, deduplicator, etc.)
- Job queue functionality

For implementation details, see [Testing](#10.3).

---

## Performance Considerations

### Rate Limiting

Each provider implements its own rate limiting:
- Exponential backoff on API errors
- Configurable retry attempts
- Sleep between requests in batch processing

### Memory Management

**Large text handling:**
- Text truncation at 20,000 characters (configurable)
- Chunking for texts exceeding limits [baseProvider.js:371-424]()
- Parallel processing for large batches [utils/parallelProcessor.js]()

**Cache management:**
- SQLite database for persistent caching
- Automatic cache expiration based on TTL
- Manual cache clearing via API endpoints

### Concurrency

**Job queue workers:**
- Configurable via `QUEUE_WORKERS` environment variable
- Default: 3 concurrent workers [server.js:111]()
- Prevents overwhelming external APIs

Sources: [server.js:111](), [providers/baseProvider.js:371-424]()

---

## Security Considerations

### API Key Management

**Never commit API keys to version control:**
- Use `.env` file (gitignored)
- Set via environment variables in production
- Use `npm run config` for secure key entry

### Server Authentication

**Private mode:**
```bash
API_MODE=private
SERVER_API_KEY=your-generated-key
```

Generate key: `npm run generate-key`

**Public mode** (development only):
```bash
API_MODE=public
```

### Input Validation

All user inputs validated before processing:
- Text length limits (50-50,000 characters)
- Number of questions limits (1-100)
- File size limits (10MB) [server.js:17]()
- File type validation (PDF, DOCX, PPTX, TXT)

Sources: [server.js:17](), [server.js:170-181]()

---

## Troubleshooting Development Issues

### Issue: Provider Not Found

**Symptom:** `Provider 'xyz' not found or not configured`

**Solution:**
1. Check provider is registered in `ProviderManager.initialize()`
2. Verify API key in `.env` file
3. Run `npm run config` to configure
4. Restart server

### Issue: JSON Parsing Failures

**Symptom:** `JSON Parse Error: Unexpected token...`

**Solution:**
1. Check `debug-json-error-*.txt` files for raw response
2. Review AI provider output format
3. Adjust `safeJSONParse()` or `fixCommonJSONErrors()` if needed [baseProvider.js:87-312]()
4. Consider adjusting prompt to emphasize JSON format

### Issue: Job Queue Not Processing

**Symptom:** Jobs stuck in `pending` state

**Solution:**
1. Verify `QUEUE_ENABLED=true` in `.env`
2. Check `JobProcessor` started [server.js:121]()
3. Check logs for worker errors
4. Verify SQLite database accessible at `data/jobs.db`

### Issue: Memory Issues with Large Texts

**Symptom:** Node.js heap out of memory errors

**Solution:**
1. Enable parallel processing for large batches
2. Reduce chunk size in `splitTextIntoChunks()` [baseProvider.js:371-424]()
3. Increase Node.js heap size: `node --max-old-space-size=4096 server.js`

Sources: [providers/baseProvider.js:87-424](), [server.js:121]()

---

This development guide provides the foundation for working with the codebase. For specific subsystems, refer to:
- [Project Structure](#10.1) - Detailed directory organization
- [Adding New Providers](#10.2) - Provider implementation guide  
- [Testing](#10.3) - Testing approaches and tools