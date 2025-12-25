# API Reference


Relevant source files

The following files were used as context for generating this wiki page:

- [routes/api.js](routes/api.js)
- [server.js](server.js)





This document provides a comprehensive reference for the REST API exposed by the NLP Question Generator system. The API enables question generation from text or files, provider management, caching, and job queue operations. 

For detailed information on specific topics, see:
- [REST API Endpoints](#6.1) - Complete endpoint documentation with request/response schemas
- [Authentication](#6.2) - API authentication modes and security configuration
- [File Upload & Processing](#6.3) - Multi-file upload capabilities and text extraction
- [Streaming API](#6.4) - Server-Sent Events streaming for real-time generation
- [Job Queue & Async Processing](#7.2) - Asynchronous job processing endpoints

## API Architecture

The API is built on Express.js and organized into modular route handlers. All API endpoints are prefixed with `/api` and return JSON responses following a standardized format.

```mermaid
graph TB
    subgraph "Client Layer"
        HTTPClient["HTTP Client"]
        WebUI["Web UI"]
        CLI["CLI Tool"]
    end
    
    subgraph "Entry Point"
        Express["Express Server(server.js:12)"]
        CORSMiddleware["CORS Middleware(server.js:16)"]
        JSONParser["JSON Parserlimit: 10mb"]
    end
    
    subgraph "Route Handlers"
        APIRouter["apiRoutes(routes/api.js)"]
        JobRouter["jobRoutes(routes/jobRoutes)"]
        CacheRouter["cacheRoutes(routes/cacheRoutes)"]
    end
    
    subgraph "Middleware"
        AuthMiddleware["authenticate(middleware/auth)"]
        OptionalAuth["optionalAuth(middleware/auth)"]
        UploadMiddleware["multer upload(config/upload)"]
    end
    
    subgraph "Core Services"
        QuestionGen["questionGeneratorapp.locals.questionGenerator"]
        ProviderMgr["providerManagerapp.locals.providerManager"]
        JobQ["jobQueueapp.locals.jobQueue"]
        JobS["jobStoreapp.locals.jobStore"]
    end
    
    HTTPClient --> Express
    WebUI --> Express
    CLI --> Express
    
    Express --> CORSMiddleware
    CORSMiddleware --> JSONParser
    JSONParser --> APIRouter
    JSONParser --> JobRouter
    
    APIRouter --> AuthMiddleware
    APIRouter --> UploadMiddleware
    APIRouter --> QuestionGen
    APIRouter --> ProviderMgr
    
    JobRouter --> JobQ
    JobRouter --> JobS
    
    APIRouter --> CacheRouter
    
    style Express fill:#f9f9f9
    style APIRouter fill:#f9f9f9
    style QuestionGen fill:#f9f9f9
```

**Sources:** [server.js:1-245](), [routes/api.js:1-324]()

## API Response Format

All API endpoints return responses in a standardized format defined by utility functions `createSuccessResponse` and `createErrorResponse`.

### Success Response Structure

```json
{
  "success": true,
  "data": {
    // Endpoint-specific data
  },
  "metadata": {
    // Optional metadata (e.g., file info, timing)
  }
}
```

### Error Response Structure

```json
{
  "success": false,
  "error": "Error message description",
  "statusCode": 400,
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

**Sources:** [routes/api.js:11-12]()

## Endpoint Categories

The API is organized into the following functional categories:

| Category | Base Path | Description | Authentication |
|----------|-----------|-------------|----------------|
| Question Generation | `/api/generate` | Generate questions from text or files | Required in private mode |
| Provider Management | `/api/providers`, `/api/current-provider`, `/api/switch-provider` | Manage AI providers | Mixed (read operations public, write operations authenticated) |
| Job Management | `/api/jobs` | Asynchronous job processing | Required in private mode |
| Cache Management | `/api/cache` | Cache operations and statistics | Required in private mode |
| System | `/api/health`, `/api` | Health checks and API documentation | Public |
| Parallel Processing | `/api/parallel` | Configuration and estimation | Public |

**Sources:** [routes/api.js:14-324](), [server.js:136-137]()

## Request Flow

```mermaid
flowchart TD
    Request["HTTP Request"]
    
    subgraph "Layer 1: Middleware Pipeline"
        CORS["cors()Enable CORS"]
        JSONParse["express.json()Parse JSON body"]
        AuthCheck{"authenticatemiddleware"}
    end
    
    subgraph "Layer 2: Route Handler"
        RouteMatch{"RouteMatching"}
        Validate["Input ValidationvalidateTextInputvalidateNumQuestions"]
    end
    
    subgraph "Layer 3: Service Invocation"
        GetService["Access app.localsquestionGeneratorproviderManagerjobQueue"]
        Execute["Execute ServiceMethod"]
    end
    
    subgraph "Layer 4: Response"
        Format["createSuccessResponseorcreateErrorResponse"]
        Send["res.json()"]
    end
    
    Request --> CORS
    CORS --> JSONParse
    JSONParse --> AuthCheck
    
    AuthCheck -->|"API_MODE=private"| RouteMatch
    AuthCheck -->|"API_MODE=public"| RouteMatch
    AuthCheck -->|"No auth header"| ErrorResponse["401 Unauthorized"]
    
    RouteMatch --> Validate
    Validate -->|"Valid"| GetService
    Validate -->|"Invalid"| ErrorResponse400["400 Bad Request"]
    
    GetService --> Execute
    Execute -->|"Success"| Format
    Execute -->|"Error"| ErrorHandler["ErrorHandlerexpressErrorHandler"]
    
    Format --> Send
    ErrorHandler --> Send
    
    Send --> Response["HTTP Response"]
```

**Sources:** [server.js:15-17](), [routes/api.js:6](), [routes/api.js:21-50]()

## Core API Endpoints

### Question Generation

The primary endpoints for generating quiz questions:

| Method | Path | Purpose | Auth Required |
|--------|------|---------|---------------|
| POST | `/api/generate` | Generate questions from raw text | Yes (private mode) |
| POST | `/api/generate-from-files` | Generate questions from uploaded files | Yes (private mode) |

**Sources:** [routes/api.js:21-118]()

### Provider Management

Endpoints for managing and switching between AI providers:

| Method | Path | Purpose | Auth Required |
|--------|------|---------|---------------|
| GET | `/api/providers` | List all available providers and their status | No |
| GET | `/api/current-provider` | Get currently active provider information | No |
| POST | `/api/switch-provider` | Switch to a different AI provider | Yes (private mode) |

**Sources:** [routes/api.js:123-203]()

### System Endpoints

| Method | Path | Purpose | Auth Required |
|--------|------|---------|---------------|
| GET | `/api/health` | Health check with service status | No |
| GET | `/api` | API documentation and endpoint listing | No |

**Sources:** [routes/api.js:208-273]()

### Cache Endpoints

Mounted at `/api/cache` via `cacheRoutes`:

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/cache/stats` | Get cache statistics |
| POST | `/api/cache/clear` | Clear all cached entries |
| DELETE | `/api/cache/:key` | Delete specific cache entry |

**Sources:** [routes/api.js:276-277]()

### Parallel Processing Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/parallel/config` | Get parallel processing configuration |
| GET | `/api/parallel/estimate` | Estimate time savings for parallel execution |

**Sources:** [routes/api.js:283-322]()

## API Initialization

The API is initialized during server startup with dependency injection of core services:

```mermaid
sequenceDiagram
    participant Server as server.js
    participant Express as Express App
    participant PM as ProviderManager
    participant QG as QuestionGenerator
    participant JS as JobStore
    participant JQ as JobQueue
    participant Routes as API Routes
    
    Server->>Express: Create app instance
    Server->>PM: Initialize ProviderManager
    Server->>Express: app.locals.providerManager = PM
    
    Server->>QG: Create QuestionGenerator
    Server->>QG: Override providerManager reference
    Server->>QG: initialize()
    Server->>Express: app.locals.questionGenerator = QG
    
    Server->>JS: Create JobStore
    Server->>JS: initialize()
    
    Server->>JQ: Create JobQueue(jobStore)
    Server->>JQ: restore() pending jobs
    Server->>Express: app.locals.jobQueue = JQ
    Server->>Express: app.locals.jobStore = JS
    
    Server->>Routes: Mount /api routes
    Server->>Routes: Mount /api/jobs routes
    
    Routes->>Express: Access app.locals.* in handlers
```

**Sources:** [server.js:48-137](), [server.js:83-98]()

## Service Access Pattern

Route handlers access initialized services through `req.app.locals`:

```javascript
// Example from routes/api.js:24
const questionGenerator = req.app.locals.questionGenerator;

// Example from routes/api.js:125
const providerManager = req.app.locals.providerManager;

// Example from job routes
const jobQueue = req.app.locals.jobQueue;
const jobStore = req.app.locals.jobStore;
```

This pattern ensures:
- Services are initialized once during server startup
- All route handlers share the same service instances
- No circular dependencies between route modules
- Clean separation between routes (controllers) and services

**Sources:** [routes/api.js:24](), [routes/api.js:62](), [routes/api.js:125](), [routes/api.js:151](), [routes/api.js:178]()

## Request Validation

Input validation is performed using utility functions before invoking services:

```mermaid
graph LR
    Input["Request Input"]
    
    subgraph "Validation Functions"
        TextVal["validateTextInput50-50,000 chars"]
        NumVal["validateNumQuestions1-50 questions"]
        FileVal["Upload Middlewaremax 10 files, 50MB each"]
    end
    
    subgraph "Validation Response"
        Valid["{ valid: true, value: ... }"]
        Invalid["{ valid: false, error: '...' }"]
    end
    
    subgraph "Handler Action"
        Proceed["Call Service"]
        Reject["Return 400 Error"]
    end
    
    Input --> TextVal
    Input --> NumVal
    Input --> FileVal
    
    TextVal --> Valid
    TextVal --> Invalid
    NumVal --> Valid
    NumVal --> Invalid
    FileVal --> Valid
    FileVal --> Invalid
    
    Valid --> Proceed
    Invalid --> Reject
```

**Sources:** [routes/api.js:7-12](), [routes/api.js:31-39](), [routes/api.js:75-79]()

## API Documentation UI

The system includes interactive API documentation powered by Scalar:

| Resource | Path | Description |
|----------|------|-------------|
| Documentation UI | `/docs` | Interactive API reference with Scalar |
| OpenAPI Spec | `/openapi.json` | OpenAPI 3.0 specification file |

Configuration:

```javascript
// server.js:26-36
app.use('/docs', apiReference({
    spec: { url: '/openapi.json' },
    theme: 'purple',
    layout: 'modern',
    darkMode: true
}));
```

**Sources:** [server.js:25-41](), [server.js:183]()

## Base URL and Port

The API server listens on a configurable port:

```javascript
// server.js:13
const PORT = process.env.PORT || 3000;

// Default base URL
http://localhost:3000/api
```

**Sources:** [server.js:13](), [server.js:165]()

## Error Handling

Global error handling is provided by `ErrorHandler.expressErrorHandler`:

```javascript
// server.js:162
app.use(ErrorHandler.expressErrorHandler);
```

This middleware:
- Catches all unhandled errors from route handlers
- Formats errors into standardized error responses
- Logs errors for debugging
- Returns appropriate HTTP status codes

**Sources:** [server.js:9](), [server.js:162]()

## Service Availability

API endpoint availability depends on system configuration:

```mermaid
graph TB
    Config["Environment Variables"]
    
    subgraph "Feature Flags"
        QueueEnabled["QUEUE_ENABLED"]
        CacheEnabled["CACHE_ENABLED"]
        ParallelEnabled["PARALLEL_ENABLED"]
        APIMode["API_MODE"]
    end
    
    subgraph "Endpoint Availability"
        JobEndpoints["/api/jobs/*Available if QUEUE_ENABLED=true"]
        CacheEndpoints["/api/cache/*Available if CACHE_ENABLED=true"]
        ParallelEndpoints["/api/parallel/*Always available"]
        AuthRequired["Authenticated endpointsrequire SERVER_API_KEY if API_MODE=private"]
    end
    
    Config --> QueueEnabled
    Config --> CacheEnabled
    Config --> ParallelEnabled
    Config --> APIMode
    
    QueueEnabled --> JobEndpoints
    CacheEnabled --> CacheEndpoints
    ParallelEnabled --> ParallelEndpoints
    APIMode --> AuthRequired
```

**Sources:** [server.js:103](), [server.js:110](), [server.js:170-181]()

## Static Files and Public Routes

The server serves static files for testing and documentation:

```javascript
// server.js:23
app.use('/public', express.static(path.join(__dirname, 'public')));
```

This enables:
- Streaming test pages
- Client-side examples
- Static documentation assets

**Sources:** [server.js:22-23]()