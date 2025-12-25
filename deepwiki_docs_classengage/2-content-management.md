# Content Management


Relevant source files

The following files were used as context for generating this wiki page:

- [README.md](README.md)
- [slides.php](slides.php)





## Purpose and Scope

This document covers the **Content Management** subsystem of the ClassEngage plugin, which handles the creation and organization of educational content from initial upload through question readiness. This includes slide file uploads, file processing and storage, AI-powered question generation, and manual question curation.

Content Management comprises three distinct phases:
- **Slide Upload & Processing** ([2.1](#2.1)): File upload interface, validation, and storage
- **AI Question Generation** ([2.2](#2.2)): NLP service integration for automated question creation
- **Question Management** ([2.3](#2.3)): Review, editing, and approval workflows

For information about using questions in live sessions, see Session Management ([3](#3)). For analytics on content performance, see Analytics & Reporting ([4](#4)).

## System Overview

The Content Management system follows a multi-stage pipeline that transforms instructor-provided slides into quiz-ready questions. The system supports both automated question generation via an external NLP service and manual question creation by instructors.

```mermaid
flowchart TB
    subgraph "Entry Points"
        SlidesUI["slides.phpUpload Interface"]
        QuestionsUI["questions.phpManagement Interface"]
    end
    
    subgraph "Processing Layer"
        UploadForm["upload_slides_formForm Validation"]
        SlideProc["slide_processorFile Handling"]
        NLPGen["nlp_generatorAI Question Creation"]
    end
    
    subgraph "Storage Layer"
        MoodleFiles["Moodle File Storage APIfilearea: slides"]
        DB_Slides[("classengage_slidesTable")]
        DB_Questions[("classengage_questionsTable")]
    end
    
    subgraph "External"
        NLPService["NLP ServiceHTTP Endpoint"]
    end
    
    SlidesUI -->|"render"| UploadForm
    UploadForm -->|"get_data()"| SlideProc
    SlideProc -->|"process_upload()"| MoodleFiles
    SlideProc -->|"insert record"| DB_Slides
    
    SlidesUI -->|"action=generate"| NLPGen
    NLPGen -->|"HTTP POST"| NLPService
    NLPService -->|"JSON questions"| NLPGen
    NLPGen -->|"insert records"| DB_Questions
    
    QuestionsUI -->|"CRUD operations"| DB_Questions
    DB_Questions -->|"foreign key"| DB_Slides
    
    DB_Slides -->|"file reference"| MoodleFiles
```

**Diagram: Content Management Architecture and Component Relationships**

The architecture separates concerns into three layers: user-facing interfaces (`slides.php`, `questions.php`), processing logic (`slide_processor`, `nlp_generator`, `upload_slides_form`), and persistent storage (Moodle file API and database tables). The NLP service operates as an external dependency, invoked on-demand during the generation phase.

Sources: [README.md:14-29](), [slides.php:1-329]()

## Content Pipeline Workflow

The following diagram details the complete lifecycle of content from upload to quiz-ready status, including all status transitions and database operations.

```mermaid
stateDiagram-v2
    [*] --> Uploading: "Instructor submits file"
    
    Uploading --> Validating: "upload_slides_form validation"
    Validating --> UploadError: "Invalid type/size"
    Validating --> Storing: "Validation passes"
    
    Storing --> SlideStored: "slide_processor->process_upload()"
    SlideStored --> StatusUploaded: "DB INSERT status='uploaded'"
    
    StatusUploaded --> NLPTriggered: "action=generate clicked"
    StatusUploaded --> ManualCreation: "Instructor creates manually"
    
    NLPTriggered --> NLPProcessing: "nlp_generator->generate_questions_from_file()"
    NLPProcessing --> NLPError: "NLP service fails"
    NLPProcessing --> QuestionsPending: "Questions inserted status='pending'"
    
    ManualCreation --> QuestionsPending: "Direct INSERT status='pending'"
    
    QuestionsPending --> ReviewInterface: "questions.php loaded"
    ReviewInterface --> QuestionsApproved: "action=approve status='approved'"
    ReviewInterface --> QuestionsEdited: "action=edit"
    QuestionsEdited --> QuestionsPending: "Update saved"
    
    QuestionsApproved --> SessionReady: "Available for session creation"
    SessionReady --> [*]
    
    NLPError --> StatusUploaded: "Can retry generation"
    UploadError --> [*]
    
    note right of StatusUploaded
        classengage_slides
        status='uploaded'
        file stored in Moodle
    end note
    
    note right of QuestionsPending
        classengage_questions
        status='pending'
        requires approval
    end note
    
    note right of QuestionsApproved
        classengage_questions
        status='approved'
        ready for sessions
    end note
```

**Diagram: Content Lifecycle State Machine with Database Status Values**

This state machine shows how content progresses through distinct phases, with each state corresponding to database status values. The dual-path architecture (NLP vs. manual) converges at the `pending` status, after which both paths follow the same approval workflow. Error states allow retry operations without data loss.

Sources: [slides.php:48-147](), Diagram 2 from high-level architecture

## Database Schema

The Content Management system uses two primary tables to track slides and questions, with a foreign key relationship establishing content ownership.

| Table | Purpose | Key Fields |
|-------|---------|------------|
| `classengage_slides` | Tracks uploaded slide files | `id`, `classengageid`, `title`, `filename`, `status`, `timecreated` |
| `classengage_questions` | Stores quiz questions | `id`, `classengageid`, `slideid` (FK), `questiontext`, `options` (JSON), `correctanswer`, `source`, `status` |

```mermaid
erDiagram
    classengage ||--o{ classengage_slides : "contains"
    classengage ||--o{ classengage_questions : "contains"
    classengage_slides ||--o{ classengage_questions : "generates"
    
    classengage {
        int id PK
        int course FK
        string name
        text intro
    }
    
    classengage_slides {
        int id PK
        int classengageid FK
        string title
        string filename
        string status
        int timecreated
        int timemodified
        int userid
    }
    
    classengage_questions {
        int id PK
        int classengageid FK
        int slideid FK "nullable"
        text questiontext
        text options "JSON array"
        int correctanswer
        string source "nlp or manual"
        string status "pending or approved"
        int timecreated
        int timemodified
    }
```

**Diagram: Content Management Database Schema**

The schema enforces referential integrity through foreign keys. The `slideid` field in `classengage_questions` is nullable to support manually-created questions not associated with specific slides. The `options` field stores JSON-encoded multiple choice options. The `status` field controls visibility in session creation interfaces.

Sources: [slides.php:57-77](), Database Schema section from architecture overview

## Slide Upload Interface

The `slides.php` page provides the primary interface for slide management, implementing upload, bulk operations, and NLP generation triggers.

### File Upload Form

The upload process is handled by the `upload_slides_form` class, which extends Moodle's `moodleform`:

```mermaid
sequenceDiagram
    participant Instructor
    participant slides.php
    participant upload_slides_form
    participant slide_processor
    participant MoodleFS as "Moodle File Storage"
    participant DB as "Database"
    
    Instructor->>slides.php: "POST form data"
    slides.php->>upload_slides_form: "get_data()"
    upload_slides_form->>upload_slides_form: "validate file type"
    upload_slides_form->>upload_slides_form: "validate file size"
    
    alt validation passes
        upload_slides_form-->>slides.php: "return data object"
        slides.php->>slide_processor: "new slide_processor(context)"
        slides.php->>slide_processor: "process_upload(data, classengageid, userid)"
        slide_processor->>MoodleFS: "save uploaded file to filearea 'slides'"
        slide_processor->>DB: "INSERT classengage_slides record"
        DB-->>slide_processor: "return slide id"
        slide_processor-->>slides.php: "return slide id"
        slides.php->>slides.php: "trigger slide_uploaded event"
        slides.php->>Instructor: "redirect with success message"
    else validation fails
        upload_slides_form-->>Instructor: "display error message"
    end
```

**Diagram: Slide Upload Processing Sequence**

The form validation enforces file type restrictions (PDF, PPT, PPTX) and size limits before passing data to the `slide_processor`. The processor handles both file system operations and database record creation in a single method call.

Sources: [slides.php:149-173](), [slides.php:27]()

### Bulk Operations

The interface supports bulk deletion of slides via checkbox selection:

```mermaid
flowchart LR
    UI["Grid UI with Checkboxes"] -->|"select multiple"| SelectAll["JavaScript: select-all-slides"]
    SelectAll -->|"update state"| BulkBtn["Bulk Delete Buttoninitially disabled"]
    
    UI -->|"check individual"| CheckHandler["JavaScript: change handler"]
    CheckHandler -->|"updateBulkButton()"| BulkBtn
    
    BulkBtn -->|"submit form"| ConfirmDialog["JavaScript: confirm()"]
    ConfirmDialog -->|"OK"| BulkAction["POST bulkaction=delete"]
    
    BulkAction -->|"foreach selected"| DeleteLoop["Delete file + questions + record"]
    DeleteLoop -->|"trigger events"| EventBus["slide_deleted events"]
    EventBus --> Redirect["Redirect with count"]
```

**Diagram: Bulk Deletion Workflow with JavaScript Interaction**

The bulk operations feature uses client-side JavaScript to enable/disable the delete button based on checkbox state [slides.php:289-321](). Server-side processing loops through selected slide IDs, deletes associated files from the Moodle file storage, cascades deletion to related questions, and removes database records [slides.php:48-83]().

Sources: [slides.php:48-83](), [slides.php:192-286](), [slides.php:289-321]()

## Question Generation

### NLP Generation Trigger

Slide records can trigger AI question generation via the "Generate Questions" action:

```mermaid
sequenceDiagram
    participant Instructor
    participant slides.php
    participant nlp_generator
    participant MoodleFS as "File Storage"
    participant NLPService as "NLP Service(External)"
    participant DB as "Database"
    
    Instructor->>slides.php: "click Generate Questionsaction=generate&slideid=X"
    slides.php->>slides.php: "verify capability & sesskey"
    slides.php->>MoodleFS: "get_area_files(contextid, 'slides', slideid)"
    MoodleFS-->>slides.php: "return file object"
    
    slides.php->>nlp_generator: "new nlp_generator()"
    slides.php->>nlp_generator: "generate_questions_from_file(file, classengageid, slideid)"
    
    nlp_generator->>nlp_generator: "extract file content"
    nlp_generator->>NLPService: "HTTP POST /generateheaders: API-Keybody: file + config"
    
    alt NLP success
        NLPService-->>nlp_generator: "JSON response with questions array"
        nlp_generator->>DB: "INSERT multiple classengage_questionssource='nlp', status='pending'"
        DB-->>nlp_generator: "return question IDs"
        nlp_generator-->>slides.php: "return questions array"
        slides.php->>slides.php: "trigger questions_generated event"
        slides.php->>Instructor: "redirect: X questions generated"
    else NLP failure
        NLPService-->>nlp_generator: "HTTP error / timeout"
        nlp_generator-->>slides.php: "throw Exception"
        slides.php->>Instructor: "redirect: NLP service failed"
    end
```

**Diagram: NLP Question Generation Sequence with External Service Call**

The generation process retrieves the stored file from Moodle's file storage [slides.php:117-124](), sends it to the configured NLP endpoint, and processes the JSON response into database records. Questions are created with `source='nlp'` and `status='pending'` to distinguish them from manually-created questions and require explicit approval.

Sources: [slides.php:110-147](), [README.md:14-16]()

### Configuration Requirements

NLP question generation requires three configuration settings:

| Setting | Purpose | Location |
|---------|---------|----------|
| `nlpendpoint` | URL of NLP service API endpoint | Site administration settings |
| `nlpapikey` | Authentication key for NLP service | Site administration settings |
| `autogeneratequestions` | Enable/disable automatic generation on upload | Activity settings |

When `autogeneratequestions` is enabled, the system automatically triggers generation immediately after slide upload completes. When disabled, instructors must manually trigger generation via the "Generate Questions" button on each slide card.

Sources: [README.md:41](), Diagram 4 from high-level architecture

## User Interface Components

### Slide Grid Display

The `slides.php` interface renders uploaded slides in a responsive grid layout with animated card components:

```mermaid
graph TB
    subgraph "slides.php Rendering"
        Header["Page Header"]
        Tabs["Tab Navigationclassengage_render_tabs()"]
        UploadSection["Upload Form Section"]
        ListSection["Uploaded Slides List Section"]
    end
    
    subgraph "Grid Layout (Bootstrap)"
        BulkToolbar["Bulk Actions Toolbarselect-all + delete button"]
        Form["HTML form#slides-bulk-form"]
        Row["div.row"]
    end
    
    subgraph "Slide Card (repeated)"
        CardHeader["Card Headercheckbox + title"]
        CardBody["Card Bodyfile icon + metadata + status badge"]
        CardFooter["Card FooterGenerate + Delete buttons"]
    end
    
    ListSection --> BulkToolbar
    ListSection --> Form
    Form --> Row
    Row -->|"col-md-6 col-lg-4"| CardHeader
    CardHeader --> CardBody
    CardBody --> CardFooter
    
    CardFooter -->|"Generate link"| GenURL["slides.php?action=generate&slideid=X"]
    CardFooter -->|"Delete link"| DelURL["slides.php?action=delete&slideid=X"]
```

**Diagram: Slides Interface HTML Structure and Action Links**

Each slide card displays file metadata including filename, upload timestamp, and status badge with contextual coloring (info for `uploaded`, success for `completed`, danger for `error`) [slides.php:252-268](). The card footer provides two primary actions: generating questions via NLP and deleting the slide [slides.php:274-279]().

Sources: [slides.php:175-327](), [slides.php:215-286]()

### Status Badge System

Slide status values map to Bootstrap badge classes for visual feedback:

| Status Value | Display String | Badge Class | Description |
|--------------|----------------|-------------|-------------|
| `uploaded` | "Uploaded" | `badge-info` | File stored, no questions yet |
| `completed` | "Completed" | `badge-success` | Questions generated and approved |
| `error` | "Error" | `badge-danger` | Processing or NLP failure |

The status field in `classengage_slides` tracks the slide's position in the content pipeline. Status updates occur when generation completes or errors are detected during NLP processing.

Sources: [slides.php:252-268]()

## File Storage Integration

The system leverages Moodle's file storage API to manage slide files outside the database:

### File Storage Parameters

| Parameter | Value | Purpose |
|-----------|-------|---------|
| **Component** | `mod_classengage` | Plugin identifier |
| **Filearea** | `slides` | Logical grouping of slide files |
| **Contextid** | Module context ID | Access control boundary |
| **Itemid** | Slide record ID | Links file to database record |

The `slide_processor` class handles file storage operations, ensuring files are stored with correct metadata and retrievable via the slide ID [slides.php:155-158](). Files are automatically cleaned up when slides are deleted [slides.php:59](), [slides.php:91]().

### File Deletion Cascade

When a slide is deleted, the system performs cascading cleanup:

```mermaid
flowchart TD
    DeleteAction["DELETE Action Triggered"] --> VerifyOwnership["Verify slide.classengageidmatches current activity"]
    VerifyOwnership -->|"verified"| GetFS["get_file_storage()"]
    GetFS --> DeleteFiles["delete_area_files()contextid, component, filearea, itemid"]
    DeleteFiles --> DeleteQuestions["DELETE FROM classengage_questionsWHERE slideid = X"]
    DeleteQuestions --> DeleteSlide["DELETE FROM classengage_slidesWHERE id = X"]
    DeleteSlide --> TriggerEvent["Trigger slide_deleted event"]
    TriggerEvent --> Redirect["Redirect with confirmation"]
```

**Diagram: Slide Deletion Cascade Operation Flow**

The deletion process ensures data integrity by removing files, dependent questions, and the slide record in that order [slides.php:86-107](). The event system logs the deletion for audit trails and potential observer integrations.

Sources: [slides.php:86-107](), [slides.php:48-83]()

## Capability Requirements

Content management operations require specific capabilities:

| Operation | Required Capability | Risk Level |
|-----------|-------------------|------------|
| Upload slides | `mod/classengage:uploadslides` | RISK_SPAM |
| Generate questions (NLP) | `mod/classengage:uploadslides` | RISK_SPAM |
| Delete slides | `mod/classengage:uploadslides` | RISK_SPAM |
| Manage questions | `mod/classengage:managequestions` | RISK_SPAM |

The `uploadslides` capability controls both file upload and NLP generation triggers [slides.php:40](). The separation between upload and question management capabilities allows for role-based workflows where different users handle content uploads versus question curation.

Sources: [slides.php:40](), Capabilities section from architecture overview

## Event System Integration

Content management operations trigger events into Moodle's event bus:

### Published Events

```mermaid
graph LR
    subgraph "Triggering Operations"
        Upload["Upload Complete"]
        Delete["Slide Deleted"]
        Generate["Questions Generated"]
    end
    
    subgraph "Event Classes"
        UploadEvent["slide_uploaded"]
        DeleteEvent["slide_deleted"]
        GenEvent["questions_generated"]
    end
    
    subgraph "Event Data"
        Context["context: module context"]
        ObjectID["objectid: slide/question ID"]
        OtherData["other: classengageid, count"]
    end
    
    Upload --> UploadEvent
    Delete --> DeleteEvent
    Generate --> GenEvent
    
    UploadEvent --> Context
    UploadEvent --> ObjectID
    UploadEvent --> OtherData
    
    DeleteEvent --> Context
    DeleteEvent --> ObjectID
    DeleteEvent --> OtherData
    
    GenEvent --> Context
    GenEvent --> ObjectID
    GenEvent --> OtherData
```

**Diagram: Content Management Event Publishing with Data Payloads**

Events are triggered after successful operations but before redirects to prevent session mutation issues [slides.php:161-167](), [slides.php:131-142](). Each event includes the module context for access control, the object ID for the affected record, and additional metadata in the `other` array (e.g., question count for generation events).

Sources: [slides.php:161-167](), [slides.php:68-73](), [slides.php:100-105](), [slides.php:131-136]()

---

**Summary**: The Content Management subsystem provides a complete pipeline for transforming instructor slides into quiz-ready questions. The architecture separates UI concerns (`slides.php`, `questions.php`) from business logic (`slide_processor`, `nlp_generator`) and storage (Moodle file API, database tables). The dual-path question creation system (NLP and manual) converges at a pending approval state, ensuring quality control regardless of creation method. Integration with Moodle's file storage, capability system, and event bus ensures the subsystem follows platform conventions and supports extensibility through event observers.