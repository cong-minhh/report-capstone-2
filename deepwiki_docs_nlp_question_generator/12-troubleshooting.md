# Troubleshooting


Relevant source files

The following files were used as context for generating this wiki page:

- [providers/baseProvider.js](providers/baseProvider.js)
- [providers/providerManager.js](providers/providerManager.js)
- [server.js](server.js)





This guide provides solutions to common issues encountered when installing, configuring, and running the NLP Question Generator system. It covers setup problems, provider configuration errors, API failures, and performance issues.

For configuration details, see [Configuration](#2.2). For provider-specific setup, see [AI Provider System](#4). For deployment issues, see [Deployment](#11).

---

## Diagnostic Flowchart

Use this flowchart to quickly identify the category of your problem:

```mermaid
flowchart TD
    Start["Issue Encountered"]
    
    Start --> ServerStart{Serverstarts?}
    
    ServerStart -->|No| InitCheck{Error duringinitialization?}
    ServerStart -->|Yes| APICheck{APIresponds?}
    
    InitCheck -->|Setup needed| SetupIssues["Setup & ConfigurationIssues"]
    InitCheck -->|Provider error| ProviderIssues["Provider ConfigurationIssues"]
    InitCheck -->|Database error| DBIssues["Database Issues"]
    
    APICheck -->|No| ConnCheck["Check server logsPort conflicts"]
    APICheck -->|Yes| GenCheck{Generationworks?}
    
    GenCheck -->|No| GenError{Whaterror?}
    GenCheck -->|Yes| QualCheck{Qualityissues?}
    
    GenError -->|Auth error| AuthIssues["AuthenticationIssues"]
    GenError -->|JSON error| JSONIssues["JSON ParsingIssues"]
    GenError -->|Provider error| ProviderRuntime["Provider RuntimeIssues"]
    GenError -->|Timeout| PerfIssues["PerformanceIssues"]
    
    QualCheck -->|Yes| QualityIssues["Quality & OutputIssues"]
    QualCheck -->|No| Success["System workingcorrectly"]
    
    style SetupIssues fill:#f9f9f9
    style ProviderIssues fill:#f9f9f9
    style DBIssues fill:#f9f9f9
    style AuthIssues fill:#f9f9f9
    style JSONIssues fill:#f9f9f9
    style ProviderRuntime fill:#f9f9f9
    style PerfIssues fill:#f9f9f9
    style QualityIssues fill:#f9f9f9
```

**Sources:** [server.js:48-195](), [providers/providerManager.js:40-162]()

---

## Setup & Configuration Issues

### Missing .env File

**Symptom:** Server prompts for setup wizard on first run, or fails with "Missing .env file" error.

**Diagnosis:**
```bash
ls -la .env
# If file doesn't exist, setup is needed
```

**Solution:**
1. Run the interactive setup wizard:
   ```bash
   npm run setup
   ```
2. Alternatively, copy the template manually:
   ```bash
   cp env.example .env
   # Edit .env with your API keys
   ```

**Prevention:** The system automatically detects missing `.env` files and offers to run setup wizard at [server.js:51-76]().

---

### No API Keys Configured

**Symptom:** Error message: "No API keys configured" or "Provider not available or not configured".

**Diagnosis:**
The `checkSetupNeeded()` function at [server.js:200-238]() validates that at least one API key exists and is non-empty.

**Solution:**
1. Use the configuration CLI:
   ```bash
   npm run config
   ```
2. Select "Add/Update API Key" and enter your key for at least one provider.

**Verification:**
```bash
# Check that API keys are present (not empty)
grep "API_KEY=" .env | grep -v "^#" | grep -v "=$"
```

**Common Mistake:** Setting `GEMINI_API_KEY=` (empty value) is treated as unconfigured.

---

### Setup Wizard Fails

**Symptom:** Setup wizard crashes or produces invalid `.env` file.

**Common Causes:**

| Issue | Symptom | Solution |
|-------|---------|----------|
| Invalid API key format | "API key validation failed" | Check for extra spaces, quotes, or newlines |
| Network issues during validation | Timeout during provider test | Run `npm run config` to retry individual providers |
| Filesystem permissions | "EACCES: permission denied" | Run with appropriate permissions: `sudo npm run setup` |
| Incomplete input | Wizard exits early | Press Ctrl+C to exit cleanly, then restart |

**Manual Recovery:**
If the wizard fails, manually edit `.env`:
```bash
# Minimum required for Gemini (recommended starter)
DEFAULT_PROVIDER=gemini
GEMINI_API_KEY=your_key_here
PORT=3000
NODE_ENV=development
```

**Sources:** [server.js:48-76](), [setup.js (implied)](), [cli/cli.js (implied)]()

---

## Provider Configuration Issues

### Provider Not Found or Not Configured

**Symptom:** Error message pattern:
```
Provider 'xyz' is not available or not configured
Provider 'xyz' not found
```

**Diagnosis Flow:**

```mermaid
flowchart TD
    Error["Provider Error"]
    
    Error --> CheckEnv{API keyin .env?}
    
    CheckEnv -->|No| AddKey["Add API key:npm run config"]
    CheckEnv -->|Yes| CheckLoad{Providerloaded?}
    
    CheckLoad -->|No| LoadFail["Check server logsfor load errors"]
    CheckLoad -->|Yes| CheckConfig{Providerconfigured?}
    
    CheckConfig -->|No| KeyInvalid["API key invalidor malformed"]
    CheckConfig -->|Yes| TestConn["Test connection:POST /api/test-provider"]
    
    AddKey --> Restart["Restart server"]
    LoadFail --> FixError["Fix dependency/configissue"]
    KeyInvalid --> UpdateKey["Update with valid key"]
    
    Restart --> TestConn
    FixError --> Restart
    UpdateKey --> Restart
    
    TestConn --> Success["Provider ready"]
```

**Solutions:**

1. **Check if provider is loaded:**
   ```bash
   # Make API call to list providers
   curl http://localhost:3000/api/providers
   ```
   
   Look for your provider in the response. If missing, check server startup logs for warnings like:
   ```
   ⚠ OpenAI provider failed to load: API key not configured
   ```

2. **Validate API key format:**
   
   Each provider has specific key format requirements:
   
   | Provider | Key Format | Example |
   |----------|------------|---------|
   | Gemini | Starts with `AI` | `AIzaSyD...` |
   | OpenAI | Starts with `sk-` | `sk-proj-...` or `sk-...` |
   | Anthropic | Starts with `sk-ant-` | `sk-ant-api03-...` |
   | DeepSeek | Alphanumeric | `sk-...` |
   | Kimi | Alphanumeric | Various formats |

3. **Test provider connection:**
   ```bash
   curl -X POST http://localhost:3000/api/test-provider \
     -H "Content-Type: application/json" \
     -d '{"provider": "gemini"}'
   ```

**Code Reference:** Provider loading occurs at [providers/providerManager.js:63-162](), with individual `isConfigured()` checks in each provider implementation.

---

### Provider Initialization Failures

**Symptom:** Server starts but provider shows as "not configured" even with valid API key.

**Common Causes:**

1. **Network connectivity issues** during initialization
2. **Rate limiting** from provider's API
3. **Invalid endpoint URLs** (for Local provider)
4. **Outdated provider SDK**

**Diagnostic Steps:**

```bash
# 1. Enable debug logging
export DEBUG=*
npm start

# 2. Check provider initialization in logs
# Look for: "✓ [Provider] provider loaded" or "⚠ [Provider] provider failed to load"

# 3. Test individual provider
curl -X POST http://localhost:3000/api/test-provider \
  -H "Content-Type: application/json" \
  -d '{"provider": "gemini"}'
```

**Solutions by Provider:**

**Gemini Provider:**
- Error: "API key not valid"
  - Verify key at https://aistudio.google.com/app/apikey
  - Ensure Gemini API is enabled in Google Cloud Console
  
**OpenAI Provider:**
- Error: "Incorrect API key provided"
  - Check key at https://platform.openai.com/api-keys
  - Verify key hasn't been revoked
  - Check organization/project ID if using project-scoped keys

**Local Provider (Ollama):**
- Error: "ECONNREFUSED"
  - Check Ollama is running: `curl http://localhost:11434/api/tags`
  - Verify `LOCAL_API_URL` in `.env` matches Ollama's address
  - Ensure model is pulled: `ollama pull llama3`

**Sources:** [providers/providerManager.js:63-162](), [providers/geminiProvider.js (implied)](), [providers/openaiProvider.js (implied)]()

---

### Model Fallback Failures

**Symptom:** Error message indicates all models in fallback chain failed.

**Example Error:**
```
All models failed for OpenAI provider: gpt-4o, gpt-4-turbo, gpt-3.5-turbo
```

**Diagnosis:**
Each provider implements model fallback at the provider level. Check [providers/baseProvider.js:40-42]() for the interface.

**Solutions:**

1. **Check model availability:**
   ```bash
   # For OpenAI
   curl https://api.openai.com/v1/models \
     -H "Authorization: Bearer $OPENAI_API_KEY"
   ```

2. **Verify quota and rate limits:**
   - OpenAI: Check usage at https://platform.openai.com/usage
   - Gemini: Check quota at https://aistudio.google.com/app/apikey
   - Anthropic: Check dashboard at https://console.anthropic.com/

3. **Explicitly set a working model:**
   ```bash
   # In .env
   GEMINI_MODEL=gemini-1.5-flash
   OPENAI_MODEL=gpt-3.5-turbo
   ```

4. **Switch to a different provider temporarily:**
   ```bash
   # Use API to switch
   curl -X POST http://localhost:3000/api/switch-provider \
     -H "Content-Type: application/json" \
     -d '{"provider": "gemini"}'
   ```

---

## Authentication Issues

### API Key Required Error (Private Mode)

**Symptom:** API returns `401 Unauthorized` or "API key required".

**Cause:** Server is in private mode (`API_MODE=private`) but request lacks authentication.

**Solution:**

1. **Check current API mode:**
   ```bash
   grep "API_MODE" .env
   ```

2. **Generate server API key if missing:**
   ```bash
   npm run generate-key
   # Copies key to .env as SERVER_API_KEY
   ```

3. **Include API key in requests:**
   ```bash
   # As header (recommended)
   curl -X POST http://localhost:3000/api/generate \
     -H "X-API-Key: your_server_api_key" \
     -H "Content-Type: application/json" \
     -d '{"text": "...", "numQuestions": 5}'
   
   # Or as query parameter
   curl "http://localhost:3000/api/generate?apiKey=your_server_api_key" \
     -X POST \
     -H "Content-Type: application/json" \
     -d '{"text": "...", "numQuestions": 5}'
   ```

4. **For development, switch to public mode:**
   ```bash
   # In .env
   API_MODE=public
   # Restart server
   ```

**Warning:** Public mode has no authentication. Only use for local development.

**Authentication logic:** [routes/api.js (middleware section)](), [server.js:169-181]()

---

### Invalid API Key Format

**Symptom:** Server logs show warning: "PRIVATE MODE but no API key set!"

**Diagnosis:**
The system checks both that `API_MODE=private` AND `SERVER_API_KEY` is non-empty at [server.js:171-181]().

**Common Issues:**

| Problem | Detection | Fix |
|---------|-----------|-----|
| Empty value | `SERVER_API_KEY=` | Run `npm run generate-key` |
| Spaces in key | Key contains spaces | Remove quotes and spaces: `SERVER_API_KEY=abc123` |
| Commented out | `#SERVER_API_KEY=...` | Uncomment the line |
| Wrong variable name | `API_KEY=...` instead of `SERVER_API_KEY` | Use correct variable name |

---

## JSON Parsing Issues

### Malformed AI Response

**Symptom:** Error messages like:
```
JSON Parse Error: Unexpected token } in JSON at position 1234
Invalid JSON structure: No valid JSON object found in response
```

**Root Cause:** AI providers sometimes return malformed JSON, especially with:
- Large responses (>50 questions)
- Complex text input with special characters
- Long explanations in rationale fields

**Built-in Error Recovery:**

The system implements aggressive JSON repair at [providers/baseProvider.js:87-184]():

```mermaid
flowchart LR
    RawResp["Raw AI Response"]
    
    RawResp --> Strip["1. Strip markdowncode blocks"]
    Strip --> Extract["2. Extract JSONbetween { }"]
    Extract --> FixStruct["3. Fix incompletestructures"]
    FixStruct --> PreFix["4. Fix commonerrors"]
    PreFix --> Clean["5. Clean controlcharacters"]
    Clean --> Parse{Parsesuccessful?}
    
    Parse -->|Yes| Return["Return parsedobject"]
    Parse -->|No| Aggressive["6. Aggressiveerror correction"]
    
    Aggressive --> Retry{Parsesuccessful?}
    Retry -->|Yes| WarnReturn["Warn + returnobject"]
    Retry -->|No| Debug["7. Save debugfile"]
    
    Debug --> Error["Throw detailederror"]
```

**Manual Troubleshooting:**

If errors persist after automatic recovery:

1. **Check debug files:**
   ```bash
   ls -lt debug-json-error-*.txt | head -1
   # Review the most recent debug file
   ```
   
   Debug files contain:
   - Original response from AI
   - Response after fix attempts
   - Parse error details
   - Context around error position

2. **Common patterns and fixes:**

   | Error Pattern | Cause | Automatic Fix |
   |--------------|-------|---------------|
   | `}  {` (missing comma) | AI forgot comma between questions | Fixed at [providers/baseProvider.js:293]() |
   | Unescaped quotes in text | Special characters in question text | Fixed at [providers/baseProvider.js:215-280]() |
   | Control characters | Copy-paste artifacts | Removed at [providers/baseProvider.js:246-267]() |
   | Incomplete array | Response cut off | Closed at [providers/baseProvider.js:114-121]() |

3. **Reduce response size:**
   If errors occur consistently with large batches:
   ```bash
   # Request fewer questions
   curl -X POST http://localhost:3000/api/generate \
     -H "Content-Type: application/json" \
     -d '{
       "text": "...",
       "numQuestions": 5,
       "parallel": false
     }'
   ```

4. **Try different provider:**
   Some providers produce cleaner JSON:
   ```bash
   # Gemini typically has best JSON consistency
   curl -X POST http://localhost:3000/api/switch-provider \
     -d '{"provider": "gemini"}'
   ```

**Sources:** [providers/baseProvider.js:87-184](), [providers/baseProvider.js:287-312]()

---

### Incomplete Response from AI

**Symptom:** JSON parse error specifically mentioning missing closing brackets or incomplete structure.

**Cause:** AI response was truncated due to:
- Token limit exceeded
- Connection timeout
- Streaming interruption

**Solution:**

1. **Reduce input text length:**
   ```javascript
   // System automatically truncates at MAX_TEXT_CHARS
   // But you can reduce further:
   text = text.substring(0, 10000);
   ```

2. **Request fewer questions:**
   ```json
   {
     "text": "...",
     "numQuestions": 5,
     "difficulty": "medium"
   }
   ```

3. **Use parallel processing for large batches:**
   ```json
   {
     "text": "...",
     "numQuestions": 20,
     "parallel": true
   }
   ```
   Parallel mode splits requests into smaller chunks at [services/questionGenerator.js (implied)]().

4. **Increase provider timeout:**
   ```bash
   # In .env
   REQUEST_TIMEOUT=120000  # 2 minutes
   ```

---

## Provider Runtime Issues

### Rate Limiting / Quota Exceeded

**Symptom:** Errors like:
```
429 Too Many Requests
Rate limit exceeded
Quota exceeded for quota metric
```

**Provider-Specific Solutions:**

**Google Gemini:**
```bash
# Error: "Resource has been exhausted (e.g. check quota)"
# Solution:
# 1. Check quota at https://aistudio.google.com/app/apikey
# 2. Wait for quota reset (usually 1 minute)
# 3. Or switch to paid tier

# Temporary workaround - switch provider:
curl -X POST http://localhost:3000/api/switch-provider \
  -d '{"provider": "openai"}'
```

**OpenAI:**
```bash
# Error: "Rate limit reached for gpt-4o"
# Solution:
# 1. Check tier limits at https://platform.openai.com/settings/organization/limits
# 2. Use smart routing to distribute load:

# In .env
SMART_ROUTING_ENABLED=true
ROUTING_PRIORITY=balanced  # Uses multiple providers
```

**Anthropic Claude:**
```bash
# Error: "rate_limit_error"
# Solution:
# 1. Implement delays between requests
# 2. Use job queue for batch processing:

# In .env
QUEUE_ENABLED=true
QUEUE_WORKERS=2  # Reduce concurrent requests
```

**System-Level Rate Limiting:**

The system implements retry logic with exponential backoff for each provider. Check logs for:
```
Retrying after rate limit (attempt 2/3)
```

**Configure retry behavior:**
```bash
# In .env
MAX_RETRIES=5
INITIAL_RETRY_DELAY=1000  # ms
```

**Sources:** [providers/baseProvider.js:189-193]() (sleep utility for rate limiting), [providers/providerManager.js:255-305]() (error handling)

---

### Connection Timeouts

**Symptom:** 
```
Request timeout after 60000ms
ETIMEDOUT
ECONNABORTED
```

**Diagnosis:**

1. **Check network connectivity:**
   ```bash
   # Test provider endpoints
   curl -I https://generativelanguage.googleapis.com/  # Gemini
   curl -I https://api.openai.com/v1/chat/completions  # OpenAI
   ```

2. **Verify no firewall blocking:**
   ```bash
   # Check if corporate firewall blocks AI APIs
   telnet api.openai.com 443
   ```

**Solutions:**

1. **Increase timeout:**
   ```bash
   # In .env
   REQUEST_TIMEOUT=180000  # 3 minutes for large requests
   ```

2. **Use smaller requests:**
   - Reduce `numQuestions` to 5-10
   - Shorten input text
   - Disable quality scoring temporarily:
     ```bash
     QUALITY_SCORING_ENABLED=false
     ```

3. **Use job queue for long operations:**
   ```bash
   # In .env
   QUEUE_ENABLED=true
   
   # Then use async endpoint:
   curl -X POST http://localhost:3000/api/jobs/create \
     -H "Content-Type: application/json" \
     -d '{"text": "...", "numQuestions": 50}'
   
   # Poll for completion:
   curl http://localhost:3000/api/jobs/:jobId/status
   ```

4. **Switch to faster provider:**
   ```bash
   # Gemini Flash is typically fastest
   curl -X POST http://localhost:3000/api/switch-provider \
     -d '{"provider": "gemini"}'
   
   # In .env
   GEMINI_MODEL=gemini-1.5-flash
   ```

---

### Model Deprecation or Unavailability

**Symptom:** 
```
Model 'gpt-4-1106-preview' is not available
The model 'text-davinci-003' has been deprecated
```

**Solution:**

1. **Update to current models:**
   
   Check [providers documentation](#4) for current model names.
   
   ```bash
   # In .env - Update to latest models
   GEMINI_MODEL=gemini-2.0-flash-exp
   OPENAI_MODEL=gpt-4o
   ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
   ```

2. **Remove deprecated model from fallback chain:**
   
   Edit provider configuration in [providers/geminiProvider.js (implied)]() or similar, or set explicit model in `.env`.

3. **Test new model:**
   ```bash
   curl -X POST http://localhost:3000/api/test-provider \
     -d '{"provider": "openai"}'
   ```

---

## Database Issues

### SQLite Database Lock

**Symptom:**
```
SQLITE_BUSY: database is locked
Error: database is locked
```

**Cause:** Multiple processes or threads attempting to write simultaneously.

**Solutions:**

1. **Ensure only one server instance:**
   ```bash
   # Check for multiple node processes
   ps aux | grep node
   
   # Kill duplicates
   pkill -f "node.*server.js"
   ```

2. **Check for stuck transactions:**
   ```bash
   # SQLite databases are in these locations:
   ls -lh data/cache.db
   ls -lh data/jobs.db
   
   # If corrupted, backup and recreate:
   mv data/cache.db data/cache.db.bak
   npm start  # Will recreate
   ```

3. **Reduce concurrent database operations:**
   ```bash
   # In .env
   QUEUE_WORKERS=1  # Reduce from 3
   CACHE_ENABLED=false  # Temporarily disable
   ```

4. **Increase timeout:**
   ```javascript
   // SQLite busy timeout is configurable
   // Default: 5000ms
   ```

**Database initialization:** [storage/jobStore.js (implied)](), [utils/cacheManager.js (implied)]()

---

### Cache Database Corruption

**Symptom:**
```
Error: file is not a database
SQLITE_NOTADB: file is not a database
```

**Recovery Steps:**

1. **Backup and remove corrupted cache:**
   ```bash
   # Backup current cache
   cp data/cache.db data/cache.db.corrupted
   
   # Remove and recreate
   rm data/cache.db
   npm start
   ```

2. **Verify cache is working:**
   ```bash
   # Generate questions twice - second should be faster (cached)
   time curl -X POST http://localhost:3000/api/generate \
     -d '{"text": "Test text", "numQuestions": 5}'
   
   # Check cache stats
   curl http://localhost:3000/api/cache/stats
   ```

3. **Prevent future corruption:**
   - Ensure clean shutdown (Ctrl+C, not kill -9)
   - Don't manually edit `.db` files
   - Use `CACHE_TTL` to auto-expire old entries

**Cache Management API:**
```bash
# Clear all cache
curl -X POST http://localhost:3000/api/cache/clear

# Clear specific entry
curl -X DELETE http://localhost:3000/api/cache/:cacheKey
```

---

### Job Database Recovery

**Symptom:** Jobs are lost after server restart, or job status incorrect.

**Diagnosis:**
```bash
# Check job database
sqlite3 data/jobs.db "SELECT * FROM jobs LIMIT 5;"

# Check for pending jobs
sqlite3 data/jobs.db "SELECT id, status, created_at FROM jobs WHERE status='pending';"
```

**Recovery:**

1. **Restore pending jobs:**
   The system automatically restores pending jobs on startup via [server.js:115-116]().
   
   ```bash
   # Restart server to trigger restore
   npm start
   # Check logs for: "Restored X pending jobs from database"
   ```

2. **Manual cleanup of stuck jobs:**
   ```bash
   sqlite3 data/jobs.db
   
   -- Reset processing jobs to pending
   UPDATE jobs SET status='pending', updated_at=datetime('now')
   WHERE status='processing' AND updated_at 30 seconds for 10 questions.

**Diagnostic Steps:**

```mermaid
flowchart TD
    Slow["Slow GenerationDetected"]
    
    Slow --> CheckCache{Cacheenabled?}
    
    CheckCache -->|No| EnableCache["Enable caching:CACHE_ENABLED=true"]
    CheckCache -->|Yes| CheckHit{Cachehit rate?}
    
    CheckHit -->|Low| OptimizeCache["Check cache TTLand key strategy"]
    CheckHit -->|High| CheckProvider{Whichprovider?}
    
    CheckProvider --> ProvSpeed["Check providerperformance"]
    
    ProvSpeed --> SlowModel{Using slowmodel?}
    
    SlowModel -->|GPT-4| SwitchModel["Switch to:gpt-4o orgemini-flash"]
    SlowModel -->|No| CheckQuality{Qualityscoring on?}
    
    CheckQuality -->|Yes| OptQuality["Reduce regeneration:Lower quality threshold"]
    CheckQuality -->|No| CheckParallel{Parallelenabled?}
    
    CheckParallel -->|No| EnablePar["For >15 questions:PARALLEL_ENABLED=true"]
    CheckParallel -->|Yes| CheckText{Textlength?}
    
    CheckText --> LongText["Long text slows downConsider chunking"]
```

**Performance Optimization Table:**

| Issue | Detection | Solution | Expected Improvement |
|-------|-----------|----------|---------------------|
| No caching | Check `CACHE_ENABLED` | Enable cache | 90% faster on repeat queries |
| Slow model | Using GPT-4 or Claude Opus | Switch to GPT-4o or Gemini Flash | 50-70% faster |
| Quality regeneration | Logs show multiple retries | Lower `QUALITY_THRESHOLD` | 30-50% faster |
| Sequential processing | >15 questions, `PARALLEL_ENABLED=false` | Enable parallel mode | 2-3x faster |
| Network latency | High ping to provider | Use `LOCAL_PROVIDER` with Ollama | Variable |

**Solutions:**

1. **Enable all performance features:**
   ```bash
   # In .env
   CACHE_ENABLED=true
   PARALLEL_ENABLED=true
   SMART_ROUTING_ENABLED=true
   
   # Optimize quality vs speed
   QUALITY_THRESHOLD=6.0  # Lower from 7.5
   QUALITY_MAX_RETRIES=1  # Lower from 2
   ```

2. **Use fastest provider:**
   ```bash
   DEFAULT_PROVIDER=gemini
   GEMINI_MODEL=gemini-1.5-flash  # Fastest model
   ```

3. **Monitor performance:**
   ```bash
   # Time API calls
   time curl -X POST http://localhost:3000/api/generate \
     -d '{"text": "...", "numQuestions": 10}'
   
   # Check cache stats
   curl http://localhost:3000/api/cache/stats
   ```

---

### Memory Issues

**Symptom:**
```
JavaScript heap out of memory
FATAL ERROR: Reached heap limit
```

**Diagnosis:**
```bash
# Check Node memory usage
node --max-old-space-size=4096 server.js

# Monitor memory during operation
watch -n 1 'ps aux | grep node'
```

**Solutions:**

1. **Increase Node heap size:**
   ```bash
   # In package.json scripts or directly:
   node --max-old-space-size=4096 server.js
   ```

2. **Reduce concurrent operations:**
   ```bash
   # In .env
   QUEUE_WORKERS=2  # Reduce from 3
   PARALLEL_MAX_CHUNKS=3  # Reduce parallel chunks
   ```

3. **Implement text chunking for large inputs:**
   ```javascript
   // System automatically chunks at MAX_TEXT_CHARS (20000)
   // But can be reduced:
   MAX_TEXT_CHARS=10000
   ```

4. **Clear cache periodically:**
   ```bash
   # Clear old cache entries
   curl -X POST http://localhost:3000/api/cache/clear
   ```

5. **Check for memory leaks:**
   ```bash
   # Look for growing memory in logs
   # Common causes:
   # - Unclosed database connections
   # - Large objects in closures
   # - Event listener buildup
   ```

---

### Job Queue Congestion

**Symptom:** Jobs remain in "pending" status for extended periods, or queue size grows indefinitely.

**Diagnosis:**
```bash
# Check queue status
curl http://localhost:3000/api/jobs/stats

# Check worker count
grep "QUEUE_WORKERS" .env

# Check for stuck jobs
curl http://localhost:3000/api/jobs | jq '.[] | select(.status=="processing")'
```

**Solutions:**

1. **Increase worker count:**
   ```bash
   # In .env
   QUEUE_WORKERS=5  # Increase from 3
   ```

2. **Reset stuck jobs:**
   ```bash
   # Via database
   sqlite3 data/jobs.db
   UPDATE jobs SET status='failed', error='Timeout' 
   WHERE status='processing' AND updated_at  0.85)
   Regenerating 3 questions to replace removed duplicates
   ```

3. **Use higher quality scoring:**
   ```bash
   QUALITY_SCORING_ENABLED=true
   QUALITY_THRESHOLD=7.5  # Higher threshold
   ```

**Deduplication logic:** Uses similarity comparison to detect near-duplicates and regenerates replacements.

---

### Low Quality Questions

**Symptom:** Questions lack depth, have obvious errors, or weak distractors.

**Solution:**

1. **Enable quality scoring:**
   ```bash
   # In .env
   QUALITY_SCORING_ENABLED=true
   QUALITY_THRESHOLD=7.5
   QUALITY_SCORING_PROVIDER=gemini  # Use cheap provider for scoring
   ```

2. **Increase regeneration attempts:**
   ```bash
   QUALITY_MAX_RETRIES=3  # Regenerate up to 3 times
   ```

3. **Use advanced provider:**
   ```bash
   # Switch to most capable model
   curl -X POST http://localhost:3000/api/switch-provider \
     -d '{"provider": "anthropic"}'
   
   ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
   ```

4. **Provide better source text:**
   - Ensure input text is clear and well-structured
   - Include sufficient context
   - Minimum 50 characters, recommended 500+

5. **Adjust Bloom's level to match content:**
   ```json
   {
     "text": "...",
     "numQuestions": 10,
     "bloomLevel": "apply"
   }
   ```

---

## Debugging Techniques

### Enable Debug Logging

```bash
# Set environment variable before starting
export DEBUG=*
npm start

# Or in .env
NODE_ENV=development
DEBUG=*

# Provider-specific debug
DEBUG=provider:*,router:*
```

---

### Check Server Health

```bash
# Health check endpoint
curl http://localhost:3000/api/health

# Expected response:
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00.000Z",
  "provider": "gemini",
  "cache": "enabled",
  "queue": "enabled"
}
```

---

### Test Individual Components

```bash
# Test provider connection
curl -X POST http://localhost:3000/api/test-provider \
  -d '{"provider": "gemini"}'

