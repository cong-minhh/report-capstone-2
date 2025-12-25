# Overview


Relevant source files

The following files were used as context for generating this wiki page:

- [README.md](README.md)
- [lang/en/classengage.php](lang/en/classengage.php)





## Purpose and Scope

This document provides a high-level introduction to the `mod_classengage` Moodle activity plugin, an AI-powered in-class engagement system that enables real-time interactive quizzing with comprehensive analytics. This overview covers the system's architecture, core components, data model, and integration points. For detailed information about specific subsystems, see the dedicated pages: [System Architecture](#1.1), [Database Schema](#1.2), and [User Workflows](#1.3).

**Sources:** [README.md:1-11](), [lang/en/classengage.php:27-32]()

## System Summary

`mod_classengage` is a Moodle activity module that transforms lectures into interactive learning experiences through real-time quizzing. The plugin supports dual participation modes (web-based and physical clickers), automatic question generation via NLP services, and provides a comprehensive analytics dashboard for post-session review.

The system consists of five functional layers that handle content management, session orchestration, real-time engagement, analytics processing, and data persistence. External integrations include an NLP service for AI-powered question generation and a Web Services REST API for physical clicker device submission.

**Sources:** [README.md:3-11](), [lang/en/classengage.php:29]()

## Key Capabilities

| Feature | Description | Primary Files |
|---------|-------------|---------------|
| **Slide Upload & Processing** | Upload PDF/PPT/PPTX slides with file validation and storage | `slides.php`, `slide_processor.php` |
| **AI Question Generation** | Automatic question generation from slides via NLP service | NLP endpoint configuration, question generation flow |
| **Manual Question Management** | Create, edit, approve, and organize quiz questions | `questions.php` |
| **Live Quiz Sessions** | Real-time synchronous quizzes with configurable time limits and shuffling | `sessions.php`, `session_manager.php` |
| **Dual Participation Modes** | Web-based submission and physical clicker integration | `ajax.php`, Web Services API |
| **Instructor Control Panel** | Live session management with real-time response monitoring | `controlpanel.php` |
| **Comprehensive Analytics** | Multi-dimensional analytics with engagement, comprehension, and performance tracking | `analytics_engine.php`, `analytics_renderer.php` |
| **Gradebook Integration** | Automatic grade calculation and synchronization | `classengage_grade_item_update()` |
| **Data Export** | CSV/Excel export with four report types | `export.php`, `export_manager.php` |

**Sources:** [README.md:12-33](), [lang/en/classengage.php:54-301]()

## System Architecture Overview

The following diagram maps the high-level architecture to specific code entities and file locations within the codebase:

```mermaid
graph TB
    subgraph "Moodle Core APIs"
        MDB["Moodle Database(global $DB)"]
        MFiles["File Storage API(file_storage)"]
        MEvents["Event System(\core\event\base)"]
        MGrade["Gradebook(grade_update)"]
        MWS["Web Services(external_api)"]
        MCache["Cache API(cache_store)"]
    end
    
    subgraph "mod_classengage Plugin"
        subgraph "Entry Points"
            ViewPHP["view.php(main activity page)"]
            SlidesPHP["slides.php(slide management)"]
            QuestionsPHP["questions.php(question management)"]
            SessionsPHP["sessions.php(session management)"]
            ControlPHP["controlpanel.php(live control)"]
            AnalyticsPHP["analytics.php(analytics dashboard)"]
            AJAXPHP["ajax.php(AJAX handler)"]
            ExportPHP["export.php(data export)"]
        end
        
        subgraph "Business Logic Classes"
            SessionMgr["session_manager(classes/)"]
            SlideProc["slide_processor(classes/)"]
            AnalyticsEng["analytics_engine(classes/)"]
            AnalyticsRend["analytics_renderer(classes/)"]
            ChartTrans["chart_data_transformer(classes/)"]
            ExportMgr["export_manager(classes/)"]
        end
        
        subgraph "Web Services API"
            ExtAPI["external.php(API definitions)"]
            ClickerSubmit["submit_clicker_response"]
            BulkSubmit["submit_bulk_responses"]
        end
        
        subgraph "Client JavaScript"
            SlidesJS["slides_manager.js(amd/src/)"]
            ChartsJS["analytics_charts.js(amd/src/)"]
        end
        
        subgraph "Database Tables"
            TblMain["classengage"]
            TblSessions["classengage_sessions"]
            TblQuestions["classengage_questions"]
            TblSlides["classengage_slides"]
            TblResponses["classengage_responses"]
            TblSessQ["classengage_session_questions"]
            TblClickers["classengage_clicker_devices"]
        end
    end
    
    subgraph "External Services"
        NLP["NLP Service(nlpendpoint config)"]
        ClickerHub["Physical Clicker Hub(REST client)"]
    end
    
    ViewPHP --> SessionMgr
    SlidesPHP --> SlideProc
    QuestionsPHP --> MDB
    SessionsPHP --> SessionMgr
    ControlPHP --> SessionMgr
    AnalyticsPHP --> AnalyticsEng
    AJAXPHP --> AnalyticsEng
    ExportPHP --> ExportMgr
    
    SlideProc --> MFiles
    SlideProc --> NLP
    SessionMgr --> MEvents
    AnalyticsEng --> MCache
    AnalyticsRend --> ChartTrans
    ChartTrans --> ChartsJS
    
    SessionMgr --> TblSessions
    SlideProc --> TblSlides
    QuestionsPHP --> TblQuestions
    AJAXPHP --> TblResponses
    ExtAPI --> TblResponses
    ExtAPI --> TblClickers
    
    ClickerHub --> MWS
    MWS --> ExtAPI
    ClickerSubmit --> MGrade
    BulkSubmit --> MGrade
    
    TblMain --> MDB
    TblSessions --> MDB
    TblQuestions --> MDB
    TblSlides --> MDB
    TblResponses --> MDB
    TblSessQ --> MDB
    TblClickers --> MDB
```

**Architecture Layers:**

1. **Content Management Layer**: Handles slide uploads (`slides.php`), file processing (`slide_processor`), and question management (`questions.php`)
2. **Session Management Layer**: Controls quiz lifecycle via `session_manager` class and `sessions.php` interface
3. **Real-time Engagement Layer**: Provides AJAX polling (`ajax.php`) for web participants and REST API (`external.php`) for clicker devices
4. **Analytics Layer**: Processes response data via `analytics_engine` with 20+ metric methods, renders visualizations via `analytics_renderer` and `chart_data_transformer`
5. **Data Layer**: Seven database tables persisting all system state, with 2-second TTL caching via `response_stats` cache

**Sources:** [README.md:34-71](), Diagram 1, Diagram 4

## Core Database Tables

The plugin defines seven database tables in `db/install.xml`:

| Table Name | Purpose | Key Fields |
|------------|---------|------------|
| `classengage` | Activity instance configuration | `id`, `course`, `name`, `intro`, `grade` |
| `classengage_sessions` | Quiz session state and metadata | `id`, `classengageid`, `name`, `status`, `currentquestion`, `timecreated`, `timestarted`, `timecompleted` |
| `classengage_questions` | Question bank (manual and AI-generated) | `id`, `classengageid`, `slideid`, `questiontext`, `optiona`, `optionb`, `optionc`, `optiond`, `correctanswer`, `difficulty`, `status`, `source` |
| `classengage_slides` | Uploaded slide files and processing status | `id`, `classengageid`, `title`, `filename`, `fileid`, `status`, `timeuploaded` |
| `classengage_responses` | Individual student answer submissions | `id`, `sessionid`, `questionid`, `userid`, `answer`, `iscorrect`, `score`, `timecreated`, `responsetime` |
| `classengage_session_questions` | Many-to-many join table for session-question association | `id`, `sessionid`, `questionid`, `questionorder` |
| `classengage_clicker_devices` | Device-to-user mapping for clicker integration | `id`, `userid`, `clickerid`, `contextid`, `timecreated`, `lastused` |

