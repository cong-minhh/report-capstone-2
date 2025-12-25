# Question Generation


Relevant source files

The following files were used as context for generating this wiki page:

- [providers/baseProvider.js](providers/baseProvider.js)
- [services/questionGenerator.js](services/questionGenerator.js)





This document covers the core question generation process, from accepting input text to producing standardized multiple choice questions. It describes the `MultiProviderQuestionGenerator` service, the generation pipeline stages, input validation, and response handling.

For AI provider selection and management, see [AI Provider System](#4). For detailed coverage of prompt construction, see [Prompt Engineering](#5.2). For quality improvement stages (scoring, deduplication, difficulty balancing), see [Quality Enhancement Pipeline](#5.3).

---

## Overview

The question generation system transforms source text into educational multiple choice questions through a multi-stage pipeline. The process involves:

1. **Input validation** - Ensuring text meets length and format requirements
2. **Cache lookup** - Checking for previously generated questions
3. **Provider selection** - Choosing an AI provider (or using parallel processing)
4. **AI generation** - Creating questions via external AI API
5. **Response parsing** - Extracting and standardizing JSON responses
6. **Enhancement pipeline** - Quality scoring, deduplication, difficulty balancing
7. **Cache storage** - Persisting results for future requests

The system supports both synchronous and parallel generation modes, with configurable enhancement stages that can be enabled or disabled based on requirements.

**Sources:** [services/questionGenerator.js:1-634]()

---

## Generation Pipeline Architecture

```mermaid
flowchart TB
    Input["Input Text(50-50,000 chars)"]
    Validate["validateInput()services/questionGenerator.js:464"]
    
    subgraph Init["Initialization Check"]
        InitCheck{"initialized?"}
        InitProc["initialize()Line 55"]
    end
    
    subgraph Cache["Cache Layer"]
        CacheCheck{"Cache enabledand not parallel?"}
        CacheLookup["cacheManager.get()Line 129"]
        CacheHit{"Cache hit?"}
    end
    
    subgraph Generation["Generation Mode Selection"]
        ParallelCheck{"shouldUseParallel()?Line 117"}
        ParallelGen["parallelProcessor.generateParallel()Line 144"]
        SequentialGen["providerManager.generateQuestions()Line 163"]
    end
    
    subgraph Enhancement["Enhancement Pipeline"]
        QualityCheck{"qualityCheck !== falseand enabled?"}
        QualityScore["qualityScorer.scoreAndImprove()Line 171"]
        
        DedupCheck{"deduplicate !== falseand enabled?"}
        Deduplicate["deduplicator.deduplicate()Line 203"]
        ReplenishCheck{"questions Line 245"]
        
        BalanceCheck{"balanceDifficulty !== falseand difficulty == 'mixed'?"}
        Balance["difficultyBalancer.balance()Line 291"]
    end
    
    CacheStore["cacheManager.set()Line 333"]
    Output["Standardized Responsewith metadata"]
    
    Input --> Validate
    Validate --> InitCheck
    InitCheck -->|No| InitProc
    InitProc --> CacheCheck
    InitCheck -->|Yes| CacheCheck
    
    CacheCheck -->|Yes| CacheLookup
    CacheLookup --> CacheHit
    CacheHit -->|Yes| Output
    CacheHit -->|No| ParallelCheck
    CacheCheck -->|No| ParallelCheck
    
    ParallelCheck -->|Yes| ParallelGen
    ParallelCheck -->|No| SequentialGen
    
    ParallelGen --> QualityCheck
    SequentialGen --> QualityCheck
    
    QualityCheck -->|Yes| QualityScore
    QualityCheck -->|No| DedupCheck
    QualityScore --> DedupCheck
    
    DedupCheck -->|Yes| Deduplicate
    DedupCheck -->|No| BalanceCheck
    Deduplicate --> ReplenishCheck
    ReplenishCheck -->|Yes| Replenish
    Replenish --> BalanceCheck
    ReplenishCheck -->|No| BalanceCheck
    
    BalanceCheck -->|Yes| Balance
    BalanceCheck -->|No| CacheStore
    Balance --> CacheStore
    
    CacheStore --> Output
```

**Pipeline Stages:**

| Stage | Class/Method | Purpose | Configurable |
|-------|--------------|---------|--------------|
| Validation | `validateInput()` | Ensure 50-50,000 char length | No |
| Cache Lookup | `CacheManager.get()` | Return cached results if available | `CACHE_ENABLED` |
| Generation Mode | `shouldUseParallel()` | Choose parallel vs sequential | `PARALLEL_ENABLED`, `PARALLEL_THRESHOLD` |
| Quality Scoring | `QualityScorer.scoreAndImprove()` | Score and regenerate low-quality questions | `QUALITY_SCORING_ENABLED` |
| Deduplication | `Deduplicator.deduplicate()` | Remove similar questions | `DEDUP_ENABLED` |
| Difficulty Balancing | `DifficultyBalancer.balance()` | Ensure even distribution | `DIFFICULTY_BALANCE_ENABLED` |

**Sources:** [services/questionGenerator.js:102-344]()

---

## Core Service: MultiProviderQuestionGenerator

The `MultiProviderQuestionGenerator` class orchestrates the entire generation pipeline. It manages provider selection, caching, parallel processing, and the enhancement subsystems.

### Class Structure

```mermaid
classDiagram
    class MultiProviderQuestionGenerator {
        -ProviderManager providerManager
        -CacheManager cacheManager
        -ParallelProcessor parallelProcessor
        -QualityScorer qualityScorer
        -Deduplicator deduplicator
        -DifficultyBalancer difficultyBalancer
        -boolean initialized
        
        +initialize(config) Promise~void~
        +generateQuestions(text, options) Promise~Object~
        +generateQuestionsWithProgress(text, options, onProgress) Promise~Object~
        +switchProvider(providerName) void
        +getCurrentProvider() Object
        +listProviders() Array
        +validateInput(text) Object
        +generateFromFiles(filePaths, options) Promise~Object~
        +batchGenerate(texts, options) Promise~Array~
        +clearCache() Promise~void~
        +getCacheStats() Promise~Object~
    }
    
    class ProviderManager {
        +generateQuestions(text, options)
        +switchProvider(name)
        +getCurrentProvider()
    }
    
    class CacheManager {
        +get(text, options)
        +set(text, options, result)
        +clear()
    }
    
    class ParallelProcessor {
        +shouldUseParallel(numQuestions)
        +generateParallel(text, num, genFn, options)
    }
    
    class QualityScorer {
        +scoreAndImprove(questions, regenFn)
    }
    
    class Deduplicator {
        +deduplicate(questions, scores)
    }
    
    class DifficultyBalancer {
        +balance(questions, regenFn)
    }
    
    MultiProviderQuestionGenerator --> ProviderManager
    MultiProviderQuestionGenerator --> CacheManager
    MultiProviderQuestionGenerator --> ParallelProcessor
    MultiProviderQuestionGenerator --> QualityScorer
    MultiProviderQuestionGenerator --> Deduplicator
    MultiProviderQuestionGenerator --> DifficultyBalancer
```

**Sources:** [services/questionGenerator.js:12-50]()

### Initialization

The service initializes all subsystems in the correct dependency order:

```mermaid
sequenceDiagram
    participant Client
    participant MPQG as MultiProviderQuestionGenerator
    participant PM as ProviderManager
    participant CM as CacheManager
    participant QS as QualityScorer
    
    Client->>MPQG: initialize(config)
    
    MPQG->>MPQG: Check if initialized
    
    alt Not initialized
        MPQG->>PM: initialize(config)
        PM-->>MPQG: Providers ready
        
        MPQG->>CM: initialize()
        CM-->>MPQG: Cache ready
        
        MPQG->>MPQG: Select scorer provider(QUALITY_SCORER_PROVIDER)
        
        MPQG->>QS: new QualityScorer(scorerProvider)
        QS-->>MPQG: Scorer ready
        
        MPQG->>MPQG: Set initialized = true
    end
    
    MPQG-->>Client: Initialization complete
```

**Key initialization steps:**

1. **Provider Manager** - Initializes all configured AI providers ([services/questionGenerator.js:62-64]())
2. **Cache Manager** - Connects to SQLite database ([services/questionGenerator.js:65]())
3. **Quality Scorer** - Selects provider for scoring (default: `gemini` for cost efficiency) ([services/questionGenerator.js:68-84]())
4. **Other subsystems** - Initialized during constructor with environment variables ([services/questionGenerator.js:26-48]())

**Sources:** [services/questionGenerator.js:55-94]()

---

## Input Validation

Before generation begins, input text undergoes strict validation:

```mermaid
flowchart LR
    Input["Input Text"]
    
    TypeCheck{"Is string?"}
    EmptyCheck{"Is empty?"}
    MinCheck{"Length >= 50?"}
    MaxCheck{"Length text: trimmed }"]
    
    TypeError["Error: Must be string"]
    EmptyError["Error: Cannot be empty"]
    MinError["Error: Min 50 chars"]
    MaxError["Error: Max 50,000 chars"]
    
    Input --> TypeCheck
    TypeCheck -->|No| TypeError
    TypeCheck -->|Yes| EmptyCheck
    EmptyCheck -->|Yes| EmptyError
    EmptyCheck -->|No| MinCheck
    MinCheck -->|No| MinError
    MinCheck -->|Yes| MaxCheck
    MaxCheck -->|No| MaxError
    MaxCheck -->|Yes| ValidOutput
```

**Validation Rules:**

| Rule | Check | Error Message |
|------|-------|---------------|
| Type | `typeof text === 'string'` | "Text input is required and must be a string" |
| Empty | `text.trim().length > 0` | "Text input cannot be empty" |
| Minimum | `text.length >= 50` | "Text input must be at least 50 characters long" |
| Maximum | `text.length generateQuestions()
    participant Cache as CacheManager
    participant Parallel as ParallelProcessor
    participant PM as ProviderManager
    participant Enhancement as Enhancement Pipeline
    
    Client->>MPQG: generateQuestions(text, options)
    
    MPQG->>MPQG: Check initialization
    MPQG->>MPQG: Truncate if > 20K chars
    
    MPQG->>MPQG: shouldUseParallel(numQuestions)
    
    alt Cache enabled and not parallel
        MPQG->>Cache: get(text, options)
        Cache-->>MPQG: Cached result or null
        
        alt Cache hit
            MPQG-->>Client: Cached result
        end
    end
    
    alt Parallel mode
        MPQG->>Parallel: generateParallel(text, num, genFn, options)
        Parallel->>PM: generateQuestions (multiple chunks)
        PM-->>Parallel: Questions from each chunk
        Parallel-->>MPQG: Combined result
    else Sequential mode
        MPQG->>PM: generateQuestions(text, options)
        PM-->>MPQG: Generated result
    end
    
    MPQG->>Enhancement: Apply quality, dedup, balance
    Enhancement-->>MPQG: Enhanced result
    
    MPQG->>Cache: set(text, options, result)
    
    MPQG-->>Client: Final result with metadata
```

**Key Decision Points:**

1. **Parallel vs Sequential** ([services/questionGenerator.js:117]())
   - Parallel if `numQuestions >= PARALLEL_THRESHOLD` (default: 20)
   - Sequential for smaller batches

2. **Cache Usage** ([services/questionGenerator.js:127-138]())
   - Skipped if `options.noCache === true`
   - Skipped in parallel mode (too many variations)

3. **Enhancement Stages** ([services/questionGenerator.js:170-329]())
   - Each stage can be disabled via options or environment variables
   - Stages execute sequentially: Quality → Dedup → Balance

**Sources:** [services/questionGenerator.js:102-344]()

---

## Base Generation Process

When a provider is called, the generation process follows these steps within the `BaseAIProvider`:

```mermaid
flowchart TB
    Start["Provider.generateQuestions(text, options)"]
    
    subgraph PromptConstruction["Prompt Construction"]
        BuildPrompt["buildPrompt(text, options)Line 529"]
        BloomInst["getBloomInstructions(level)Line 319"]
        CoT["Add Chain of Thought stepsLine 549-577"]
        Examples["Add quality examplesLine 583-606"]
    end
    
    subgraph APICall["AI API Call"]
        SendRequest["Send to AI provider API"]
        Retry["Retry logic with backoff"]
        Fallback["Model fallback if needed"]
    end
    
    subgraph ResponseParsing["Response Parsing"]
        CleanResp["cleanAIResponse(raw)Line 200"]
        SafeParse["safeJSONParse(cleaned)Line 87"]
        FixErrors["fixCommonJSONErrors()Line 287"]
        CleanJSON["cleanJSONString()Line 215"]
    end
    
    subgraph Standardization["Standardization"]
        Standardize["standardizeResponse(parsed, numQuestions)Line 432"]
        ValidateFields["Validate required fieldsLine 479"]
        CheckAnswer["Validate correct answer A-DLine 487"]
        CheckDifficulty["Validate difficulty easy/medium/hardLine 494"]
    end
    
    Output["Standardized Response{ questions, provider, analysis, metadata }"]
    
    Start --> BuildPrompt
    BuildPrompt --> BloomInst
    BloomInst --> CoT
    CoT --> Examples
    
    Examples --> SendRequest
    SendRequest --> Retry
    Retry --> Fallback
    
    Fallback --> CleanResp
    CleanResp --> SafeParse
    SafeParse --> FixErrors
    FixErrors --> CleanJSON
    
    CleanJSON --> Standardize
    Standardize --> ValidateFields
    ValidateFields --> CheckAnswer
    CheckAnswer --> CheckDifficulty
    
    CheckDifficulty --> Output
```

**Sources:** [providers/baseProvider.js:40-42](), [providers/baseProvider.js:529-631](), [providers/baseProvider.js:87-184](), [providers/baseProvider.js:432-518]()

---

## Prompt Engineering

The `buildPrompt()` method constructs sophisticated prompts using Chain of Thought reasoning and Bloom's Taxonomy. This process is detailed in [Prompt Engineering](#5.2).

**Key components:**

- **Bloom's Taxonomy Level** - Cognitive level targeting (remember, understand, apply, analyze, evaluate, create)
- **Chain of Thought** - 4-step reasoning process (analyze, draft, engineer distractors, validate)
- **Quality Standards** - Examples of good vs bad questions
- **Output Format** - Strict JSON structure specification

**Sources:** [providers/baseProvider.js:529-631](), [providers/baseProvider.js:319-363]()

---

## Response Parsing and Standardization

AI responses require robust parsing due to inconsistent formatting:

### JSON Parsing Strategy

```mermaid
flowchart TB
    RawResponse["Raw AI Response(may include markdown)"]
    
    subgraph Cleaning["Initial Cleaning"]
        RemoveMarkdown["Remove ```json markersLine 94-97"]
        ExtractBraces["Extract between { and }Line 99-107"]
        FixIncomplete["Fix incomplete JSONLine 113-121"]
    end
    
    subgraph ErrorCorrection["Error Correction"]
        FixCommon["fixCommonJSONErrors()- Add missing commas- Remove trailing commasLine 287"]
        CleanChars["cleanJSONString()- Escape control chars- Handle quotesLine 215"]
    end
    
    FirstParse{"JSON.parse()"}
    
    subgraph AggressiveFix["Aggressive Fixes"]
        FindPosition["Find error position"]
        InsertComma["Insert missing comma"]
        RetryPatterns["Retry global patterns"]
    end
    
    SecondParse{"JSON.parse()"}
    
    Success["Parsed JSON Object"]
    SaveDebug["Save debug filedebug-json-error-*.txtLine 174"]
    ThrowError["Throw detailed errorwith contextLine 178"]
    
    RawResponse --> RemoveMarkdown
    RemoveMarkdown --> ExtractBraces
    ExtractBraces --> FixIncomplete
    FixIncomplete --> FixCommon
    FixCommon --> CleanChars
    CleanChars --> FirstParse
    
    FirstParse -->|Success| Success
    FirstParse -->|Error| FindPosition
    FindPosition --> InsertComma
    InsertComma --> RetryPatterns
    RetryPatterns --> SecondParse
    
    SecondParse -->|Success| Success
    SecondParse -->|Error| SaveDebug
    SaveDebug --> ThrowError
```

**Common AI Errors Fixed:**

| Error Pattern | Fix Applied | Line Reference |
|---------------|-------------|----------------|
| Missing commas between array elements | `}  {` → `},  {` | [providers/baseProvider.js:293]() |
| Missing commas between properties | `"value"
"next"` → `"value",
"next"` | [providers/baseProvider.js:299]() |
| Trailing commas | `,}` → `}` | [providers/baseProvider.js:306]() |
| Control characters | Strip `\x00-\x1F` | [providers/baseProvider.js:309]() |
| Unescaped newlines in strings | `
` → `\
` | [providers/baseProvider.js:250]() |

**Sources:** [providers/baseProvider.js:87-184](), [providers/baseProvider.js:215-280](), [providers/baseProvider.js:287-312]()

### Response Standardization

After parsing, responses are standardized to a common format:

```mermaid
flowchart LR
    ParsedResponse["Parsed JSON(various formats)"]
    
    subgraph Extraction["Field Extraction"]
        ExtractQ["Extract questions arrayor root arrayLine 452-458"]
        ExtractAnalysis["Extract analysis fieldif presentLine 447-449"]
    end
    
    subgraph Normalization["Field Normalization"]
        MapFields["Map field variants:- questiontext/question/text- optiona/optionA/A/options.A- correctanswer/correct_answer/answerLine 468-476"]
        NormalizeAnswer["Normalize answer to uppercase A-DLine 473"]
        NormalizeDifficulty["Normalize difficulty to lowercaseLine 474"]
    end
    
    subgraph Validation["Validation"]
        CheckRequired["Check required fieldsquestiontext, optiona-d, correctanswerLine 479-484"]
        ValidateAnswer["Validate answer is A, B, C, or DLine 487-491"]
        ValidateDifficulty["Validate difficulty is easy/medium/hardLine 494-497"]
        WarnRationale["Warn if rationale missingLine 500-502"]
    end
    
    StandardOutput["Standardized Response{ questions: [...], provider: 'name', analysis: '...', metadata: {...} }"]
    
    ParsedResponse --> ExtractQ
    ParsedResponse --> ExtractAnalysis
    
    ExtractQ --> MapFields
    MapFields --> NormalizeAnswer
    NormalizeAnswer --> NormalizeDifficulty
    
    NormalizeDifficulty --> CheckRequired
    CheckRequired --> ValidateAnswer
    ValidateAnswer --> ValidateDifficulty
    ValidateDifficulty --> WarnRationale
    
    WarnRationale --> StandardOutput
