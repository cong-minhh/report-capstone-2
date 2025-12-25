# Configuration Reference


Relevant source files

The following files were used as context for generating this wiki page:

- [env.example](env.example)





This document provides a comprehensive reference for all configuration options in the NLP Question Generator system. It covers the configuration system architecture, available configuration sources, and how configuration values flow through system initialization.

For detailed information about specific configuration options:
- See [Environment Variables](#9.1) for a complete list of all environment variables with descriptions and defaults
- See [Feature Flags](#9.2) for feature toggle environment variables

For initial setup and configuration management tools, see [Configuration](#2.2), [Configuration CLI](#8.1), and [Setup Wizard](#8.2).

## Configuration System Overview

The system uses environment variables as its primary configuration mechanism. Configuration is loaded from multiple sources in the following priority order:

1. **Process environment variables** - Highest priority
2. **`.env` file** - Loaded automatically via `dotenv` package
3. **Default values** - Hardcoded fallbacks in code

Configuration is validated at system startup. Missing required configuration (e.g., API keys when no default provider is configured) triggers the interactive setup wizard.

**Configuration Flow Through System**

```mermaid
graph TB
    EnvFile[".env file"]
    EnvVars["process.env"]
    CliSetup["CLI Setup Wizardcli/setup.js"]
    CliConfig["CLI Config Toolcli/config.js"]
    
    subgraph "Configuration Sources"
        EnvExample["env.exampleTemplate"]
        SystemEnv["System EnvironmentVariables"]
    end
    
    subgraph "Configuration Loading"
        DotenvLoad["dotenv.config()server/index.js"]
        EnvAccess["process.env.KEY"]
    end
    
    subgraph "Component Initialization"
        CheckSetup["checkSetupNeeded()lib/setup/setupChecker.js"]
        PMInit["ProviderManager.initialize()Validates API keys"]
        QGInit["QuestionGenerator.initialize()Reads feature flags"]
        JSInit["JobStore.initialize()Reads queue config"]
        JQInit["JobQueue.initialize()Reads worker count"]
    end
    
    subgraph "Runtime Configuration"
        APIKeys["API_KEY validationper provider"]
        FeatureFlags["Feature flag checksCACHE_ENABLED, etc"]
        ServerConfig["Server settingsPORT, API_MODE"]
    end
    
    EnvExample -.template.-> CliSetup
    EnvExample -.template.-> CliConfig
    
    CliSetup --> EnvFile
    CliConfig --> EnvFile
    SystemEnv --> EnvVars
    EnvFile --> DotenvLoad
    DotenvLoad --> EnvVars
    EnvVars --> EnvAccess
    
    EnvAccess --> CheckSetup
    CheckSetup -->|Missing config| CliSetup
    CheckSetup -->|Valid| PMInit
    
    PMInit --> APIKeys
    PMInit --> QGInit
    QGInit --> FeatureFlags
    QGInit --> JSInit
    JSInit --> JQInit
    JQInit --> ServerConfig
```

Sources: [env.example:1-77]()

## Configuration Sources

### env.example Template

The `env.example` file serves as the authoritative template for all configuration options. It contains:
- All available configuration keys
- Default values for optional settings
- Comments explaining each option
- Links to provider websites for obtaining API keys

Sources: [env.example:1-77]()

### Interactive Setup Wizard

The setup wizard (`npm run setup`) provides a guided configuration experience:
- Detects missing `.env` file
- Prompts for API keys interactively
- Validates API keys by testing connections
- Writes validated configuration to `.env`
- Offers to set a default provider

This runs automatically on first server start if no `.env` file exists.

### Configuration CLI Tool

The configuration management CLI (`npm run config`) allows runtime configuration updates:
- List all configured providers
- Add or update API keys
- Test provider connections
- Set default provider
- View current configuration

## Configuration Categories

The system organizes configuration into the following categories:

### Provider API Keys

API keys for external AI providers. At least one provider must be configured for the system to function.

| Variable | Provider | Required |
|----------|----------|----------|
| `GEMINI_API_KEY` | Google Gemini | Conditional* |
| `OPENAI_API_KEY` | OpenAI GPT models | Conditional* |
| `ANTHROPIC_API_KEY` | Anthropic Claude | Conditional* |
| `DEEPSEEK_API_KEY` | DeepSeek | Conditional* |
| `KIMI_API_KEY` | Kimi AI (Global) | Conditional* |
| `KIMICN_API_KEY` | Kimi AI (China) | Conditional* |

*At least one API key must be configured

Sources: [env.example:1-14]()

### Provider Selection

| Variable | Purpose | Default |
|----------|---------|---------|
| `DEFAULT_PROVIDER` | Primary provider for question generation | `kimicn` |
| `QUALITY_SCORER_PROVIDER` | Provider for quality scoring | `gemini` |
| `SMART_ROUTING_ENABLED` | Enable intelligent provider selection | `true` |
| `ROUTING_PRIORITY` | Routing strategy: `cost`, `performance`, `balanced` | `balanced` |

Sources: [env.example:16-18](), [env.example:69-71]()

### Server Configuration

| Variable | Purpose | Default |
|----------|---------|---------|
| `PORT` | HTTP server port | `3000` |
| `NODE_ENV` | Environment mode | `development` |
| `API_MODE` | Authentication: `public` or `private` | `public` |
| `SERVER_API_KEY` | API key for private mode | - |

Sources: [env.example:20-29]()

### Performance Features

| Variable | Purpose | Default |
|----------|---------|---------|
| `CACHE_ENABLED` | Enable semantic caching | `true` |
| `CACHE_TTL_DAYS` | Cache entry lifetime | `30` |
| `CACHE_MAX_ENTRIES` | Maximum cache size | `1000` |
| `PARALLEL_ENABLED` | Enable parallel processing | `true` |
| `PARALLEL_CHUNK_SIZE` | Questions per chunk | `10` |
| `PARALLEL_MAX_WORKERS` | Concurrent workers | `5` |
| `STREAMING_ENABLED` | Enable SSE streaming | `true` |

Sources: [env.example:31-42]()

### Quality Enhancement

| Variable | Purpose | Default |
|----------|---------|---------|
| `QUALITY_SCORING_ENABLED` | Enable AI quality evaluation | `false` |
| `QUALITY_MIN_SCORE` | Minimum acceptable score (1-10) | `6` |
| `QUALITY_MAX_RETRIES` | Regeneration attempts | `2` |
| `QUALITY_QUICK_SCORE` | Use faster scoring | `true` |
| `DEDUP_ENABLED` | Enable deduplication | `true` |
| `DEDUP_THRESHOLD` | Similarity threshold (0-100) | `85` |
| `DEDUP_COMPARE_OPTIONS` | Compare answer options | `true` |
| `DEDUP_KEEP_BEST` | Keep highest quality duplicate | `true` |
| `DIFFICULTY_BALANCE_ENABLED` | Balance difficulty distribution | `true` |
| `DIFFICULTY_BALANCE_TOLERANCE` | Acceptable imbalance (0.0-1.0) | `0.10` |
| `DIFFICULTY_BALANCE_MAX_RETRIES` | Rebalancing attempts | `2` |

Sources: [env.example:44-61]()

### Error Handling & Resilience

| Variable | Purpose | Default |
|----------|---------|---------|
| `ERROR_MAX_RETRIES` | Maximum retry attempts | `3` |
| `ERROR_BASE_DELAY` | Initial retry delay (ms) | `1000` |
| `ERROR_MAX_DELAY` | Maximum retry delay (ms) | `30000` |
| `ERROR_CIRCUIT_BREAKER_THRESHOLD` | Failures before circuit opens | `5` |

Sources: [env.example:63-67]()

### Job Queue

| Variable | Purpose | Default |
|----------|---------|---------|
| `QUEUE_ENABLED` | Enable asynchronous job processing | `true` |
| `QUEUE_WORKERS` | Number of concurrent workers | `3` |

Sources: [env.example:73-75]()

## Configuration Initialization Flow

**Component-Level Configuration Usage**

```mermaid
graph LR
    subgraph "Configuration Access Pattern"
        EnvVar["process.env.VAR_NAME"]
        DefaultVal["|| defaultValue"]
        BoolParse["=== 'true'"]
        IntParse["parseInt()"]
    end
    
    subgraph "ProviderManager"
        PM_Keys["API key validationPROVIDER_API_KEY"]
        PM_Default["DEFAULT_PROVIDERprovider selection"]
        PM_Routing["SMART_ROUTING_ENABLEDROUTING_PRIORITY"]
    end
    
    subgraph "QuestionGenerator"
        QG_Cache["CACHE_ENABLEDCACHE_TTL_DAYSCACHE_MAX_ENTRIES"]
        QG_Quality["QUALITY_SCORING_ENABLEDQUALITY_MIN_SCOREQUALITY_MAX_RETRIES"]
        QG_Dedup["DEDUP_ENABLEDDEDUP_THRESHOLD"]
        QG_Diff["DIFFICULTY_BALANCE_ENABLEDTOLERANCE"]
    end
    
    subgraph "JobQueue & JobStore"
        JQ_Enabled["QUEUE_ENABLED"]
        JQ_Workers["QUEUE_WORKERS"]
    end
    
    subgraph "ParallelProcessor"
        PP_Enabled["PARALLEL_ENABLED"]
        PP_Chunk["PARALLEL_CHUNK_SIZE"]
        PP_Workers["PARALLEL_MAX_WORKERS"]
    end
    
    subgraph "Express Server"
        Server_Port["PORT"]
        Server_Auth["API_MODESERVER_API_KEY"]
    end
    
    EnvVar --> BoolParse
    EnvVar --> IntParse
    EnvVar --> DefaultVal
    
    BoolParse --> PM_Routing
    BoolParse --> QG_Cache
    BoolParse --> QG_Quality
    BoolParse --> JQ_Enabled
    BoolParse --> PP_Enabled
    
    IntParse --> QG_Quality
    IntParse --> QG_Dedup
    IntParse --> JQ_Workers
    IntParse --> PP_Chunk
    IntParse --> PP_Workers
    IntParse --> Server_Port
    
    DefaultVal --> PM_Keys
    DefaultVal --> PM_Default
    DefaultVal --> Server_Auth
```

Sources: [env.example:1-77]()

### Configuration Validation Points

The system validates configuration at multiple stages:

1. **Startup Validation** - `checkSetupNeeded()` verifies:
   - `.env` file exists
   - At least one provider API key is configured
   - Default provider is set

2. **Provider Initialization** - Each provider's `isConfigured()` method checks:
   - Required API key is present
   - API key format is valid (basic validation)

3. **Component Initialization** - Services validate:
   - Feature flag dependencies (e.g., quality scoring requires a configured provider)
   - Numeric ranges (e.g., `QUALITY_MIN_SCORE` between 1-10)
   - Enumerated values (e.g., `ROUTING_PRIORITY` in allowed set)

4. **Runtime Validation** - API endpoints validate:
   - Provider exists and is configured before use
   - Request parameters match feature flag states

**Configuration Validation Flow**

```mermaid
flowchart TD
    Start["Server Start"]
    
    LoadEnv["Load .envdotenv.config()"]
    CheckFile{"checkSetupNeeded().env exists?"}
    CheckKeys{"At least oneAPI key set?"}
    
    RunWizard["Run Setup Wizardcli/setup.js"]
    
    InitPM["ProviderManager.initialize()"]
    ValidateProviders["For each provider:isConfigured()"]
    
    InitQG["QuestionGenerator.initialize()"]
    ValidateFeatures["Validate feature flagsnumeric rangesenum values"]
    
    InitQueue["JobQueue.initialize()"]
    ValidateQueue["Validate QUEUE_WORKERS > 0"]
    
    StartServer["Start Express Server"]
    RuntimeValidation["Runtime validationper request"]
    
    Start --> LoadEnv
    LoadEnv --> CheckFile
    CheckFile -->|No| RunWizard
    CheckFile -->|Yes| CheckKeys
    CheckKeys -->|No| RunWizard
    CheckKeys -->|Yes| InitPM
    
    RunWizard --> LoadEnv
    
    InitPM --> ValidateProviders
    ValidateProviders --> InitQG
    InitQG --> ValidateFeatures
    ValidateFeatures --> InitQueue
    InitQueue --> ValidateQueue
    ValidateQueue --> StartServer
    StartServer --> RuntimeValidation
```

Sources: [env.example:1-77]()

## Configuration Security Considerations

### API Key Protection

- **Never commit** `.env` file to version control (already in `.gitignore`)
- **Use environment variables** in production instead of `.env` files
- **Rotate keys regularly** using the CLI config tool
- **Set restrictive permissions** on `.env` file: `chmod 600 .env`

### API Authentication

When `API_MODE=private`, all API endpoints require the `x-api-key` header:

```
x-api-key: 
```

Generate strong random keys for production:
```bash
# Example: Generate 32-character random key
openssl rand -hex 16
```

### Production Recommendations

| Setting | Development | Production |
|---------|-------------|------------|
| `API_MODE` | `public` | `private` |
| `NODE_ENV` | `development` | `production` |
| `SERVER_API_KEY` | Empty | Strong random key |
| `CACHE_ENABLED` | `true` | `true` |
| `QUALITY_SCORING_ENABLED` | `false` | `true` (if budget allows) |

Sources: [env.example:24-29]()

## Configuration Overrides

Configuration can be overridden at runtime through various mechanisms:

### Request-Level Overrides

API requests can override certain configuration options:

- `provider` parameter overrides `DEFAULT_PROVIDER`
- `difficulty` parameter affects balance calculations
- `numQuestions` affects parallel processing chunk distribution

### Provider-Level Configuration

Some providers support additional configuration through their API key format or require specific environment setup. See individual provider documentation in [AI Provider System](#4).

## Related Documentation

- **[Environment Variables](#9.1)** - Complete reference for all environment variables
- **[Feature Flags](#9.2)** - Detailed documentation of feature toggle flags
- **[Configuration](#2.2)** - Initial configuration setup guide
- **[Configuration CLI](#8.1)** - Using the CLI tool to manage configuration
- **[Setup Wizard](#8.2)** - First-time setup process
- **[Production Configuration](#11.1)** - Production deployment configuration best practices

Sources: [env.example:1-77]()