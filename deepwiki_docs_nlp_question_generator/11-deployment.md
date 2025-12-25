# Deployment


Relevant source files

The following files were used as context for generating this wiki page:

- [env.example](env.example)
- [package.json](package.json)
- [server.js](server.js)





This page provides a comprehensive guide for deploying the NLP Question Generator system to production environments. It covers the deployment process, server initialization, environment configuration, and verification steps.

For detailed production configuration best practices, see [Production Configuration](#11.1). For ongoing system monitoring and maintenance procedures, see [Monitoring & Maintenance](#11.2).

---

## Overview

The NLP Question Generator is a Node.js Express application that can be deployed to any environment supporting Node.js 16 or higher. The system requires proper configuration of environment variables, API keys for at least one AI provider, and optional features like caching and job queuing.

**Key Deployment Characteristics:**
- **Stateless HTTP server** - Can be horizontally scaled behind a load balancer
- **SQLite persistence** - Job queue and cache stored in local SQLite databases
- **File-based configuration** - Environment variables loaded from `.env` file
- **Self-contained** - All dependencies installed via npm

---

## Prerequisites

Before deploying the system, ensure the following requirements are met:

| Requirement | Specification | Verification |
|------------|---------------|--------------|
| **Node.js** | Version 16.x or higher | `node --version` |
| **npm** | Version 7.x or higher | `npm --version` |
| **Memory** | Minimum 512 MB RAM | Recommended 1 GB+ for production |
| **Storage** | 500 MB for application + cache/jobs | SQLite databases grow over time |
| **Network** | Outbound HTTPS access | Required for AI provider APIs |
| **API Keys** | At least one AI provider key | See [Configuration](#2.2) |

**Sources:** [package.json:1-43]()

---

## Deployment Workflow

The following diagram illustrates the complete deployment process from initial setup to a running production server:

### Deployment Process Flow

```mermaid
flowchart TD
    Start["Start Deployment"]
    
    Clone["Clone Repositorygit clone"]
    Install["Install Dependenciesnpm install"]
    
    EnvCheck{"Does .envfile exist?"}
    CopyEnv["Copy Templatecp env.example .env"]
    
    SetupWizard["Run Setup Wizardnpm run setup"]
    ManualConfig["Edit .env ManuallyConfigure API keys"]
    
    ConfigCheck{"API keysconfigured?"}
    
    SecurityConfig["Configure SecurityAPI_MODE, SERVER_API_KEY"]
    FeatureConfig["Configure FeaturesCACHE_ENABLED, QUEUE_ENABLED, etc."]
    
    StartServer["Start Servernpm start"]
    
    InitServer["initializeServer()"]
    
    SetupNeeded{"checkSetupNeeded()returns true?"}
    InteractiveSetup["Interactive SetupWizard prompts user"]
    
    InitComponents["Initialize ComponentsProviderManagerQuestionGeneratorJobQueue"]
    
    ServerReady["Server ReadyListening on PORT"]
    
    Verify["Verify DeploymentHealth checks"]
    
    Start --> Clone
    Clone --> Install
    Install --> EnvCheck
    
    EnvCheck -->|No| CopyEnv
    EnvCheck -->|Yes| ConfigCheck
    CopyEnv --> SetupWizard
    
    SetupWizard --> ConfigCheck
    
    ConfigCheck -->|No| ManualConfig
    ManualConfig --> ConfigCheck
    
    ConfigCheck -->|Yes| SecurityConfig
    SecurityConfig --> FeatureConfig
    FeatureConfig --> StartServer
    
    StartServer --> InitServer
    InitServer --> SetupNeeded
    
    SetupNeeded -->|Yes| InteractiveSetup
    InteractiveSetup --> InitComponents
    
    SetupNeeded -->|No| InitComponents
    InitComponents --> ServerReady
    ServerReady --> Verify
```

**Sources:** [server.js:48-195](), [server.js:200-238]()

---

## Installation Steps

### Step 1: Clone and Install

```bash
# Clone the repository
git clone https://github.com/cong-minhh/nlp-question-generator
cd nlp-question-generator

# Install dependencies
npm install
```

This installs all required packages including Express, AI provider SDKs, file parsers, and SQLite.

**Sources:** [package.json:27-39]()

### Step 2: Configure Environment Variables

The system requires a `.env` file for configuration. Two approaches are available:

#### Option A: Interactive Setup Wizard (Recommended)

```bash
npm run setup
```

This launches the `SetupManager` class which guides you through:
- Selecting AI providers
- Entering API keys
- Configuring default provider
- Setting feature flags

The wizard creates a properly formatted `.env` file automatically.

**Sources:** [server.js:70-73](), [package.json:12]()

#### Option B: Manual Configuration

```bash
# Copy the template
cp env.example .env

# Edit with your preferred editor
nano .env
```

At minimum, configure one AI provider's API key:

```bash
# Choose one or more providers
GEMINI_API_KEY=your_key_here
OPENAI_API_KEY=your_key_here
ANTHROPIC_API_KEY=your_key_here
DEEPSEEK_API_KEY=your_key_here
KIMI_API_KEY=your_key_here
KIMICN_API_KEY=your_key_here

# Set default provider
DEFAULT_PROVIDER=gemini
```

**Sources:** [env.example:1-18]()

### Step 3: Configure Production Settings

For production deployments, configure these critical settings:

```bash
# Server Configuration
PORT=3000
NODE_ENV=production

# Security (REQUIRED for production)
API_MODE=private
SERVER_API_KEY=your_secure_random_key
```

Generate a secure API key:

```bash
npm run generate-key
```

This creates a cryptographically secure key for the `SERVER_API_KEY` variable.

**Sources:** [env.example:20-29](), [package.json:16]()

---

## Server Initialization Sequence

When you start the server with `npm start`, the system executes a carefully ordered initialization sequence. Understanding this process is essential for troubleshooting deployment issues.

### Initialization Component Dependencies

```mermaid
flowchart TB
    Entry["node server.js"]
    
    subgraph Init["initializeServer Function"]
        CheckSetup["checkSetupNeeded()Check .env and API keys"]
        
        SetupWizard["SetupManager.run()Interactive configuration"]
        
        ProviderInit["ProviderManager.initialize()Load and validate all providers"]
        
        QGenInit["MultiProviderQuestionGenerator.initialize()Setup cache and quality scorer"]
        
        JobStoreInit["JobStore.initialize()Create SQLite jobs.db"]
        
        QueueInit["JobQueue.initialize()Setup queue with workers"]
        
        QueueRestore["jobQueue.restore()Load pending jobs from DB"]
        
        ProcessorStart["JobProcessor.start()Start worker threads"]
    end
    
    subgraph AppLocals["Express app.locals Storage"]
        PM["app.locals.providerManager"]
        QG["app.locals.questionGenerator"]
        JQ["app.locals.jobQueue"]
        JS["app.locals.jobStore"]
        JP["app.locals.jobProcessor"]
    end
    
    ServerListen["app.listen(PORT)HTTP server starts"]
    
    Entry --> CheckSetup
    
    CheckSetup -->|Setup needed| SetupWizard
    CheckSetup -->|Configured| ProviderInit
    SetupWizard -->|Complete| ProviderInit
    
    ProviderInit --> PM
    PM --> QGenInit
    QGenInit --> QG
    
    QG --> JobStoreInit
    JobStoreInit --> JS
    
    JS --> QueueInit
    QueueInit --> JQ
    
    JQ --> QueueRestore
    QueueRestore --> ProcessorStart
    ProcessorStart --> JP
    
    JP --> ServerListen
```

**Sources:** [server.js:48-195]()

### Initialization Code Flow

The `initializeServer()` function at [server.js:48-195]() orchestrates the startup sequence:

1. **Setup Check** - `checkSetupNeeded()` [server.js:200-238]() verifies:
   - `.env` file exists
   - At least one API key is configured
   - Keys are non-empty strings

2. **Provider Manager** [server.js:83-88]()
   ```javascript
   const providerManager = new ProviderManager();
   app.locals.providerManager = providerManager;
   await providerManager.initialize();
   ```
   Loads all provider implementations and validates API keys.

3. **Question Generator** [server.js:91-98]()
   ```javascript
   const questionGenerator = new MultiProviderQuestionGenerator({});
   questionGenerator.providerManager = app.locals.providerManager;
   await questionGenerator.initialize();
   app.locals.questionGenerator = questionGenerator;
   ```
   Initializes caching system and quality scorer.

4. **Job System** [server.js:101-125]()
   ```javascript
   const jobStore = new JobStore({ enabled: process.env.QUEUE_ENABLED !== 'false' });
   await jobStore.initialize();
   
   const jobQueue = new JobQueue({
       enabled: process.env.QUEUE_ENABLED !== 'false',
       maxConcurrent: parseInt(process.env.QUEUE_WORKERS) || 3,
       jobStore: jobStore
   });
   await jobQueue.restore();
   
   const jobProcessor = new JobProcessor(jobQueue, questionGenerator);
   jobProcessor.start();
   ```
   Creates SQLite database, restores pending jobs, starts worker threads.

5. **Route Registration** [server.js:136-137]()
   ```javascript
   const jobRoutes = require('./routes/jobRoutes');
   app.use('/api/jobs', jobRoutes);
   ```
   Mounts API endpoints after all dependencies are initialized.

6. **Server Start** [server.js:165-187]()
   ```javascript
   app.listen(PORT, () => {
       console.log(`Server is ready!`);
       console.log(`NLP Question Generator running on port ${PORT}`);
   });
   ```

**Sources:** [server.js:48-195]()

---

## Environment Variable Configuration

The system uses environment variables for all configuration. These are grouped by functional area:

### Configuration Groups

| Group | Variables | Purpose | Required |
|-------|-----------|---------|----------|
| **AI Provider Keys** | `GEMINI_API_KEY``OPENAI_API_KEY``ANTHROPIC_API_KEY``DEEPSEEK_API_KEY``KIMI_API_KEY``KIMICN_API_KEY` | Authentication for AI services | At least one |
| **Provider Selection** | `DEFAULT_PROVIDER` | Primary provider to use | Yes |
| **Server** | `PORT``NODE_ENV` | HTTP server settings | No (defaults) |
| **Security** | `API_MODE``SERVER_API_KEY` | API authentication | Recommended |
| **Caching** | `CACHE_ENABLED``CACHE_TTL_DAYS``CACHE_MAX_ENTRIES` | SQLite cache behavior | No |
| **Job Queue** | `QUEUE_ENABLED``QUEUE_WORKERS` | Async processing | No |
| **Quality** | `QUALITY_SCORING_ENABLED``QUALITY_MIN_SCORE``QUALITY_MAX_RETRIES``QUALITY_SCORER_PROVIDER` | AI-based quality checks | No |
| **Features** | `PARALLEL_ENABLED``DEDUP_ENABLED``DIFFICULTY_BALANCE_ENABLED``SMART_ROUTING_ENABLED` | Feature toggles | No |

**Sources:** [env.example:1-76]()

### Production-Critical Variables

For production deployments, configure these variables carefully:

```bash
# Production Environment
NODE_ENV=production

# Security - ALWAYS set in production
API_MODE=private
SERVER_API_KEY=

# Provider Configuration - Use production API keys
DEFAULT_PROVIDER=gemini
GEMINI_API_KEY=

# Performance Tuning
QUEUE_ENABLED=true
QUEUE_WORKERS=5
CACHE_ENABLED=true
PARALLEL_ENABLED=true

# Quality Control - Disable to reduce API costs
QUALITY_SCORING_ENABLED=false
```

**Sources:** [env.example:20-76](), [server.js:169-181]()

---

## Running the Server

### Development Mode

```bash
npm run dev
# or
npm start
```

Both commands execute `node server.js` [package.json:10-11](). Development mode typically uses:
- `NODE_ENV=development`
- `API_MODE=public` (no authentication)
- Verbose logging

**Sources:** [package.json:10-11]()

### Production Mode

For production, use a process manager to ensure the server restarts on failure:

#### Using PM2 (Recommended)

```bash
# Install PM2 globally
npm install -g pm2

# Start with PM2
pm2 start server.js --name nlp-qg

# Configure auto-restart on server reboot
pm2 startup
pm2 save

# Monitor logs
pm2 logs nlp-qg

# Restart after configuration changes
pm2 restart nlp-qg
```

#### Using systemd

Create `/etc/systemd/system/nlp-qg.service`:

```ini
[Unit]
Description=NLP Question Generator
After=network.target

[Service]
Type=simple
User=nlp-qg
WorkingDirectory=/opt/nlp-question-generator
ExecStart=/usr/bin/node server.js
Restart=on-failure
Environment="NODE_ENV=production"

[Install]
WantedBy=multi-user.target
```

Then:

```bash
sudo systemctl enable nlp-qg
sudo systemctl start nlp-qg
sudo systemctl status nlp-qg
```

**Sources:** [server.js:165-187]()

---

## Verification and Health Checks

After deployment, verify the system is functioning correctly.

### System Startup Verification

When the server initializes successfully, you'll see output similar to:

```
┌─────────────────────────────────────────────┐
│    NLP Question Generator                   │
│    Multi-Provider AI System                 │
└─────────────────────────────────────────────┘

✓ Multi-Provider AI System initialized
✓ Question generator with caching initialized
✓ Job queue initialized (3 workers)

Available AI Providers:
✓ gemini - configured - Google Gemini 2.5 Flash
✓ openai - configured - OpenAI GPT-4/3.5
✗ anthropic - not configured - Anthropic Claude 3.5

Server is ready!
NLP Question Generator running on port 3000

Security: PRIVATE MODE (API key required)

API Documentation: http://localhost:3000/docs
```

**Sources:** [server.js:165-187](), [server.js:78-88](), [server.js:127-129](), [server.js:140-145]()

### API Health Check

Test the health endpoint:

```bash
curl http://localhost:3000/api/health
```

Expected response:

```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00.000Z",
  "providers": {
    "gemini": {
      "available": true,
      "configured": true
    },
    "openai": {
      "available": true,
      "configured": false
    }
  }
}
```

### Provider List Check

Verify available providers:

```bash
curl http://localhost:3000/api/providers
```

This returns all initialized providers with their configuration status.

### Test Question Generation

Test the core functionality:

```bash
curl -X POST http://localhost:3000/api/generate \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "text": "The water cycle is the continuous movement of water on Earth.",
    "numQuestions": 3,
    "difficulty": "easy"
  }'
```

If successful, you'll receive generated questions.

**Sources:** Routes documented in [API Reference](#6)

---

## Storage and Persistence

The system creates several files and directories during initialization:

### Directory Structure After Deployment

```
nlp-question-generator/
├── .env                    # Environment configuration (DO NOT commit)
├── server.js               # Main entry point
├── package.json            # Dependencies and scripts
├── uploads/                # Temporary file uploads (auto-created)
├── data/
│   ├── cache.db           # SQLite cache database (auto-created)
│   └── jobs.db            # SQLite job queue (auto-created)
├── logs/                   # Application logs (if configured)
├── providers/              # AI provider implementations
├── routes/                 # API route handlers
├── services/               # Core services
└── utils/                  # Utility modules
```

**Important for Deployment:**
- The `uploads/` directory is created by `ensureUploadsDirectory()` [server.js:44-45]()
- SQLite databases are created in `data/` by `JobStore.initialize()` and cache initialization
- Ensure write permissions for the application user
- Back up `jobs.db` regularly if job persistence is critical

**Sources:** [server.js:44-45](), [server.js:102-105]()

---

## Environment-Specific Deployment

### Development Environment

```bash
# .env for development
NODE_ENV=development
PORT=3000
API_MODE=public
DEFAULT_PROVIDER=gemini

# Enable all features for testing
CACHE_ENABLED=true
QUEUE_ENABLED=true
QUALITY_SCORING_ENABLED=true
PARALLEL_ENABLED=true
```

### Staging Environment

```bash
# .env for staging
NODE_ENV=staging
PORT=3000
API_MODE=private
SERVER_API_KEY=staging-key-here

# Use production-like settings
CACHE_ENABLED=true
QUEUE_ENABLED=true
QUEUE_WORKERS=3
QUALITY_SCORING_ENABLED=false  # Reduce API costs
```

### Production Environment

```bash
# .env for production
NODE_ENV=production
PORT=3000
API_MODE=private
SERVER_API_KEY=

# Performance optimization
CACHE_ENABLED=true
CACHE_TTL_DAYS=30
QUEUE_ENABLED=true
QUEUE_WORKERS=5
PARALLEL_ENABLED=true

# Cost optimization
QUALITY_SCORING_ENABLED=false
SMART_ROUTING_ENABLED=true
ROUTING_PRIORITY=cost
```

**Sources:** [env.example:20-76]()

---

## Security Considerations

The server initialization includes security checks and warnings [server.js:169-181]():

### API Mode Detection

```javascript
const apiMode = process.env.API_MODE || 'public';
const hasApiKey = process.env.SERVER_API_KEY && process.env.SERVER_API_KEY.trim() !== '';

if (apiMode === 'private' && hasApiKey) {
    console.log('Security: PRIVATE MODE (API key required)');
} else if (apiMode === 'private' && !hasApiKey) {
    console.log('Security: PRIVATE MODE but no API key set!');
    console.log('Run npm run generate-key to create an API key');
} else {
    console.log('Security: PUBLIC MODE (no authentication)');
    console.log('Set API_MODE=private in .env for production');
}
```

### Production Security Checklist

- [ ] Set `API_MODE=private`
- [ ] Generate secure `SERVER_API_KEY` with `npm run generate-key`
- [ ] Set `NODE_ENV=production`
- [ ] Use HTTPS reverse proxy (Nginx/Apache)
- [ ] Set file upload limits appropriately
- [ ] Configure firewall to allow only necessary ports
- [ ] Store `.env` file with restrictive permissions (`chmod 600 .env`)
- [ ] Never commit `.env` to version control
- [ ] Rotate API keys regularly
- [ ] Monitor API usage and costs

**Sources:** [server.js:169-181](), [env.example:24-29]()

---

## Troubleshooting Deployment Issues

### Server Won't Start

**Issue:** Server exits immediately after `npm start`

**Check:**
1. Run `checkSetupNeeded()` logic manually - verify `.env` exists
2. Check at least one API key is configured in `.env`
3. Verify Node.js version: `node --version` (must be 16+)
4. Check port availability: `lsof -i :3000`
5. Review error messages in console output

**Sources:** [server.js:188-194](), [server.js:200-238]()

### Interactive Setup Loop

**Issue:** Server keeps launching setup wizard

**Cause:** `checkSetupNeeded()` returns true

**Solution:**
- Ensure `.env` file exists
- Verify at least one API key has a non-empty value
- Check file permissions on `.env`

**Sources:** [server.js:50-76](), [server.js:200-238]()

### Provider Initialization Failure

**Issue:** "Failed to initialize server" error

**Check:**
1. Validate API key format for configured provider
2. Test network connectivity to provider APIs
3. Check provider-specific error messages
4. Verify provider is available in your region

### Job Queue Not Starting

**Issue:** Job queue disabled despite `QUEUE_ENABLED=true`

**Check:**
1. Verify SQLite3 is installed: `npm list sqlite3`
2. Check write permissions on `data/` directory
3. Review `JobStore.initialize()` errors in logs
4. Ensure `QUEUE_WORKERS` is a valid number

**Sources:** [server.js:101-129]()

---

## Next Steps

After successful deployment:

1. **Configure Production Settings** - See [Production Configuration](#11.1) for security hardening, performance tuning, and cost optimization strategies

2. **Set Up Monitoring** - See [Monitoring & Maintenance](#11.2) for health checks, logging configuration, and cache management procedures

3. **Test API Endpoints** - See [REST API Endpoints](#6.1) for complete API documentation and testing

4. **Configure Feature Flags** - See [Feature Flags](#9.2) to enable/disable system features based on your requirements

**Sources:** [server.js:1-245](), [env.example:1-77](), [package.json:1-43]()