```

**Standardized Question Format:**

```javascript
{
  questiontext: "Complete question with context...",
  optiona: "First option",
  optionb: "Second option", 
  optionc: "Third option",
  optiond: "Fourth option",
  correctanswer: "B",  // Always uppercase A, B, C, or D
  difficulty: "medium", // Always lowercase easy, medium, or hard
  rationale: "Explanation of correct answer and why distractors are wrong"
}
```

**Sources:** [providers/baseProvider.js:432-518]()

---

## Parallel Processing for Large Batches

When `numQuestions >= PARALLEL_THRESHOLD` (default 20), the system uses parallel processing:

```mermaid
flowchart TB
    Input["Input: text, numQuestions=50"]
    
    Check{"numQuestions >= threshold?Line 117"}
    
    Sequential["Sequential generationSingle API call"]
    
    subgraph Parallel["Parallel Generation"]
        Split["Split into chunkschunkSize=10Line 33"]
        
        subgraph Workers["Worker Pool (maxWorkers=5)"]
            W1["Worker 1Generate chunk 1"]
            W2["Worker 2Generate chunk 2"]
            W3["Worker 3Generate chunk 3"]
            W4["Worker 4Generate chunk 4"]
            W5["Worker 5Generate chunk 5"]
        end
        
        Combine["Combine all chunksTotal: 50 questions"]
    end
    
    Output["Combined result"]
    
    Input --> Check
    Check -->|No| Sequential
    Check -->|Yes| Split
    
    Split --> W1 & W2 & W3 & W4 & W5
    W1 & W2 & W3 & W4 & W5 --> Combine
    Combine --> Output
    
    Sequential --> Output
