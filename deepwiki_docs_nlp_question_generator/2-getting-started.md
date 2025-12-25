# Getting Started


Relevant source files

The following files were used as context for generating this wiki page:

- [README.md](README.md)
- [env.example](env.example)
- [package.json](package.json)





This document provides an overview of setting up and running the NLP Question Generator system for the first time. It covers the essential steps from installation through generating your first questions, whether using the HTTP API or CLI interface.

For detailed installation procedures, see [Installation](#2.1). For comprehensive configuration reference, see [Configuration](#2.2). For step-by-step tutorials with examples, see [Quick Start Guide](#2.3).

## Prerequisites

Before beginning setup, ensure you have:

- **Node.js** version 14.x or higher
- **npm** (bundled with Node.js)
- At least one AI provider API key (Gemini, OpenAI, Anthropic, DeepSeek, Kimi, or a local Ollama instance)
- 100MB+ free disk space for dependencies and cache database

**Sources:** [README.md:1-68](), [package.json:1-43]()

## Setup Overview

The system initialization process involves three phases: installation, configuration, and validation. The process is designed to be straightforward with interactive wizards for first-time users and CLI tools for advanced configuration.

### Setup Workflow Diagram

```mermaid
flowchart TD
    Start["Start"]
    
    Clone["git clone repository"]
    Install["npm install"]
    
    CheckEnv{"Does .envexist?"}
    
    CopyExample["cp env.example .env"]
    RunSetup["npm run setup(Interactive Wizard)"]
    ManualEdit["Manually edit .envAdd API keys"]
    UseConfig["npm run config(CLI Configuration Tool)"]
    
    StartServer["npm start"]
    
    ServerInit["server.jsinitializeServer()"]
    
    CheckSetup{"checkSetupNeeded()API keys present?"}
    
    ForceSetup["Launch setup.jsSetup Wizard"]
    
    InitComponents["Initialize Components:• ProviderManager• MultiProviderQuestionGenerator• JobStore• JobQueue• JobProcessor"]
    
    ServerReady["Server listening on port 3000Ready to accept requests"]
    
    Start --> Clone
    Clone --> Install
    Install --> CheckEnv
    
    CheckEnv -->|No| CopyExample
    CheckEnv -->|Yes| ManualEdit
    
    CopyExample --> RunSetup
    RunSetup --> StartServer
    
    ManualEdit --> UseConfig
    UseConfig --> StartServer
    
    StartServer --> ServerInit
    ServerInit --> CheckSetup
    
    CheckSetup -->|Missing keys| ForceSetup
    ForceSetup --> ServerInit
    
    CheckSetup -->|Configured| InitComponents
    InitComponents --> ServerReady
    
    style StartServer fill:#e1f5ff
    style ForceSetup fill:#ffe1e1
    style ServerReady fill:#e1ffe1
```

**Sources:** [README.md:18-44](), [server.js](), [setup.js](), [cli/cli.js]()

## Installation Steps

The installation process requires cloning the repository and installing dependencies:

```bash
# Clone the repository
git clone https://github.com/cong-minhh/nlp-question-generator

# Navigate to project directory
cd nlp-question-generator

# Install dependencies
npm install
```

This installs all required packages including Express, AI provider SDKs (@google/generative-ai), file parsing libraries (pdf-parse, mammoth, officeparser), and database support (sqlite3).

**Sources:** [README.md:18-26](), [package.json:27-42]()

## Configuration Methods

The system provides three methods for configuration, each suited to different use cases:

| Method | Command | Use Case | Interactive |
|--------|---------|----------|-------------|
| **Setup Wizard** | `npm run setup` | First-time setup, guided experience | Yes |
| **CLI Config Tool** | `npm run config` | Update specific API keys, check provider status | Yes |
| **Manual Editing** | Edit `.env` file | Batch updates, automation, advanced users | No |

### Configuration Files Structure

```mermaid
graph TB
    EnvExample["env.example(Template with all options)"]
    
    DotEnv[".env(Active configuration)"]
    
    SetupScript["setup.jsInteractive Wizard"]
    CliConfig["cli/cli.js configConfiguration Tool"]
    
    EnvVars["Environment VariablesLoaded at runtime"]
    
    ServerJS["server.jsReads process.env"]
    
    ProviderManager["ProviderManagervalidateConfig() checks"]
    
    EnvExample -.template.-> DotEnv
    
    SetupScript -->|Creates/Updates| DotEnv
    CliConfig -->|Updates| DotEnv
    
    DotEnv -->|dotenv.config()| EnvVars
    EnvVars --> ServerJS
    
    ServerJS --> ProviderManager
    
    style DotEnv fill:#e1f5ff
    style EnvVars fill:#ffe1e1
```

**Sources:** [README.md:28-36](), [env.example:1-77](), [setup.js]()

## Essential Configuration Variables

At minimum, you must configure:

1. **AI Provider API Key** - At least one of:
   - `GEMINI_API_KEY`
   - `OPENAI_API_KEY`
   - `ANTHROPIC_API_KEY`
   - `DEEPSEEK_API_KEY`
   - `KIMI_API_KEY`
   - `KIMICN_API_KEY`

2. **Default Provider** - Specify which provider to use:
   ```
   DEFAULT_PROVIDER=gemini
   ```

3. **Server Port** (optional, defaults to 3000):
   ```
   PORT=3000
   ```

See [Configuration](#2.2) for complete variable reference and [Environment Variables](#9.1) for detailed documentation.

**Sources:** [env.example:1-18]()

## Starting the Server

Once configured, start the server:

```bash
npm start
```

The server initialization sequence performs several checks and initializations:

### Server Initialization Sequence

```mermaid
sequenceDiagram
    participant User
    participant server.js
    participant checkSetupNeeded
    participant setupWizard as setup.js
    participant initializeServer
    participant ProviderManager
    participant QuestionGenerator as MultiProviderQuestionGenerator
    participant JobStore
    participant JobQueue
    
    User->>server.js: npm start
    
    server.js->>checkSetupNeeded: Check configuration
    
    alt Missing API keys
        checkSetupNeeded->>setupWizard: Launch interactive wizard
        setupWizard->>User: Prompt for API keys
        User->>setupWizard: Enter API keys
        setupWizard->>setupWizard: Write .env file
    end
    
    server.js->>initializeServer: Initialize components
    
    initializeServer->>ProviderManager: initialize()
    ProviderManager->>ProviderManager: Load provider instances
    ProviderManager->>ProviderManager: Validate configurations
    ProviderManager-->>initializeServer: Ready
    
    initializeServer->>QuestionGenerator: initialize()
    QuestionGenerator->>QuestionGenerator: Initialize CacheManager
    QuestionGenerator->>QuestionGenerator: Initialize QualityScorer
    QuestionGenerator-->>initializeServer: Ready
    
    initializeServer->>JobStore: initialize()
    JobStore->>JobStore: Create SQLite database
    JobStore-->>initializeServer: Ready
    
    initializeServer->>JobQueue: initialize()
    JobQueue->>JobStore: Load pending jobs
    JobQueue->>JobQueue: Start worker threads
    JobQueue-->>initializeServer: Ready
    
    initializeServer-->>server.js: All components ready
    server.js->>server.js: app.listen(PORT)
    server.js->>User: Server listening on port 3000
```

**Sources:** [server.js](), [setup.js]()

## Available Interfaces

Once the server is running, you can interact with the system through two interfaces:

### HTTP API Interface

The REST API is available at `http://localhost:3000`. Core endpoints include:

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/generate` | POST | Generate questions from text |
| `/generate-from-files` | POST | Generate questions from uploaded files |
| `/providers` | GET | List available AI providers |
| `/health` | GET | Check server health |
| `/api/jobs/create` | POST | Create async generation job |
| `/api/jobs/:id/status` | GET | Check job status |

See [REST API Endpoints](#6.1) for complete API documentation.

**Sources:** [README.md:59-65]()

### CLI Interface

The CLI provides direct command-line access without running the server:

```bash
# Generate from text
node cli/cli.js generate "Your text here"

# Generate from file
node cli/cli.js generate-from-file path/to/document.pdf

# With specific provider
node cli/cli.js generate "Your text" --provider=openai

# Configuration management
node cli/cli.js config

# Test provider connections
node cli/cli.js test
```

**Sources:** [README.md:46-56](), [package.json:13-15]()

## First Request Example

### API Request Flow

```mermaid
flowchart LR
    Client["HTTP ClientPOST /generate"]
    
    ExpressRoute["Express Route/generate"]
    
    Auth["authMiddleware(if API_MODE=private)"]
    
    QuestionGen["MultiProviderQuestionGenerator.generateQuestions()"]
    
    Cache{"CacheManagerCheck cache"}
    
    ProviderMgr["ProviderManager.generateQuestions()"]
    
    Provider["GeminiProvider(or selected provider)"]
    
    API["External AI APIGoogle Gemini API"]
    
    Response["JSON ResponseArray of questions"]
    
    Client --> ExpressRoute
    ExpressRoute --> Auth
    Auth --> QuestionGen
    QuestionGen --> Cache
    
    Cache -->|Hit| Response
    Cache -->|Miss| ProviderMgr
    
    ProviderMgr --> Provider
    Provider --> API
    API --> Provider
    Provider --> ProviderMgr
    ProviderMgr --> QuestionGen
    QuestionGen --> Response
    Response --> Client
    
    style Cache fill:#e1f5ff
    style Provider fill:#fff4e1
```

Example API request:

```bash
curl -X POST http://localhost:3000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "text": "The mitochondria is the powerhouse of the cell.",
    "numQuestions": 3,
    "difficulty": "medium",
    "questionType": "multiple_choice",
    "language": "en"
  }'
```

Example response:

```json
{
  "success": true,
  "questions": [
    {
      "question": "What is the primary function of mitochondria?",
      "options": [
        "Energy production",
        "Protein synthesis",
        "DNA storage",
        "Cell division"
      ],
      "answer": "Energy production",
      "difficulty": "medium",
      "explanation": "Mitochondria generate ATP through cellular respiration."
    }
  ],
  "metadata": {
    "provider": "gemini",
    "cached": false,
    "generationTime": 1234
  }
}
```

**Sources:** [README.md:59-68]()

## Available npm Scripts

The `package.json` defines several utility scripts:

| Script | Command | Purpose |
|--------|---------|---------|
| `start` | `npm start` | Start the HTTP server |
| `setup` | `npm run setup` | Run interactive setup wizard |
| `config` | `npm run config` | Open CLI configuration tool |
| `test` | `npm run test` | Test provider connections |
| `generate-key` | `npm run generate-key` | Generate secure API key for private mode |

**Sources:** [package.json:9-17]()

## Next Steps

After completing basic setup:

1. **Generate your first questions** - Follow the [Quick Start Guide](#2.3) for detailed examples
2. **Configure advanced features** - Enable caching, parallel processing, or job queues in [Configuration](#2.2)
3. **Understand the architecture** - Learn how components interact in [Architecture](#3)
4. **Explore API capabilities** - Review [API Reference](#6) for all available endpoints
5. **Optimize for production** - See [Production Configuration](#11.1) for deployment best practices

## Troubleshooting Common Setup Issues

| Issue | Solution |
|-------|----------|
| "Missing API key" error on startup | Run `npm run setup` or manually add API key to `.env` |
| Server won't start on port 3000 | Change `PORT` in `.env` or stop process using port 3000 |
| Provider not working | Run `npm run test` to verify API key and connectivity |
| Permission errors on Linux/Mac | Ensure `.env` has proper permissions: `chmod 600 .env` |

For comprehensive troubleshooting, see [Troubleshooting](#12).

**Sources:** [README.md:1-68](), [env.example:1-77]()