# Moodle Integration


Relevant source files

The following files were used as context for generating this wiki page:

- [README.md](README.md)
- [db/access.php](db/access.php)
- [db/upgrade.php](db/upgrade.php)





**Purpose & Scope**: This document provides an overview of how the mod_classengage plugin integrates with Moodle's core platform systems. It covers the high-level integration architecture, explaining how the plugin leverages Moodle's authentication, database, file storage, event bus, gradebook, web services, caching, and localization subsystems.

For detailed information on specific integration aspects:
- Capabilities and role-based access control: see [Capabilities & Access Control](#7.1)
- Event system integration and observability: see [Event System](#7.2)
- Performance optimization through caching: see [Caching Strategy](#7.3)
- GDPR compliance and privacy metadata: see [Privacy & GDPR Compliance](#7.4)

---

## Core Integration Architecture

The mod_classengage plugin integrates with seven primary Moodle core subsystems. Each integration point follows Moodle's established patterns and APIs to ensure compatibility, maintainability, and upgrade safety.

### Integration Points Overview

```mermaid
graph TB
    Plugin["mod_classengage Plugin"]
    
    subgraph "Moodle Core Subsystems"
        Auth["Authentication & Authorizationrequire_login()require_capability()has_capability()"]
        DB["Database Abstraction Layer$DB->get_record()$DB->insert_record()$DB->update_record()"]
        Files["File Storage APIfile_save_draft_area_files()$fs->get_file()stored_file"]
        Events["Event System\\core\\event\\baseevent::trigger()"]
        Grade["Gradebook APIgrade_update()grade_item"]
        WS["Web Services Frameworkexternal_apiexternal_function_parameters"]
        Cache["Cache APIcache::make()cache_definition"]
    end
    
    Plugin -->|"Session checks"| Auth
    Plugin -->|"CRUD operations"| DB
    Plugin -->|"Store slides"| Files
    Plugin -->|"Publish events"| Events
    Plugin -->|"Sync scores"| Grade
    Plugin -->|"Clicker API"| WS
    Plugin -->|"response_stats cache"| Cache
    
    Auth -->|"Context checks"| ContextMod["CONTEXT_MODULECONTEXT_COURSE"]
    
    DB -->|"Schema definitions"| DBTables["db/install.xmldb/upgrade.php"]
    
    Files -->|"File areas"| FileAreas["slide_filescomponent: mod_classengage"]
    
    Events -->|"Event classes"| EventClasses["classes/event/slide_uploadedclasses/event/session_startedclasses/event/question_answered"]
    
    Grade -->|"Grade items"| GradeItems["lib.php:classengage_grade_item_update()lib.php:classengage_update_grades()"]
    
    WS -->|"Service definitions"| WSServices["db/services.phpclasses/external/submit_clicker_responseclasses/external/submit_bulk_responses"]
    
    Cache -->|"Cache definitions"| CacheDefs["db/caches.phpTTL: 2 secondsmode: CACHE_MODE_APPLICATION"]
```

**Sources**: High-level system diagrams (Diagram 4: Integration Architecture and External Dependencies)

---

## Database Integration

The plugin uses Moodle's Database Abstraction Layer (`$DB` global) for all database operations. This ensures compatibility across MySQL, PostgreSQL, MariaDB, MSSQL, and Oracle database backends.

### Database Schema Management

| Component | File Path | Purpose |
|-----------|-----------|---------|
| Initial schema | `db/install.xml` | Defines seven tables: `classengage`, `classengage_sessions`, `classengage_questions`, `classengage_slides`, `classengage_responses`, `classengage_session_questions`, `classengage_clicker_devices` |
| Schema upgrades | `db/upgrade.php` | Handles incremental schema changes between versions |
| Upgrade function | `xmldb_classengage_upgrade()` | Executes upgrade steps based on `$oldversion` |

### Example Upgrade Pattern

The [db/upgrade.php:39-67]() demonstrates the standard upgrade pattern. When upgrading to version 2025110301, the system creates the `classengage_clicker_devices` table if it doesn't exist:

```mermaid
flowchart LR
    CheckVersion{"$oldversion get_manager()$table = new xmldb_table()$table->add_field(...)$table->add_key(...)$table->add_index(...)"]
    TableExists{"$dbman->table_exists($table)?"}
    CreateCmd["$dbman->create_table($table)"]
    Savepoint["upgrade_mod_savepoint(true, 2025110301, 'classengage')"]
    
    CheckVersion -->|"Yes"| CreateTable
    CheckVersion -->|"No"| End["Skip upgrade step"]
    CreateTable --> TableExists
    TableExists -->|"No"| CreateCmd
    TableExists -->|"Yes"| Savepoint
    CreateCmd --> Savepoint
    Savepoint --> End
```

**Sources**: [db/upgrade.php:33-70]()

### Database Operations Pattern

All database operations follow Moodle's prepared statement pattern to prevent SQL injection:

| Operation | Method | Example Usage |
|-----------|--------|---------------|
| Insert | `$DB->insert_record()` | Insert new response records |
| Update | `$DB->update_record()` | Update session status |
| Select One | `$DB->get_record()` | Fetch single question |
| Select Many | `$DB->get_records()` | Fetch all session questions |
| Delete | `$DB->delete_records()` | Remove slide records |
| Count | `$DB->count_records()` | Count responses |

**Sources**: High-level system diagrams (Data Layer components)

---

## File Storage Integration

The plugin uses Moodle's File Storage API for managing uploaded slide files (PDF, PPT, PPTX). This system stores files in a content-addressable storage system with metadata tracking.

### File Area Configuration

```mermaid
graph LR
    UploadForm["upload_slides_formfilemanager elementdraft itemid"]
    SaveDraft["file_save_draft_area_files()component: mod_classengagefilearea: slide_filescontext: CONTEXT_MODULE"]
    FileStorage["$fs = get_file_storage()stored_file objects"]
    MoodleData["moodledata/filedir/Content-addressed storage"]
    DBMetadata["files tablecomponent, filearea,contextid, itemid"]
    
    UploadForm -->|"User uploads"| SaveDraft
    SaveDraft --> FileStorage
    FileStorage --> MoodleData
    FileStorage --> DBMetadata
```

The file area is defined with:
- **Component**: `mod_classengage`
- **File Area**: `slide_files`
- **Context Level**: `CONTEXT_MODULE` (tied to activity instance)
- **Item ID**: References `classengage_slides.id`

**Sources**: High-level system diagrams (Content Management Layer), [README.md:15]() (PDF, PPT, PPTX support)

---

## Web Services Integration

The plugin exposes REST API endpoints for clicker hub integration via Moodle's Web Services framework. This allows external hardware devices to submit responses on behalf of students.

### Web Services Architecture

```mermaid
graph TB
    subgraph "External Clicker Hub"
        Hub["Clicker Hub SoftwareCollects button presses"]
        Auth["AuthenticationService user tokenRole: Clicker Hub Service"]
    end
    
    subgraph "Moodle Web Services Layer"
        REST["REST Protocol/webservice/rest/server.php"]
        Router["Web Service Routerwsfunction parameter"]
    end
    
    subgraph "mod_classengage External Functions"
        API1["mod_classengage_submit_clicker_responseclasses/external/submit_clicker_response.php"]
        API2["mod_classengage_submit_bulk_responsesclasses/external/submit_bulk_responses.php"]
    end
    
    subgraph "Capability Enforcement"
        Caps["Required capabilities:mod/classengage:submitclickermod/classengage:takequizmod/classengage:viewwebservice/rest:use"]
    end
    
    subgraph "Data Processing"
        Validate["Validate session statusValidate clicker registrationMap clickerid to userid"]
        Store["Store in classengage_responsesUpdate gradesInvalidate cache"]
    end
    
    Hub --> Auth
    Auth --> REST
    REST --> Router
    Router --> API1
    Router --> API2
    API1 --> Caps
    API2 --> Caps
    Caps --> Validate
    Validate --> Store
```

### Service Configuration Requirements

The Web Services integration requires the following configuration steps (detailed in [README.md:43-70]()):

1. **Enable REST protocol** in Site Administration
2. **Create service user** (e.g., `clicker_hub`)
3. **Define custom role** "Clicker Hub Service" with capabilities from [db/access.php:154-163]()
4. **Generate token** for the service user
5. **Register in external services** as "ClassEngage Clicker Service"

**Sources**: [README.md:43-70](), [db/access.php:154-163]()

---

## Gradebook Integration

The plugin automatically synchronizes student scores to Moodle's gradebook after each quiz response submission. This provides a unified view of student performance across all Moodle activities.

### Gradebook Sync Flow

```mermaid
sequenceDiagram
    participant Student
    participant AJAX as "ajax.php orWeb Services API"
    participant Response as "classengage_responsestable"
    participant Calc as "Score CalculationCheck correctness"
    participant Grade as "lib.php:classengage_update_grades()"
    participant GradeAPI as "Moodle Core:grade_update()"
    participant Gradebook as "grade_itemsgrade_grades tables"
    
    Student->>AJAX: Submit answer
    AJAX->>Response: INSERT response record
    AJAX->>Calc: Calculate score
    Calc->>Grade: update_user_grade($userid)
    Grade->>GradeAPI: grade_update($grades)
    GradeAPI->>Gradebook: Update grade_grades
    Gradebook-->>Student: View in gradebook
```

### Standard Grading Functions

The plugin implements Moodle's standard grading callback functions in `lib.php`:

| Function | Purpose | Trigger |
|----------|---------|---------|
| `classengage_grade_item_update()` | Creates/updates grade item definition | Activity create/update |
| `classengage_update_grades()` | Recalculates all user grades | Manual grade recalculation |
| `classengage_grade_item_delete()` | Removes grade item | Activity deletion |

**Sources**: High-level system diagrams (Gradebook integration flows), [README.md:84]()

---

## Capability-Based Access Control

All functionality in the plugin is protected by Moodle's capability system. The plugin defines ten capabilities in [db/access.php:27-165](), each with specific risk flags and default role assignments.

### Capability Enforcement Flow

```mermaid
flowchart TD
    UserAccess["User attempts accessto plugin functionality"]
    RequireLogin["require_login($course, $cm)"]
    GetContext["$context = context_module::instance($cm->id)"]
    CheckCap["require_capability('mod/classengage:action', $context)"]
    
    Allowed["Access grantedProceed with operation"]
    Denied["throw required_capability_exception()Error page displayed"]
    
    UserAccess --> RequireLogin
    RequireLogin --> GetContext
    GetContext --> CheckCap
    CheckCap -->|"has_capability() = true"| Allowed
    CheckCap -->|"has_capability() = false"| Denied
```

### Capability Categories

The ten capabilities are organized into functional categories:

| Category | Capabilities | Default Roles |
|----------|--------------|---------------|
| Activity Management | `addinstance` | editingteacher, manager |
| Content Management | `uploadslides`, `managequestions` | teacher, editingteacher, manager |
| Session Control | `configurequiz`, `startquiz` | teacher, editingteacher, manager |
| Participation | `takequiz` | student |
| Assessment | `grade`, `viewanalytics` | teacher, editingteacher, manager |
| Device Integration | `submitclicker` | teacher, editingteacher, manager |
| Basic Access | `view` | guest, student, teacher, editingteacher, manager |

**Risk flags** are applied to capabilities that could be misused:
- `RISK_XSS`: `addinstance`, `grade` (could introduce malicious content)
- `RISK_SPAM`: `uploadslides`, `managequestions`, `submitclicker` (could flood system)
- `RISK_DATALOSS`: `submitclicker` (could corrupt response data)

**Sources**: [db/access.php:27-165]()

---

## Standard Plugin Callbacks

The plugin implements Moodle's standard callback functions in `lib.php` for lifecycle management:

| Callback Function | Trigger | Purpose |
|-------------------|---------|---------|
| `classengage_add_instance()` | Activity creation | Create database record, initialize grade item |
| `classengage_update_instance()` | Activity update | Update settings, recalculate grades if needed |
| `classengage_delete_instance()` | Activity deletion | Remove all related data (sessions, questions, slides, responses), delete files, remove grade item |
| `classengage_supports()` | Feature query | Declares support for features like `FEATURE_GROUPS`, `FEATURE_GRADE_HAS_GRADE`, `FEATURE_BACKUP_MOODLE2` |

**Sources**: High-level system diagrams (Moodle Core Platform integration)

---

## Context Hierarchy

The plugin operates at two context levels:

```mermaid
graph TB
    System["CONTEXT_SYSTEM(Site-wide settings)"]
    Course["CONTEXT_COURSE(Course-level operations)"]
    Module["CONTEXT_MODULE(Activity instance operations)"]
    
    System -->|"addinstance capabilitychecked at this level"| Course
    Course -->|"Activity added to course"| Module
    
    Module -->|"Most capabilitieschecked here"| Operations["Slide uploadQuestion managementSession controlQuiz takingAnalytics viewing"]
    
    CourseOps["get_coursemodule_from_id($cm->id)returns context_module"]
    CourseOps --> Module
```

**Context-dependent behavior**:
- **CONTEXT_COURSE**: The `addinstance` capability is checked here when teachers add a new ClassEngage activity to their course
- **CONTEXT_MODULE**: All other capabilities (view, uploadslides, managequestions, etc.) are checked at this level, scoped to the specific activity instance
- **Clicker device registration**: Uses `contextid` field in `classengage_clicker_devices` table to scope device-to-user mappings to specific contexts

**Sources**: [db/access.php:35]() (CONTEXT_COURSE for addinstance), [db/access.php:48]() (CONTEXT_MODULE for other capabilities), [db/upgrade.php:48]() (contextid field)

---

## Summary

The mod_classengage plugin demonstrates deep integration with Moodle's core platform by:

1. **Using standard APIs** for all operations (database, files, gradebook, web services)
2. **Following established patterns** for schema upgrades, capability enforcement, and event publishing
3. **Leveraging platform services** rather than reimplementing functionality
4. **Maintaining compatibility** across multiple database backends and Moodle versions
5. **Implementing all standard callbacks** for proper lifecycle management

This integration strategy ensures the plugin behaves as a native Moodle activity module, benefiting from platform upgrades, security patches, and ecosystem tools (backup/restore, privacy compliance, etc.).

For implementation details on specific integration aspects, refer to the subsection pages linked at the beginning of this document.

**Sources**: All high-level system diagrams, [README.md:34-71](), [db/access.php:1-167](), [db/upgrade.php:1-72]()