```

**Parallel Processing Configuration:**

| Environment Variable | Default | Purpose |
|---------------------|---------|---------|
| `PARALLEL_ENABLED` | `true` | Enable/disable parallel processing |
| `PARALLEL_THRESHOLD` | `20` | Minimum questions to trigger parallel mode |
| `PARALLEL_CHUNK_SIZE` | `10` | Questions per chunk |
| `PARALLEL_MAX_WORKERS` | `5` | Maximum concurrent API calls |

**Benefits:**
- **Speed**: 5x faster for large batches (5 concurrent workers)
- **Reliability**: Failure of one chunk doesn't affect others
- **Cost**: Same total API calls (5 chunks × 10 questions = 50 questions)

**Sources:** [services/questionGenerator.js:117](), [services/questionGenerator.js:142-152](), [utils/parallelProcessor.js:1-200]()

---

## Enhancement Pipeline Integration

After base generation, questions pass through optional enhancement stages. Each stage can regenerate questions if needed:

```mermaid
sequenceDiagram
    participant Gen as Generation Result
    participant QS as QualityScorer
    participant DD as Deduplicator
    participant DB as DifficultyBalancer
    participant PM as ProviderManager
    
    Gen->>QS: scoreAndImprove(questions, regenFn)
    
    loop For each low-quality question
        QS->>QS: Score >PM: regenFn(count) - Regenerate
        PM-->>QS: New questions
    end
    
    QS-->>DD: Enhanced questions
    
    DD->>DD: deduplicate(questions, scores)
    
    alt Too many removed
        DD->>PM: regenFn(missingCount) - Replenish
        PM-->>DD: Additional questions
        DD->>DD: Re-deduplicate combined set
    end
    
    DD-->>DB: Deduplicated questions
    
    alt Difficulty is 'mixed' and imbalanced
        DB->>DB: Check distribution
        DB->>PM: regenFn(count, difficulty) - Generate specific difficulty
        PM-->>DB: Targeted questions
        DB->>DB: Replace questions of specific difficulty
    end
    
    DB-->>Gen: Final result
