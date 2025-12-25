# Clicker Integration


Relevant source files

The following files were used as context for generating this wiki page:

- [.gitignore](.gitignore)
- [README.md](README.md)
- [desktop.ini](desktop.ini)
- [docs/desktop.ini](docs/desktop.ini)





## Purpose and Scope

This document provides an overview of the physical clicker device integration system in mod_classengage. It covers the architecture that enables classroom response devices (clickers) to submit student answers alongside web-based participation, the hardware communication layer, and how device registrations map to Moodle users.

For detailed API endpoint specifications and authentication, see [Clicker API Overview](#5.1). For step-by-step Web Services configuration, see [Web Services Setup](#5.2). For device registration procedures and response submission protocols, see [Device Registration & Response Submission](#5.3).

## Overview

The clicker integration enables students to participate in live quiz sessions using physical hardware devices instead of web browsers. This dual-mode architecture supports hybrid classroom scenarios where some students use laptops/phones while others use dedicated clicker hardware, all submitting responses to the same quiz session simultaneously.

The system uses Moodle's Web Services framework to expose REST API endpoints that external clicker hub software can call. A hub acts as an intermediary: it collects button presses from multiple clicker devices, maps each device ID to a registered Moodle user, and submits responses on their behalf.

**Sources:** [README.md:30-33](), [README.md:43-71](), [README.md:80-84]()

## System Architecture

```mermaid
graph TB
    subgraph Classroom["Physical Classroom"]
        C1["Clicker DeviceStudent A(Device ID: CL001)"]
        C2["Clicker DeviceStudent B(Device ID: CL002)"]
        CN["Clicker DeviceStudent N(Device ID: CL00N)"]
    end
    
    subgraph HubSoftware["Clicker Hub Software"]
        HubMain["Hub Application"]
        Poller["Session Poller(GET current question)"]
        Collector["Response Collector(Button press events)"]
        Submitter["Bulk Submitter(POST responses)"]
    end
    
    subgraph MoodleWS["Moodle Web Services Layer"]
        WSAuth["REST ProtocolToken Authentication"]
        WSRouter["Web Service Routerwebservice/rest/server.php"]
    end
    
    subgraph PluginAPI["mod_classengage API"]
        APISubmit["mod_classengage_submit_clicker_response"]
        APIBulk["mod_classengage_submit_bulk_responses"]
        APIGet["Standard AJAX endpoints(ajax.php)"]
    end
    
    subgraph DataLayer["Data Layer"]
        DeviceTable[("classengage_clicker_devicesDevice-to-User Mapping")]
        ResponseTable[("classengage_responsesStudent Responses")]
        SessionTable[("classengage_sessionsActive Sessions")]
    end
    
    subgraph MoodleCore["Moodle Core"]
        Gradebook["Gradebook APIgrade_update()"]
    end
    
    C1 -->|"Button Press (A/B/C/D)"| Collector
    C2 -->|"Button Press (A/B/C/D)"| Collector
    CN -->|"Button Press (A/B/C/D)"| Collector
    
    HubMain --> Poller
    HubMain --> Collector
    HubMain --> Submitter
    
    Poller -->|"HTTP GET+Token"| WSAuth
    Submitter -->|"HTTP POST+Token+Batch"| WSAuth
    
    WSAuth --> WSRouter
    WSRouter --> APIGet
    WSRouter --> APISubmit
    WSRouter --> APIBulk
    
    APIGet --> SessionTable
    
    APISubmit --> DeviceTable
    APIBulk --> DeviceTable
    
    DeviceTable -->|"Map Device IDto User ID"| APISubmit
    DeviceTable -->|"Map Device IDto User ID"| APIBulk
    
    APISubmit --> ResponseTable
    APIBulk --> ResponseTable
    
    ResponseTable --> Gradebook
```

**Architecture Components:**

| Component | Location | Responsibility |
|-----------|----------|----------------|
| **Clicker Devices** | Student hardware | Physical button input (A/B/C/D) |
| **Hub Software** | Classroom computer | Aggregates responses, authenticates to Moodle |
| **Web Services Router** | `webservice/rest/server.php` | Authenticates requests, routes to plugin functions |
| **API Functions** | `db/services.php` | Defines `submit_clicker_response` and `submit_bulk_responses` |
| **Device Table** | `classengage_clicker_devices` | Maps clicker IDs to Moodle user IDs |
| **Response Table** | `classengage_responses` | Stores student answers and scores |

**Sources:** High-level system diagrams (Diagram 1, Diagram 4, Diagram 5), [README.md:43-71]()

## Participation Modes: Web vs Clicker

The plugin supports two distinct participation modes that can operate simultaneously in the same quiz session:

| Aspect | Web Participation | Clicker Participation |
|--------|-------------------|----------------------|
| **Client Interface** | Browser (laptop, tablet, phone) | Physical clicker device |
| **Communication** | Direct AJAX to `ajax.php` | Hub intermediary via Web Services API |
| **Authentication** | Moodle session cookie | Service user token |
| **Submission Pattern** | Individual, real-time | Batched by hub |
| **Response Flow** | Student → AJAX → Database | Student → Hub → API → Database |
| **Network Requirement** | Each device needs connectivity | Only hub needs connectivity |
| **User Identity** | Logged-in Moodle user | Device ID mapped to user |
| **Feedback Display** | Rendered in browser | Not displayed (hub handles) |

**Key Difference:** Web participation uses the student's authenticated Moodle session to submit answers directly. Clicker participation uses a dedicated service user that submits responses on behalf of students after looking up their user IDs from device registrations.

**Sources:** High-level system diagrams (Diagram 3, Diagram 5), [README.md:30-33]()

## Data Flow: Button Press to Gradebook

```mermaid
sequenceDiagram
    participant Student
    participant Clicker as "Clicker Device(ID: CL042)"
    participant Hub as "Hub Software"
    participant WS as "Web Services(REST)"
    participant API as "submit_bulk_responses"
    participant DeviceDB as "classengage_clicker_devices"
    participant ResponseDB as "classengage_responses"
    participant Grade as "Gradebook API"
    participant Cache as "response_statsCache"
    
    Student->>Clicker: Press Button B
    Clicker->>Hub: Transmit (CL042, B)
    
    Note over Hub: Collect responsesfrom multiple devices
    
    Hub->>Hub: Build batch array[{device: CL042, answer: B}, ...]
    
    Hub->>WS: POST /webservice/rest/server.phpwstoken=xyz&wsfunction=mod_classengage_submit_bulk_responses
    
    WS->>WS: Authenticate tokenVerify capabilities
    
    WS->>API: Call submit_bulk_responses(sessionid, responses[])
    
    loop For each response
        API->>DeviceDB: SELECT userid FROM classengage_clicker_devicesWHERE clickerid='CL042' AND contextid=X
        DeviceDB-->>API: userid=123
        
        API->>API: Validate session activeCheck answer correctness
        
        API->>ResponseDB: INSERT INTO classengage_responses(userid=123, sessionid, questionid, answer='B', iscorrect, score, timeresponded)
        
        API->>Grade: grade_update()(userid=123, itemname=session, rawgrade=score)
        
        API->>Cache: Invalidate keys:- session_summary_{sessionid}- question_breakdown_{sessionid}- student_perf_{sessionid}_{userid}
    end
    
    API-->>WS: Return {success: true, responses_processed: N}
    WS-->>Hub: HTTP 200 + JSON response
    Hub->>Hub: Log success
```

**Flow Steps:**

1. **Button Press:** Student presses a physical button (A, B, C, or D) on their clicker device
2. **RF Transmission:** Device transmits its unique ID and button choice to the hub via RF/IR
3. **Batching:** Hub collects responses from multiple devices before submitting
4. **Authentication:** Hub authenticates to Moodle using a pre-configured service user token
5. **Device Mapping:** API looks up each device ID in `classengage_clicker_devices` to find the associated Moodle user ID
6. **Validation:** System validates the session is active and calculates score based on correctness
7. **Response Storage:** Answer is recorded in `classengage_responses` with timestamp and score
8. **Grade Sync:** Gradebook is updated with the new score for this student
9. **Cache Invalidation:** Analytics cache keys are invalidated to reflect new data
10. **Confirmation:** Hub receives confirmation and logs the successful submission

**Sources:** High-level system diagrams (Diagram 5), [README.md:80-84]()

## Key Components

### Clicker Hub Software

The hub is **external software** (not part of this plugin) that interfaces with clicker hardware. It must:

- Communicate with clicker devices using manufacturer-specific protocols (RF, Bluetooth, etc.)
- Poll Moodle for the current active question via standard AJAX endpoints
- Authenticate using a service user token
- Map device IDs to Moodle user IDs using local configuration or API queries
- Submit responses in bulk using the `mod_classengage_submit_bulk_responses` endpoint
- Handle network failures and retry logic

**Sources:** [README.md:80-84]()

### Web Services API

The plugin exposes two external functions for clicker integration:

| Function | Purpose | Parameters | Returns |
|----------|---------|------------|---------|
| `mod_classengage_submit_clicker_response` | Submit single response | `sessionid`, `clickerid`, `answer`, `timeresponded` | `{success, message, responseid, score}` |
| `mod_classengage_submit_bulk_responses` | Submit batch of responses | `sessionid`, `responses[]` | `{success, responses_processed, errors[]}` |

Both functions require the `mod/classengage:submitclicker` capability and use the service user's authentication context.

**Sources:** [README.md:59-62]()

### Device Registration

The `classengage_clicker_devices` table maintains the mapping between physical device IDs and Moodle users:

| Field | Type | Purpose |
|-------|------|---------|
| `id` | INT | Primary key |
| `clickerid` | VARCHAR(50) | Unique device identifier (e.g., "CL042") |
| `userid` | INT | Moodle user ID |
| `contextid` | INT | Context for the mapping (typically course context) |
| `timecreated` | INT | Unix timestamp of registration |

**Key Constraint:** The pair `(clickerid, contextid)` must be unique, ensuring one device maps to one user per context.

**Sources:** High-level system diagram (Diagram 1), [README.md:43-71]()

## Integration with Live Quiz System

Clicker responses integrate seamlessly with web-based responses:

1. **Shared Session State:** Both web and clicker users participate in the same `classengage_sessions` record
2. **Unified Response Storage:** Both modes write to the same `classengage_responses` table
3. **Real-time Analytics:** The analytics engine aggregates responses from both sources without distinction
4. **Control Panel Visibility:** Teachers see combined participation metrics in the control panel
5. **Gradebook Updates:** Both modes trigger identical grade calculations via `grade_update()`

The system treats clicker responses identically to web responses after device ID resolution. The only difference is the authentication mechanism and submission pathway.

**Sources:** High-level system diagrams (Diagram 1, Diagram 5)

## Security and Access Control

### Service User Approach

The system uses a dedicated **service user** (e.g., `clicker_hub`) rather than individual student authentication:

- **Why:** Physical clickers have no authentication mechanism; the hub submits on behalf of all students
- **Risk Mitigation:** The `mod/classengage:submitclicker` capability is restricted to this service user
- **User Identity:** Device-to-user mapping in the database ensures responses are attributed correctly
- **Audit Trail:** The `timeresponded` field preserves when the button was actually pressed, separate from submission time

### Required Capabilities

The service user role must have:

| Capability | Purpose |
|-----------|---------|
| `mod/classengage:submitclicker` | Permission to submit responses on behalf of others |
| `mod/classengage:takequiz` | Permission to participate in quiz sessions |
| `mod/classengage:view` | Permission to view activity instances |
| `webservice/rest:use` | Permission to use REST web services |

**Sources:** [README.md:58-62]()

## Configuration Requirements

To enable clicker integration, administrators must:

1. **Enable Web Services Framework:** Activate `Enable web services` in Site Administration
2. **Enable REST Protocol:** Activate REST protocol in Web Services protocols
3. **Create Service User:** Add a dedicated user account with a strong password
4. **Define Role:** Create a role with the four required capabilities
5. **Assign Role:** Grant the service user this role in appropriate contexts
6. **Create Token:** Generate a web service token for the service user
7. **Configure Hub:** Provide the token and Moodle URL to the hub software

Detailed procedures are documented in [Web Services Setup](#5.2).

**Sources:** [README.md:43-71]()

## Performance Considerations

### Bulk Submission Benefits

The `submit_bulk_responses` endpoint processes multiple responses in a single transaction:

- **Network Efficiency:** One HTTP request instead of N requests
- **Database Efficiency:** Batch operations reduce connection overhead
- **Cache Invalidation:** All cache keys invalidated once per batch instead of per response
- **Gradebook Updates:** Grade calculations batched where possible

For a classroom of 50 students responding to a question, bulk submission reduces API calls from 50 to 1.

### Response Timing

The `timeresponded` parameter preserves the actual button press timestamp:

- Hub records the exact moment the button was pressed
- Submission to Moodle may occur seconds later (due to batching)
- Database stores both `timeresponded` (student action) and `timecreated` (record creation)
- Analytics use `timeresponded` for accurate response time calculations

**Sources:** High-level system diagram (Diagram 5)

## Comparison: Web Services vs AJAX

The plugin exposes **two parallel APIs** for response submission:

| Aspect | Web Services API | AJAX API |
|--------|------------------|----------|
| **Endpoint** | `webservice/rest/server.php` | `ajax.php` |
| **Authentication** | Token-based (service user) | Session-based (student cookie) |
| **Intended Client** | External hub software | Student browser |
| **Function** | `submit_clicker_response`, `submit_bulk_responses` | `action=submitanswer` |
| **Batching** | Supported (`submit_bulk_responses`) | Not supported (one per request) |
| **User Context** | On behalf of registered device users | Current logged-in user |
| **CSRF Protection** | Token authentication | `sesskey` parameter |

Both APIs ultimately write to the same `classengage_responses` table and trigger identical business logic for scoring and gradebook integration.

**Sources:** High-level system diagrams (Diagram 1, Diagram 5)