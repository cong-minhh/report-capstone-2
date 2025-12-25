# AI Provider System


Relevant source files

The following files were used as context for generating this wiki page:

- [providers/baseProvider.js](providers/baseProvider.js)
- [providers/providerManager.js](providers/providerManager.js)





## Purpose and Scope

The AI Provider System implements a pluggable multi-provider architecture that enables the question generator to work with multiple AI services through a unified interface. This design provides flexibility in AI service selection, enables cost optimization through smart routing, and ensures resilience through provider fallback mechanisms.

This page covers the overall provider system architecture, the abstraction layer that unifies different AI APIs, and the provider selection mechanism. For detailed information about specific provider implementations, see [Google Gemini Provider](#4.3), [OpenAI Provider](#4.4), [Anthropic Claude Provider](#4.5), and [Other Providers](#4.6). For smart routing and cost tracking details, see [Provider Manager](#4.2).

**Sources:** [providers/baseProvider.js:1-7](), [providers/providerManager.js:1-16]()

## Multi-Provider Architecture

The system supports seven AI providers through a three-layer architecture: the `BaseAIProvider` abstraction layer, the `ProviderManager` orchestration layer, and individual provider implementations.

### Component Hierarchy

```mermaid
graph TB
    subgraph "Orchestration Layer"
        PM["ProviderManager"]
        Router["ProviderRouter(smart selection)"]
        CT["CostTracker(cost monitoring)"]
    end
    
    subgraph "Abstraction Layer"
        Base["BaseAIProvider(abstract class)"]
    end
    
    subgraph "Provider Implementations"
        Gemini["GeminiProvider"]
        OpenAI["OpenAIProvider"]
        Anthropic["AnthropicProvider"]
        DeepSeek["DeepSeekProvider"]
        Kimi["KimiProvider"]
        KimiCN["KimiCnProvider"]
        Local["LocalProvider"]
    end
    
    subgraph "Configuration"
        ENV["Environment Variables:GEMINI_API_KEYOPENAI_API_KEYANTHROPIC_API_KEYDEEPSEEK_API_KEYKIMI_API_KEYKIMICN_API_KEYLOCAL_API_URL"]
        DefaultProv["DEFAULT_PROVIDER"]
    end
    
    PM --> Router
    PM --> CT
    PM --> Gemini
    PM --> OpenAI
    PM --> Anthropic
    PM --> DeepSeek
    PM --> Kimi
    PM --> KimiCN
    PM --> Local
    
    Gemini -.extends.-> Base
    OpenAI -.extends.-> Base
    Anthropic -.extends.-> Base
    DeepSeek -.extends.-> Base
    Kimi -.extends.-> Base
    KimiCN -.extends.-> Base
    Local -.extends.-> Base
    
    ENV --> PM
    DefaultProv --> PM
```

The `ProviderManager` maintains a `Map` of provider instances and delegates to them based on configuration or smart routing decisions. Each provider extends `BaseAIProvider` and implements provider-specific API integration while inheriting common utilities.

**Sources:** [providers/providerManager.js:16-35](), [providers/baseProvider.js:6-12]()

### Provider Registry and Initialization

The `ProviderManager` loads providers during initialization and stores them in an internal registry:

```mermaid
flowchart LR
    Init["ProviderManager.initialize()"]
    Load["loadProviders()"]
    
    subgraph "Provider Loading"
        G["new GeminiProvider()"]
        O["new OpenAIProvider()"]
        A["new AnthropicProvider()"]
        D["new DeepSeekProvider()"]
        K["new KimiProvider()"]
        KC["new KimiCnProvider()"]
        L["new LocalProvider()"]
    end
    
    Registry["providers Mapname -> instance"]
    Validate["Validate current provider"]
    
    Init --> Load
    Load --> G
    Load --> O
    Load --> A
    Load --> D
    Load --> K
    Load --> KC
    Load --> L
    
    G --> Registry
    O --> Registry
    A --> Registry
    D --> Registry
    K --> Registry
    KC --> Registry
    L --> Registry
    
    Registry --> Validate
```

Each provider is initialized with its configuration and added to the registry if initialization succeeds. Failed providers log warnings but don't halt initialization, allowing the system to operate with partial provider availability.

**Sources:** [providers/providerManager.js:40-162]()

## Provider Abstraction Layer

### BaseAIProvider Interface

The `BaseAIProvider` class defines the contract that all providers must implement. This abstraction ensures consistent behavior across different AI services.

| Method | Purpose | Required |
|--------|---------|----------|
| `validateConfig()` | Validate provider configuration (API keys, endpoints) | Yes |
| `initialize(config)` | Initialize the provider with configuration | Yes |
| `generateQuestions(text, options)` | Generate questions from text | Yes |
| `testConnection()` | Test API connectivity | Yes |
| `isConfigured()` | Check if provider has valid configuration | Yes |
| `getSupportedModels()` | Return array of supported model names | No |
| `getProviderInfo()` | Return provider metadata | No |

**Sources:** [providers/baseProvider.js:14-79]()

### Shared Utility Methods

`BaseAIProvider` provides utility methods inherited by all providers:

#### JSON Parsing Utilities

```mermaid
graph LR
    Raw["Raw AI Response(may include markdown)"]
    Parse["safeJSONParse()"]
    Clean["cleanJSONString()"]
    Fix["fixCommonJSONErrors()"]
    Result["Parsed JSON Object"]
    
    Raw --> Parse
    Parse --> Clean
    Parse --> Fix
    Clean --> Result
    Fix --> Result
```

- **`safeJSONParse(rawResponse)`**: Robust parser that handles markdown code blocks, control characters, and malformed JSON. Attempts multiple repair strategies before failing.
- **`cleanJSONString(jsonString)`**: Character-level cleaning that escapes control characters and handles string boundaries.
- **`fixCommonJSONErrors(jsonString)`**: Fixes structural issues like missing commas between array elements and trailing commas.

**Sources:** [providers/baseProvider.js:87-312]()

#### Prompt Engineering Utilities

| Method | Purpose |
|--------|---------|
| `buildPrompt(text, options)` | Constructs prompts with Chain of Thought reasoning and Bloom's Taxonomy instructions |
| `getBloomInstructions(level)` | Returns cognitive level-specific guidance for question generation |
| `splitTextIntoChunks(text, maxChars)` | Splits long text at sentence boundaries for manageable processing |

The `buildPrompt()` method generates sophisticated prompts that include:
- Chain of Thought reasoning steps (analyze, draft, engineer distractors, validate)
- Bloom's Taxonomy cognitive level guidance
- Quality standards with good/bad examples
- Strict JSON output format specification

**Sources:** [providers/baseProvider.js:319-631]()

#### Response Standardization

The `standardizeResponse()` method normalizes provider-specific response formats into a consistent structure:

```javascript
{
  "questions": [
    {
      "questiontext": "...",
      "optiona": "...",
      "optionb": "...",
      "optionc": "...",
      "optiond": "...",
      "correctanswer": "A|B|C|D",
      "difficulty": "easy|medium|hard",
      "rationale": "..."
    }
  ],
  "provider": "gemini",
  "analysis": "...",
  "metadata": {
    "generated_at": "ISO timestamp",
    "num_questions": 10,
    "expected_questions": 10,
    "source": "gemini"
  }
}
```

This method handles field name variations (e.g., `questiontext` vs `question` vs `text`), validates required fields, and ensures correct answer format.

**Sources:** [providers/baseProvider.js:427-518]()

## Provider Selection Mechanism

### Default Provider Configuration

The system determines the active provider through the following priority:

1. **Environment variable**: `DEFAULT_PROVIDER` (e.g., `gemini`, `openai`, `anthropic`)
2. **Config object**: `config.defaultProvider` passed to `ProviderManager`
3. **Fallback**: `gemini` if neither is specified

The current provider can differ from the default through manual switching or smart routing.

**Sources:** [providers/providerManager.js:17-34]()

### Manual Provider Switching

```mermaid
flowchart TD
    Request["Client Request withprovider parameter"]
    Check{"hasProvider(name)?"}
    Switch["switchProvider(name)"]
    Current["Update currentProvider"]
    Error["Throw Error:Provider not available"]
    Generate["generateQuestions()"]
    
    Request --> Check
    Check -->|Yes| Switch
    Check -->|No| Error
    Switch --> Current
    Current --> Generate
```

The `switchProvider()` method validates provider availability before switching:

**Sources:** [providers/providerManager.js:240-247]()

### Smart Routing

When `SMART_ROUTING_ENABLED=true`, the `ProviderRouter` selects providers based on routing strategy:

| Strategy | Selection Logic |
|----------|-----------------|
| `balanced` | Weights cost (40%), performance (40%), availability (20%) |
| `cost` | Prioritizes lowest cost per request |
| `performance` | Prioritizes fastest response times |
| `availability` | Round-robin across available providers |

The router tracks provider performance metrics (success rate, average latency, error counts) and adjusts selection dynamically.

**Sources:** [providers/providerManager.js:256-305]()

## Available Providers

The system supports seven providers across commercial and self-hosted categories:

### Provider Comparison

| Provider | Class Name | Environment Variable | Default Model | Cost Tier |
|----------|-----------|---------------------|---------------|-----------|
| Google Gemini | `GeminiProvider` | `GEMINI_API_KEY` | `gemini-2.0-flash-exp` | Low |
| OpenAI | `OpenAIProvider` | `OPENAI_API_KEY` | `gpt-4o` | High |
| Anthropic Claude | `AnthropicProvider` | `ANTHROPIC_API_KEY` | `claude-3-5-sonnet-20241022` | High |
| DeepSeek | `DeepSeekProvider` | `DEEPSEEK_API_KEY` | `deepseek-chat` | Low |
| Kimi (Global) | `KimiProvider` | `KIMI_API_KEY` | `moonshot-v1-8k` | Medium |
| Kimi (China) | `KimiCnProvider` | `KIMICN_API_KEY` | `moonshot-v1-8k` | Medium |
| Local LLM | `LocalProvider` | `LOCAL_API_URL` | `llama3` | Free |

**Sources:** [providers/providerManager.js:64-161]()

### Provider Loading and Validation

Each provider implements `isConfigured()` to check configuration validity:

```mermaid
graph TB
    Load["loadProviders()"]
    
    subgraph "Per Provider"
        Create["new Provider(config)"]
        Init["provider.initialize()"]
        Valid{"isConfigured()?"}
        Add["providers.set(name, instance)"]
        Log["console.log('✓ loaded')"]
        Warn["console.warn('⚠ failed')"]
    end
    
    Load --> Create
    Create --> Init
    Init --> Valid
    Valid -->|true| Add
    Valid -->|false| Warn
    Add --> Log
```

The `listProviders()` method returns status for all providers, including unconfigured ones:

```javascript
[
  {
    name: "gemini",
    description: "Google Gemini Provider",
    configured: true,
    available: true
  },
  {
    name: "openai",
    description: "OpenAI Provider",
    configured: false,  // No API key
    available: false
  }
]
```

**Sources:** [providers/providerManager.js:208-234]()

### Provider Testing

The `testAllProviders()` method validates connectivity for all configured providers by calling each provider's `testConnection()` implementation. This is useful for diagnostic purposes and configuration verification.

**Sources:** [providers/providerManager.js:339-370]()

## Generation Flow with Providers

### Request Routing

```mermaid
flowchart TD
    Request["generateQuestions(text, options)"]
    SmartCheck{"Smart RoutingEnabled?"}
    SelectProvider["router.selectProvider()"]
    GetCurrent["getCurrentProvider()"]
    Generate["provider.generateQuestions()"]
    RecordSuccess["router.recordSuccess()"]
    RecordFailure["router.recordFailure()"]
    Return["Return standardized response"]
    
    Request --> SmartCheck
    SmartCheck -->|Yes| SelectProvider
    SmartCheck -->|No| GetCurrent
    SelectProvider --> Generate
    GetCurrent --> Generate
    Generate -->|Success| RecordSuccess
    Generate -->|Error| RecordFailure
    RecordSuccess --> Return
    RecordFailure --> Return
```

The `generateQuestions()` method in `ProviderManager`:
1. Checks if smart routing is enabled
2. Selects provider (smart or default)
3. Calls provider's `generateQuestions()`
4. Records metrics for routing decisions
5. Returns standardized response with metadata

**Sources:** [providers/providerManager.js:255-333]()

### Provider Response Processing

Each provider implementation:
1. Constructs prompt using `buildPrompt()` 
2. Calls provider-specific API
3. Parses response using `safeJSONParse()`
4. Standardizes output using `standardizeResponse()`
5. Returns result with provider metadata

The base class handles all parsing and standardization, while providers only implement API-specific communication logic.

**Sources:** [providers/baseProvider.js:40-42](), [providers/baseProvider.js:427-518]()