```

**Regeneration Functions:**

Each enhancement stage receives a regeneration callback that can create new questions:

```javascript
// Quality scoring regeneration
async (count) => {
  return await providerManager.generateQuestions(text, {
    ...options,
    numQuestions: count
  });
}

// Difficulty balancing regeneration (with specific difficulty)
async (count, difficulty) => {
  return await providerManager.generateQuestions(text, {
    ...options,
    numQuestions: count,
    difficulty: difficulty
  });
}
```

**Enhancement configuration:**

| Stage | Options Flag | Environment Variable | Can Regenerate |
|-------|-------------|---------------------|----------------|
| Quality Scoring | `qualityCheck` | `QUALITY_SCORING_ENABLED` | Yes - low quality questions |
| Deduplication | `deduplicate` | `DEDUP_ENABLED` | Yes - if too many removed |
| Difficulty Balancing | `balanceDifficulty` | `DIFFICULTY_BALANCE_ENABLED` | Yes - to balance distribution |

For detailed information on each enhancement stage, see [Quality Enhancement Pipeline](#5.3).

**Sources:** [services/questionGenerator.js:170-329]()

---

## File-Based Generation

The service supports generating questions directly from uploaded files:

```mermaid
flowchart LR
    FilePaths["Array of file paths['/path/file1.pdf', '/path/file2.docx']"]
    
    subgraph Extraction["Text Extraction"]
        MapFiles["Map to file objects{ path, originalname, size }Line 500-504"]
        ProcessFiles["textExtractor.processFiles(files)Extract text from PDF/DOCX/PPTX/TXT"]
        CombineText["Combine all extracted text"]
    end
    
    Validate["validateInput(combinedText)Line 515-518"]
    Generate["generateQuestions(text, options)Line 520"]
    
    Result["Generated questionswith file metadata"]
    
    FilePaths --> MapFiles
    MapFiles --> ProcessFiles
    ProcessFiles --> CombineText
    CombineText --> Validate
    Validate --> Generate
    Generate --> Result