# Test cache
curl http://localhost:3000/api/cache/stats

# Test job queue
curl http://localhost:3000/api/jobs/stats

# List available providers
curl http://localhost:3000/api/providers
```

---

### Inspect Database State

```bash
# Cache database
sqlite3 data/cache.db
SELECT COUNT(*) FROM cache_entries;
SELECT key, created_at FROM cache_entries ORDER BY created_at DESC LIMIT 5;

# Job database
sqlite3 data/jobs.db
SELECT id, status, created_at FROM jobs ORDER BY created_at DESC LIMIT 10;
SELECT status, COUNT(*) FROM jobs GROUP BY status;
```

---

### Review Error Logs

```bash
# Server logs include:
# - Provider initialization status
# - Request processing logs
# - Error messages with stack traces
# - Performance metrics

# Look for patterns:
grep "ERROR" logs/server.log
grep "⚠" logs/server.log  # Warnings
grep "✗" logs/server.log  # Failures
```

---

## Getting Help

If you've tried the solutions above and still experience issues:

1. **Check GitHub Issues:** https://github.com/cong-minhh/nlp-question-generator/issues

2. **Gather diagnostic information:**
   ```bash
   # System info
   node --version
   npm --version
   cat .env | grep -v "API_KEY"  # Redact keys
   
   # Recent logs
   tail -100 logs/server.log
   
   # Provider status
   curl http://localhost:3000/api/providers
   
   # Database status
   ls -lh data/*.db
   ```

3. **Create minimal reproduction:**
   - Simplify input to smallest case that reproduces issue
   - Note exact error message
   - Include API request/response

4. **Check documentation:**
   - [Configuration Reference](#9)
   - [API Reference](#6)
   - [Provider Documentation](#4)

---

**Sources:** [server.js:1-245](), [providers/baseProvider.js:1-633](), [providers/providerManager.js:1-542](), [routes/api.js (implied)](), [utils/errorHandler.js (implied)](), [storage/jobStore.js (implied)](), [utils/cacheManager.js (implied)]()