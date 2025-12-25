# CLI Tools


Relevant source files

The following files were used as context for generating this wiki page:

- [README.md](README.md)
- [cli/config.js](cli/config.js)





This document covers the command-line interface (CLI) tools provided by the NLP Question Generator system. These tools enable users to manage configuration, test providers, and generate questions directly from the terminal without running the HTTP server.

For information about the interactive setup wizard that runs on first launch, see [Setup Wizard](#8.2). For details on the configuration CLI's interface and workflow, see [Configuration CLI](#8.1).

---

## Overview

The system provides two primary CLI entry points:

| Tool | Command | Purpose |
|------|---------|---------|
| **Configuration Manager** | `npm run config` | Interactive API key and provider management |
| **Generation CLI** | `node cli/cli.js` | Direct question generation from text or files |

Both tools operate independently of the HTTP server and provide immediate feedback for testing and administration tasks.

**Sources:** [README.md:46-56](), [cli/config.js:1-15]()

---

## CLI Architecture

```mermaid
graph TB
    subgraph "CLI Entry Points"
        ConfigCLI["config.jsConfigManager"]
        GenCLI["cli.jsGeneration CLI"]
    end
    
    subgraph "Configuration Layer"
        EnvFile[".env File"]
        EnvReader["readEnv()"]
        EnvWriter["writeEnv()"]
    end
    
    subgraph "Interactive Interface"
        Readline["readline Interface"]
        MainMenu["showMainMenu()"]
        ViewConfig["viewConfig()"]
        ConfigKeys["configureApiKeys()"]
        SetProvider["setDefaultProvider()"]
        ShowHelp["showHelp()"]
    end
    
    subgraph "Core Services"
        PM["ProviderManager"]
        QG["MultiProviderQuestionGenerator"]
    end
    
    ConfigCLI --> Readline
    Readline --> MainMenu
    MainMenu --> ViewConfig
    MainMenu --> ConfigKeys
    MainMenu --> SetProvider
    MainMenu --> ShowHelp
    
    ViewConfig --> EnvReader
    ConfigKeys --> EnvReader
    ConfigKeys --> EnvWriter
    SetProvider --> EnvReader
    SetProvider --> EnvWriter
    
    EnvReader --> EnvFile
    EnvWriter --> EnvFile
    
    GenCLI --> PM
    GenCLI --> QG
    
    style ConfigCLI fill:#f9f9f9
    style GenCLI fill:#f9f9f9
    style EnvFile fill:#efefef
```

**Diagram: CLI Tools System Architecture**

The CLI architecture separates configuration management (`ConfigManager`) from generation operations. The `ConfigManager` operates directly on the `.env` file using `readEnv()` and `writeEnv()` methods, while the generation CLI leverages the same core services (`ProviderManager`, `MultiProviderQuestionGenerator`) used by the HTTP API.

**Sources:** [cli/config.js:11-93]()

---

## Configuration Manager

The `ConfigManager` class provides an interactive terminal interface for managing API keys and provider settings without manually editing the `.env` file.

### Invocation

```bash
npm run config
# or
node cli/config.js
```

### Main Menu Structure

```mermaid
flowchart TD
    Start["npm run config"]
    Init["init()"]
    CheckEnv{".env exists?"}
    CreateEnv["Create .env fromenv.example or new"]
    Menu["showMainMenu()"]
    
    subgraph "Menu Options"
        Opt1["1. View CurrentConfiguration"]
        Opt2["2. ConfigureAPI Keys"]
        Opt3["3. Set DefaultAI Provider"]
        Opt4["4. Help &Documentation"]
        Opt0["0. Exit"]
    end
    
    View["viewConfig()"]
    Config["configureApiKeys()"]
    SetDef["setDefaultProvider()"]
    Help["showHelp()"]
    Exit["rl.close()process.exit(0)"]
    
    Back["backToMenu()"]
    
    Start --> Init
    Init --> CheckEnv
    CheckEnv -->|No| CreateEnv
    CheckEnv -->|Yes| Menu
    CreateEnv --> Menu
    
    Menu --> Opt1
    Menu --> Opt2
    Menu --> Opt3
    Menu --> Opt4
    Menu --> Opt0
    
    Opt1 --> View
    Opt2 --> Config
    Opt3 --> SetDef
    Opt4 --> Help
    Opt0 --> Exit
    
    View --> Back
    Config --> Back
    SetDef --> Back
    Help --> Back
    Back --> Menu
```

**Diagram: Configuration Manager Flow**

The menu provides a loop-based interface where each option returns to the main menu via `backToMenu()` after completion. The only exit path is option 0, which calls `rl.close()` and `process.exit(0)`.

**Sources:** [cli/config.js:78-136]()

---

## Configuration Operations

### View Current Configuration

The `viewConfig()` method displays the current state of all API keys and the default provider.

**Implementation Details:**
- Reads `.env` file via `readEnv()` [cli/config.js:25-44]()
- Masks API keys showing only first 8 characters: `key.substring(0, 8) + '*'.repeat(...)` [cli/config.js:165]()
- Displays status for all six supported providers [cli/config.js:153-170]()

**Provider Status Display:**

| Environment Variable | Provider Name | Status Format |
|---------------------|---------------|---------------|
| `GEMINI_API_KEY` | Google Gemini | `AIzaSyBa********` or `❌ Not configured` |
| `OPENAI_API_KEY` | OpenAI GPT | `sk-proj-********` or `❌ Not configured` |
| `ANTHROPIC_API_KEY` | Anthropic Claude | `sk-ant-********` or `❌ Not configured` |
| `DEEPSEEK_API_KEY` | DeepSeek | `sk-********` or `❌ Not configured` |
| `KIMI_API_KEY` | Kimi AI Global | Masked or `❌ Not configured` |
| `KIMICN_API_KEY` | Kimi AI China | Masked or `❌ Not configured` |

**Sources:** [cli/config.js:141-176]()

---

### Configure API Keys

The `configureApiKeys()` method provides an interactive prompt sequence for updating API keys.

```mermaid
sequenceDiagram
    participant User
    participant ConfigKeys as "configureApiKeys()"
    participant ReadEnv as "readEnv()"
    participant WriteEnv as "writeEnv()"
    participant File as ".env File"
    
    User->>ConfigKeys: Select option 2
    ConfigKeys->>ReadEnv: Load current values
    ReadEnv->>File: Read
    File-->>ReadEnv: Current env
    ReadEnv-->>ConfigKeys: env object
    
    loop For each provider
        ConfigKeys->>User: Show current (masked)
        ConfigKeys->>User: Prompt for new key
        User-->>ConfigKeys: Enter key or skip
        ConfigKeys->>ConfigKeys: Update env[KEY] if provided
    end
    
    ConfigKeys->>WriteEnv: Save updated env
    WriteEnv->>File: Write with headers
    WriteEnv-->>ConfigKeys: Success
    ConfigKeys->>User: "✓ Configuration saved"
    ConfigKeys->>User: "⚠ Restart server"
```

**Diagram: API Key Configuration Sequence**

**Key Features:**
- Shows current value (masked) before prompting [cli/config.js:198-205]()
- Pressing Enter without input preserves existing value [cli/config.js:209-212]()
- Updates all keys in memory before single write operation [cli/config.js:215]()
- Reminds user to restart server for changes to take effect [cli/config.js:217]()

**Sources:** [cli/config.js:181-220]()

---

### Set Default Provider

The `setDefaultProvider()` method allows selection of the default AI provider from configured options.

**Selection Process:**

1. **Filter Configured Providers** - Only shows providers with valid API keys [cli/config.js:252-256]()
2. **Display Current Default** - Shows `env.DEFAULT_PROVIDER` or 'gemini' [cli/config.js:264-265]()
3. **Numbered Selection** - Presents 1-N menu of available providers [cli/config.js:268-271]()
4. **Update and Save** - Writes `DEFAULT_PROVIDER` to `.env` [cli/config.js:286-289]()

**Provider Mapping:**

```mermaid
graph LR
    subgraph "Environment Variables"
        GK["GEMINI_API_KEY"]
        OK["OPENAI_API_KEY"]
        AK["ANTHROPIC_API_KEY"]
        DK["DEEPSEEK_API_KEY"]
        KK["KIMI_API_KEY"]
        KCK["KIMICN_API_KEY"]
    end
    
    subgraph "Provider Keys"
        G["gemini"]
        O["openai"]
        A["anthropic"]
        D["deepseek"]
        K["kimi"]
        KC["kimicn"]
    end
    
    subgraph "Configuration"
        DP["DEFAULT_PROVIDER"]
    end
    
    GK -.maps to.-> G
    OK -.maps to.-> O
    AK -.maps to.-> A
    DK -.maps to.-> D
    KK -.maps to.-> K
    KCK -.maps to.-> KC
    
    G --> DP
    O --> DP
    A --> DP
    D --> DP
    K --> DP
    KC --> DP
```

**Diagram: Provider Key Mapping**

The mapping between environment variable names and provider keys is defined in `providerMap` [cli/config.js:234-241]().

**Sources:** [cli/config.js:227-295]()

---

## Environment File Management

### File Structure

The `writeEnv()` method generates a formatted `.env` file with headers and sections:

```
# NLP Question Generator Environment Variables
# Generated by config tool

# API Keys
GEMINI_API_KEY=AIzaSyBa...
OPENAI_API_KEY=sk-proj-...
ANTHROPIC_API_KEY=sk-ant-...
DEEPSEEK_API_KEY=sk-...
KIMI_API_KEY=...
KIMICN_API_KEY=...

# Default AI Provider
# Options: gemini, openai, anthropic, deepseek, kimi, kimicn
DEFAULT_PROVIDER=gemini

# Server Configuration
PORT=3000
NODE_ENV=development
```

**Implementation:** [cli/config.js:49-73]()

### Reading Logic

The `readEnv()` method parses the `.env` file with robust handling:

```mermaid
flowchart TD
    Start["readEnv()"]
    Check{".env exists?"}
    Read["fs.readFileSync"]
    Split["Split by newline"]
    
    Loop["For each line"]
    Trim["line.trim()"]
    CheckEmpty{"Empty orstarts with #?"}
    ParseKV["Split by '='"]
    Store["env[key] = value"]
    
    Return["return env"]
    
    Start --> Check
    Check -->|Yes| Read
    Check -->|No| Return
    Read --> Split
    Split --> Loop
    Loop --> Trim
    Trim --> CheckEmpty
    CheckEmpty -->|Yes| Loop
    CheckEmpty -->|No| ParseKV
    ParseKV --> Store
    Store --> Loop
    Loop -->|Done| Return
```

**Diagram: Environment File Parsing**

**Parsing Features:**
- Skips empty lines and comments [cli/config.js:34]()
- Handles values containing `=` by joining remainder [cli/config.js:35-38]()
- Returns empty object if file doesn't exist [cli/config.js:26-28]()

**Sources:** [cli/config.js:25-44]()

---

## Help Documentation

The `showHelp()` method provides comprehensive documentation accessible from the CLI:

**Content Sections:**

| Section | Information Provided |
|---------|---------------------|
| **Supported AI Providers** | Direct links to API key acquisition pages |
| **Configuration** | Security reminders and best practices |
| **How to Use** | Step-by-step setup instructions |
| **API Endpoints** | Available REST endpoints |
| **Tips** | Provider recommendations and troubleshooting |

**Provider Links:**
- Google Gemini: `https://makersuite.google.com/app/apikey`
- OpenAI: `https://platform.openai.com/api-keys`
- Anthropic: `https://console.anthropic.com/`
- DeepSeek: `https://platform.deepseek.com/`
- Kimi AI Global: `https://platform.moonshot.ai/`
- Kimi AI China: `https://platform.moonshot.cn/`

**Sources:** [cli/config.js:300-337]()

---

## Generation CLI

The generation CLI (`cli/cli.js`) provides direct question generation capabilities from the command line.

### Usage Examples

```bash
# Generate from text
node cli/cli.js generate "Your text here"

# Generate from file
node cli/cli.js generate-from-file path/to/document.pdf --provider=local

# Specify provider
node cli/cli.js generate "Text" --provider=openai

# Specify number of questions
node cli/cli.js generate "Text" --num=10
```

**Sources:** [README.md:46-56]()

### Integration with Core Services

```mermaid
graph TB
    CLI["cli.jsCommand Parser"]
    
    subgraph "Command Handlers"
        GenText["generate command"]
        GenFile["generate-from-file command"]
    end
    
    subgraph "Core Services"
        PM["ProviderManager"]
        QG["MultiProviderQuestionGenerator"]
        FileProc["File ProcessorsPDF, DOCX, PPTX"]
    end
    
    subgraph "Output"
        Console["console.log()JSON output"]
        File["Write to fileoptional"]
    end
    
    CLI --> GenText
    CLI --> GenFile
    
    GenText --> PM
    GenText --> QG
    GenFile --> FileProc
    FileProc --> QG
    
    QG --> Console
    QG --> File
    
    PM -.provides.-> QG
```

**Diagram: Generation CLI Architecture**

The generation CLI reuses the same `ProviderManager` and `MultiProviderQuestionGenerator` services used by the HTTP API, ensuring consistent behavior and quality across interfaces.

**Sources:** [README.md:46-56]()

---

## Technical Implementation

### Readline Interface

The `ConfigManager` uses Node.js `readline` module for interactive prompts:

```javascript
this.rl = readline.createInterface({
    input: process.stdin,
    output: process.stdout
});
```

**Key Methods:**
- `question(prompt)` - Async wrapper around `rl.question()` [cli/config.js:342-348]()
- `rl.close()` - Cleanup on exit [cli/config.js:130]()

**Sources:** [cli/config.js:16-19](), [cli/config.js:342-348]()

---

### Initialization Flow

```mermaid
sequenceDiagram
    participant Main as "require.main"
    participant CM as "ConfigManager"
    participant FS as "File System"
    participant Menu as "showMainMenu()"
    
    Main->>CM: new ConfigManager()
    Main->>CM: init()
    CM->>FS: Check .env exists
    
    alt .env missing
        CM->>FS: Check env.example exists
        alt env.example exists
            CM->>FS: copyFileSync(env.example, .env)
            CM->>CM: Log "✓ Created .env from template"
        else env.example missing
            CM->>CM: writeEnv({})
            CM->>CM: Log "✓ Created new .env"
        end
    end
    
    CM->>Menu: showMainMenu()
    Menu-->>Main: Interactive loop
```

**Diagram: ConfigManager Initialization**

The initialization ensures a `.env` file exists before presenting the menu. If `env.example` is available, it's used as a template; otherwise, a minimal file is created.

**Sources:** [cli/config.js:78-93](), [cli/config.js:361-367]()

---

## Error Handling

### Exit and Cleanup

The `ConfigManager` handles process exit cleanly:

```javascript
case '0':
    console.log('Goodbye! Restart your server to apply changes.');
    this.rl.close();
    process.exit(0);
```

### Error Recovery

The main module includes error handling for configuration failures:

```javascript
if (require.main === module) {
    const configManager = new ConfigManager();
    configManager.init().catch(error => {
        console.error('Configuration failed:', error);
        process.exit(1);
    });
}
```

**Sources:** [cli/config.js:128-131](), [cli/config.js:361-367]()

---

## Integration Points

### Server Integration

The CLI tools operate independently but configure the same environment that the server uses:

| CLI Tool | Server Impact |
|----------|---------------|
| Configure API Keys | Server reads keys on startup via `ProviderManager.initialize()` |
| Set Default Provider | Server uses `DEFAULT_PROVIDER` in `MultiProviderQuestionGenerator` |
| Help Documentation | Documents same API endpoints served by Express |

### Configuration Persistence

```mermaid
flowchart LR
    CLI["CLI Tools"]
    Env[".env File"]
    Server["Server Process"]
    
    subgraph "Startup"
        Load["dotenv.config()"]
        PM["ProviderManager"]
        Init["initialize()"]
    end
    
    CLI -->|writeEnv| Env
    Env -->|read on startup| Load
    Load --> PM
    PM --> Init
    
    Server --> Load
```

**Diagram: Configuration Persistence Flow**

Changes made via CLI tools require server restart because the `.env` file is only read during initialization via `dotenv.config()`.

**Sources:** [cli/config.js:49-73](), [cli/config.js:217](), [cli/config.js:289]()

---

## Best Practices

### Security Considerations

1. **Never Commit .env** - The `.env` file contains sensitive API keys
2. **Use Config Tool** - Avoid manually editing to prevent syntax errors
3. **Verify After Changes** - Use "View Current Configuration" to confirm updates
4. **Restart Required** - Always restart the server after configuration changes

### Workflow Recommendations

1. **Initial Setup**: Run `npm run config` before first server start
2. **Provider Testing**: Use generation CLI to test providers before production
3. **Key Rotation**: Use config tool to update keys without manual file editing
4. **Multi-Provider Setup**: Configure multiple providers for fallback capability

**Sources:** [cli/config.js:312-315]()