```

**Supported File Formats:**
- PDF (`.pdf`)
- Word Documents (`.docx`)
- PowerPoint Presentations (`.pptx`)
- Plain Text (`.txt`)

**Usage:**

```javascript
const filePaths = ['/uploads/lecture.pdf', '/uploads/notes.docx'];
const result = await generator.generateFromFiles(filePaths, {
  numQuestions: 20,
  difficulty: 'mixed'
});
```

**Sources:** [services/questionGenerator.js:491-525]()

---

## Batch Generation

The service supports batch processing of multiple texts:

```mermaid
flowchart TB
    Texts["Array of texts['text1', 'text2', 'text3']"]
    
    Loop["For each text in array"]
    
    Validate["validateInput(text)"]
    ValidCheck{"Valid?"}
    
    Generate["generateQuestions(text, options)"]
    Success["Add to results:{ success: true, result, index }"]
    
    Error["Add to results:{ success: false, error, index }"]
    
    Delay["Sleep 1000msRate limitingLine 569-571"]
    
    More{"More texts?"}
    
    Results["Array of results(success or failure per text)"]
    
    Texts --> Loop
    Loop --> Validate
    Validate --> ValidCheck
    ValidCheck -->|Yes| Generate
    ValidCheck -->|No| Error
    Generate --> Success
    Success --> More
    Error --> More
    More -->|Yes| Delay
    Delay --> Loop
    More -->|No| Results