**Relationships:**
- `classengage_sessions.classengageid` → `classengage.id`
- `classengage_questions.classengageid` → `classengage.id`
- `classengage_questions.slideid` → `classengage_slides.id` (nullable)
- `classengage_slides.classengageid` → `classengage.id`
- `classengage_responses.sessionid` → `classengage_sessions.id`
- `classengage_responses.questionid` → `classengage_questions.id`
- `classengage_session_questions.sessionid` → `classengage_sessions.id`
- `classengage_session_questions.questionid` → `classengage_questions.id`

For detailed schema documentation, see [Database Schema](#1.2).

**Sources:** [db/install.xml](), Diagram 1 "Data Layer" section

## User Roles and Capabilities

The plugin defines ten capabilities in `db/access.php`:

```mermaid
graph LR
    subgraph "Teacher Capabilities"
        Cap1["mod/classengage:addinstance(Add activity to course)"]
        Cap2["mod/classengage:uploadslides(Upload slide files)"]
        Cap3["mod/classengage:managequestions(CRUD operations on questions)"]
        Cap4["mod/classengage:configurequiz(Create/configure sessions)"]
        Cap5["mod/classengage:startquiz(Start/stop sessions)"]
        Cap6["mod/classengage:viewanalytics(View analytics dashboard)"]
        Cap7["mod/classengage:grade(Manual grade override)"]
    end
    
    subgraph "Student Capabilities"
        Cap8["mod/classengage:view(View activity page)"]
        Cap9["mod/classengage:takequiz(Submit answers)"]
    end
    
    subgraph "Service Account Capabilities"
        Cap10["mod/classengage:submitclicker(Submit via Web Services)"]
    end
    
    Teacher["editingteacher(default role)"] --> Cap1 & Cap2 & Cap3 & Cap4 & Cap5 & Cap6 & Cap7
    Teacher --> Cap8 & Cap9
    
    Student["student(default role)"] --> Cap8 & Cap9
    
    ClickerHub["clicker_hub(service user)"] --> Cap10
    ClickerHub --> Cap9
    ClickerHub --> Cap8
```

**Risk Flags:**
- `addinstance`: `RISK_XSS` (can add instances with HTML/JS in intro field)
- `managequestions`: `RISK_SPAM` (can create many questions)
- `submitclicker`: `RISK_PERSONAL` (submits on behalf of other users)

For detailed capability documentation and access control patterns, see [Capabilities & Access Control](#7.1).

**Sources:** [db/access.php](), [lang/en/classengage.php:34-44]()

## Data Flow: Question Lifecycle

The following diagram illustrates the complete lifecycle of a quiz question from creation to analytics:

```mermaid
stateDiagram-v2
    [*] --> SlideUpload: Teacher uploads slide
    SlideUpload --> SlideRecord: slide_processor creates record
    SlideRecord --> NLPCall: Auto-generate enabled
    SlideRecord --> ManualCreate: Manual question creation
    
    NLPCall --> PendingQuestions: NLP returns questions
    ManualCreate --> PendingQuestions: Teacher submits form
    
    PendingQuestions --> ApprovedQuestions: Teacher approves (questions.php)
    
    ApprovedQuestions --> SessionConfig: Teacher creates session
    SessionConfig --> SessionReady: session_manager.create_session()
    
    SessionReady --> SessionActive: Teacher starts (controlpanel.php)
    
    SessionActive --> WebSubmission: Student submits via ajax.php
    SessionActive --> ClickerSubmission: Hub submits via external.php
    
    WebSubmission --> ResponseRecord: Record in classengage_responses
    ClickerSubmission --> ResponseRecord
    
    ResponseRecord --> GradeUpdate: update_user_grade()
    ResponseRecord --> CacheInvalidate: Invalidate response_stats cache
    
    GradeUpdate --> NextQuestion: More questions?
    CacheInvalidate --> NextQuestion
    
    NextQuestion --> SessionActive: Yes
    NextQuestion --> SessionComplete: No
    
    SessionComplete --> AnalyticsProcess: analytics_engine.calculate()
    AnalyticsProcess --> Dashboard: analytics_renderer.render()
    AnalyticsProcess --> Export: export_manager.generate()
    
    Dashboard --> [*]
    Export --> [*]
```

**Key State Transitions:**
- Slides: `uploaded` → `processed` (after successful NLP call or manual question creation)
- Questions: `pending` → `approved` (after teacher review in `questions.php`)
- Sessions: `ready` → `active` → `completed` (managed by `session_manager`)

**Sources:** Diagram 2, [slides.php](), [questions.php](), [sessions.php](), [controlpanel.php]()

## Integration with Moodle Core

The plugin integrates with seven Moodle core subsystems:

| Subsystem | Integration Point | Usage |
|-----------|-------------------|-------|
| **Authentication & Authorization** | `require_login()`, `require_capability()` | All page entry points verify user access |
| **Database Abstraction** | Global `$DB` object | All CRUD operations via `$DB->insert_record()`, `$DB->get_record()`, etc. |
| **File Storage API** | `file_storage::get_area_files()` | Slide files stored in `mod_classengage` filearea |
| **Event System** | `\core\event\base` subclasses | Six event types: `slide_uploaded`, `slide_deleted`, `questions_generated`, `session_started`, `session_stopped`, `question_answered` |
| **Gradebook** | `grade_update()`, `classengage_grade_item_update()` | Automatic grade sync after each response submission |
| **Web Services** | `external_api` class | REST protocol endpoints: `submit_clicker_response`, `submit_bulk_responses` |
| **Cache API** | `cache::make()` with `response_stats` definition | 2-second TTL application cache with static acceleration |

**Configuration Dependencies:**
- `nlpendpoint`: URL for NLP question generation service
- `nlpapikey`: Optional API key for NLP authentication
- `autogeneratequestions`: Boolean flag to enable automatic question generation on slide upload
- `enablerealtime`: Boolean flag to enable AJAX polling (default: true)
- `pollinginterval`: Milliseconds between AJAX polls (default: 1000ms)

For detailed integration documentation, see [Moodle Integration](#7).

**Sources:** [README.md:42-70](), [lang/en/classengage.php:171-186](), Diagram 4

## External Dependencies

### NLP Service Integration

The plugin optionally integrates with an external NLP service for automatic question generation. The integration is unidirectional (Moodle → NLP service):

- **Configuration:** `nlpendpoint` setting (required), `nlpapikey` setting (optional)
- **Request:** HTTP POST with slide text extracted by `slide_processor`
- **Response:** JSON array of question objects with fields: `questiontext`, `optiona`, `optionb`, `optionc`, `optiond`, `correctanswer`, `difficulty`
- **Status Flow:** Slides marked as `uploaded` status, processing triggers NLP call, successful response creates questions with `pending` status

**Sources:** [README.md:14-16](), [lang/en/classengage.php:171-176]()

### Physical Clicker Integration

Physical clicker devices integrate via Moodle's Web Services REST API:

```mermaid
sequenceDiagram
    participant CD as Clicker Device
    participant CH as Clicker Hub Software
    participant WS as Moodle Web Services
    participant API as external.php
    participant DB as Database

    CD->>CH: Student presses button A/B/C/D
    CH->>CH: Aggregate responses (batch)
    CH->>WS: Authenticate with token
    WS->>API: Route to submit_bulk_responses
    API->>DB: Insert classengage_responses records
    API->>DB: Query classengage_clicker_devices for userid mapping
    DB-->>API: Return userid for clickerid
    API->>DB: Update lastused timestamp
    API-->>CH: Return success/failure JSON
```

**Configuration Requirements:**
1. Enable Web Services in Moodle admin
2. Enable REST protocol
3. Create service user (e.g., `clicker_hub`)
4. Define "Clicker Hub Service" role with capabilities: `submitclicker`, `takequiz`, `view`, `webservice/rest:use`
5. Generate token for service user
6. Configure token in clicker hub software

**Device Registration:** Students register their clicker IDs via the activity interface, creating records in `classengage_clicker_devices` table with columns: `userid`, `clickerid`, `contextid`, `timecreated`, `lastused`

For detailed clicker integration documentation, see [Clicker Integration](#5).

**Sources:** [README.md:44-84](), [lang/en/classengage.php:263-273](), [CLICKER_API_DOCUMENTATION.md]()

## Performance Characteristics

**Caching Strategy:**
- **Cache Definition:** `response_stats` application cache defined in `db/caches.php`
- **TTL:** 2 seconds with static acceleration (within-request caching)
- **Cache Keys:** Approximately 15 key patterns including `current_question_{sessionid}`, `session_summary_{sessionid}`, `question_breakdown_{sessionid}`, `student_perf_{sessionid}_{userid}`, etc.
- **Invalidation:** Write-through pattern - all cache keys invalidated on response submission or session state change

**Concurrent Access:**
- **AJAX Polling:** Default 1-second interval for student clients checking current question state
- **Bulk Submissions:** Physical clicker hubs submit batched responses via single Web Services call
- **Database Load:** Cache reduces database queries during active sessions by ~70-90% (queries only on cache miss or invalidation)

**Load Testing:**
- Script location: `tests/load_test_api.php`
- Simulates concurrent users with configurable parameters: `--users`, `--sessionid`, `--courseid`, `--cleanup`

For detailed caching documentation, see [Caching Strategy](#7.3).

**Sources:** Diagram 5, [README.md:86-101](), [db/caches.php]()

## File Structure Overview

```
mod/classengage/
├── view.php                      # Main activity view (router for tabs)
├── slides.php                    # Slide management interface
├── questions.php                 # Question management interface
├── sessions.php                  # Session management interface
├── controlpanel.php              # Live session control panel
├── analytics.php                 # Analytics dashboard
├── ajax.php                      # AJAX request handler (3 actions)
├── export.php                    # Data export handler
├── lib.php                       # Standard Moodle API functions
├── classes/
│   ├── session_manager.php       # Session lifecycle management
│   ├── slide_processor.php       # Slide upload and NLP integration
│   ├── analytics_engine.php      # 20+ analytics metric methods
│   ├── analytics_renderer.php    # HTML generation for analytics UI
│   ├── chart_data_transformer.php # Convert metrics to Chart.js format
│   ├── export_manager.php        # Generate CSV/Excel reports
│   └── external.php              # Web Services API definitions
├── db/
│   ├── install.xml               # Database schema (7 tables)
│   ├── access.php                # Capability definitions (10 caps)
│   ├── services.php              # Web Services service definition
│   ├── upgrade.php               # Database upgrade scripts
│   └── caches.php                # Cache definitions (response_stats)
├── amd/src/
│   ├── slides_manager.js         # Slide management UI interactions
│   └── analytics_charts.js       # Chart.js visualization initialization
├── lang/en/
│   └── classengage.php           # English language strings (500+ strings)
└── tests/
    └── load_test_api.php         # Load testing script
```

**Sources:** Repository structure

## Next Steps

- For detailed architecture including layer interactions and component responsibilities, see [System Architecture](#1.1)
- For complete database schema with relationships, indexes, and constraints, see [Database Schema](#1.2)  
- For user workflow diagrams and interaction patterns, see [User Workflows](#1.3)
- For content management subsystem details, see [Content Management](#2)
- For live quiz system documentation, see [Live Quiz System](#3)
- For analytics subsystem details, see [Analytics & Reporting](#4)
- For clicker integration setup and API documentation, see [Clicker Integration](#5)