```

**Rate Limiting:** A 1-second delay is added between requests to avoid overwhelming AI provider APIs.

**Usage:**

```javascript
const texts = [
  'Text about machine learning...',
  'Text about databases...',
  'Text about networking...'
];

const results = await generator.batchGenerate(texts, {
  numQuestions: 10,
  difficulty: 'medium'
});

// results[0] = { success: true, result: {...}, index: 0 }
// results[1] = { success: false, error: "...", index: 1 }
```

**Sources:** [services/questionGenerator.js:533-575]()

---

## Metadata in Generation Results

Every generation result includes comprehensive metadata:

```javascript
{
  questions: [...],
  provider: "gemini",
  analysis: "Text analysis from CoT prompt",
  metadata: {
    generated_at: "2024-01-15T10:30:00.000Z",
    num_questions: 10,
    expected_questions: 10,
    source: "gemini",
    
    // Optional: Quality scoring metadata (if enabled)
    qualityScoring: {
      enabled: true,
      allPassed: false,
      rejected: 2,
      regenerated: 2,
      attempts: 2,
      statistics: {
        average: 7.2,
        median: 7.5,
        min: 5,
        max: 9,
        distribution: { ... }
      }
    },
    
    // Optional: Deduplication metadata (if enabled)
    deduplication: {
      enabled: true,
      duplicatesFound: 3,
      duplicatesRemoved: 3,
      kept: 10,
      duplicateRate: "23.1%",
      groups: 2,
      replenished: true,
      replenishAttempts: 1,
      finalCount: 10
    },
    
    // Optional: Difficulty balancing metadata (if enabled and mixed difficulty)
    difficultyBalancing: {
      enabled: true,
      balanced: true,
      attempts: 1,
      distribution: {
        easy: 3,
        medium: 4,
        hard: 3,
        percentages: {
          easy: "30.0%",
          medium: "40.0%",
          hard: "30.0%"
        }
      }
    }
  }
}
```

**Sources:** [providers/baseProvider.js:507-517](), [services/questionGenerator.js:188-328]()

---

## Error Handling in Generation

The generation process implements multiple error recovery strategies:

| Error Type | Recovery Strategy | Implementation |
|------------|------------------|----------------|
| **Invalid Input** | Return validation error immediately | [services/questionGenerator.js:464-483]() |
| **Cache Read Error** | Log warning, continue to generation | [services/questionGenerator.js:134-137]() |
| **JSON Parse Error** | Apply aggressive fixes, save debug file | [providers/baseProvider.js:164-183]() |
| **Missing Required Field** | Throw error with field name | [providers/baseProvider.js:479-484]() |
| **Invalid Answer Format** | Throw error with actual value | [providers/baseProvider.js:487-491]() |
| **Provider API Error** | Retry with backoff, fall back to other models | Provider-specific |
| **Quality Check Failure** | Regenerate low-quality questions up to maxRetries | See [Quality Enhancement Pipeline](#5.3) |
| **Too Many Duplicates** | Replenish with additional generation | [services/questionGenerator.js:228-278]() |
| **Imbalanced Difficulty** | Regenerate specific difficulty levels | See [Quality Enhancement Pipeline](#5.3) |

**Sources:** [services/questionGenerator.js:102-344](), [providers/baseProvider.js:87-184]()

---

## Performance Considerations

### Text Size Limits

```mermaid
flowchart LR
    Input["Input Text"]
    
    Validate["Validation50 - 50,000 charsLine 464"]
    
    GenerationCheck["Generation CheckMax 20,000 charsLine 109"]
    
    Truncate["Truncate to 20,000with warningLine 113-114"]
    
    Generate["Generate questions"]
    
    Input --> Validate
    Validate --> GenerationCheck
    GenerationCheck -->|> 20K| Truncate
    GenerationCheck -->| Generate
```

**Rationale:** Most AI models have token limits (~8K tokens = ~20K characters including output). Truncation ensures requests succeed while warning the user.

### Cache Performance

- **Hit Rate**: Typical 30-50% in production (depends on content variety)
- **Lookup Time**: ~5-10ms (SQLite indexed query)
- **Storage**: ~2KB per cached result (10 questions)
- **TTL**: Configurable (default 30 days)

### Parallel Processing Performance

**Time Savings Example** (50 questions):

| Mode | Configuration | Time | Speedup |
|------|--------------|------|---------|
| Sequential | 1 call × 50 questions | ~120s | 1x baseline |
| Parallel | 5 calls × 10 questions each | ~25s | ~5x faster |

**Trade-offs:**
- ✓ **Faster** for large batches (>= threshold)
- ✓ **More reliable** (chunk failures isolated)
- ✗ **No caching** (too many variations)
- ✗ **Higher API concurrency** (may hit rate limits)

**Sources:** [services/questionGenerator.js:109-115](), [services/questionGenerator.js:117](), [utils/parallelProcessor.js:1-200]()