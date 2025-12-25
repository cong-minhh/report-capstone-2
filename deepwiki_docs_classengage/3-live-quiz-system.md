# Live Quiz System


Relevant source files

The following files were used as context for generating this wiki page:

- [README.md](README.md)
- [questions.php](questions.php)
- [sessions.php](sessions.php)





## Purpose and Scope

This document describes the real-time quiz functionality that enables instructors to conduct live, interactive quizzes with students. The system uses an AJAX polling architecture to coordinate between instructor and student clients without requiring WebSocket support.

This page covers the overall architecture, session lifecycle, and coordination mechanisms. For detailed information about specific components, see:
- Session management and question selection: [Session Management](#3.1)
- AJAX polling implementation details: [Real-time Communication](#3.2)
- Student-side JavaScript and UI: [Student Quiz Interface](#3.3)
- Instructor controls and monitoring: [Instructor Control Panel](#3.4)

For information about how questions are created before sessions begin, see [Question Management](#2.3). For analytics after quiz completion, see [Analytics & Grading](#4).

---

## System Architecture

The Live Quiz System consists of three major components that coordinate through a shared database state:

1. **Instructor Control Interface**: Server-side PHP page (`controlpanel.php`) that allows instructors to start sessions, advance questions, and monitor participation in real-time
2. **Student Quiz Interface**: Client-side JavaScript module (`amd/src/quiz.js`) that polls for question updates and submits answers
3. **AJAX API Layer**: Unified endpoint (`ajax.php`) that handles three operations: `getcurrent`, `submitanswer`, and `getstats`

The coordination mechanism relies on the `currentquestion` field in the `classengage_sessions` table, which acts as a cursor that all clients poll to detect when the instructor advances to the next question.

```mermaid
graph TB
    subgraph "Instructor Client"
        ControlPanel["controlpanel.php"]
        InstructorJS["Control Panel JS"]
    end
    
    subgraph "Student Clients"
        QuizView["quiz.php"]
        QuizJS["quiz.jsAMD Module"]
    end
    
    subgraph "Server Components"
        AjaxEndpoint["ajax.phpAJAX Handler"]
        SessionMgr["session_manager.phpSession Logic"]
    end
    
    subgraph "Database Tables"
        SessionsTable["classengage_sessionscurrentquestion field"]
        QuestionsTable["classengage_session_questionsquestionorder"]
        ResponsesTable["classengage_responses"]
    end
    
    ControlPanel -->|"Start/Stop/Next"| SessionMgr
    InstructorJS -->|"Poll: getstats"| AjaxEndpoint
    
    QuizView -->|"Renders"| QuizJS
    QuizJS -->|"Poll: getcurrent"| AjaxEndpoint
    QuizJS -->|"POST: submitanswer"| AjaxEndpoint
    
    AjaxEndpoint -->|"Read/Write"| SessionsTable
    AjaxEndpoint -->|"Read"| QuestionsTable
    AjaxEndpoint -->|"Insert"| ResponsesTable
    
    SessionMgr -->|"Update currentquestion"| SessionsTable
    SessionMgr -->|"Update status"| SessionsTable
    
    SessionsTable -.->|"Coordinates"| InstructorJS
    SessionsTable -.->|"Coordinates"| QuizJS
```

**Sources**: [README.md:40-46](), [README.md:140-146](), [ajax.php:31-75](), [amd/src/quiz.js:25-42](), [classes/session_manager.php:32-49]()

---

## Session Lifecycle and State Machine

A quiz session progresses through three primary states: `ready`, `active`, and `completed`. The session state is stored in the `status` field of the `classengage_sessions` table.

```mermaid
stateDiagram-v2
    [*] --> ready: "create_session()"
    
    ready --> active: "start_session()Sets timestartedcurrentquestion = 0"
    
    state active {
        [*] --> Question1: "currentquestion = 1"
        Question1 --> Question2: "next_question()currentquestion++"
        Question2 --> Question3: "next_question()"
        Question3 --> QuestionN: "..."
        QuestionN --> [*]: "All answered"
    }
    
    active --> completed: "stop_session()OR last questionSets timecompleted"
    
    completed --> graded: "update_gradebook()Calculate scores"
    
    graded --> [*]
    
    note right of ready
        status = 'ready'
        currentquestion = 0
        timestarted = NULL
        timecompleted = NULL
    end note
    
    note right of active
        status = 'active'
        currentquestion = 1..N
        questionstarttime updated
        Students poll getcurrent
        Instructor polls getstats
    end note
    
    note right of completed
        status = 'completed'
        timecompleted = timestamp
        Polling stops
        Grades synced
    end note
```

### State Transitions

| Transition | Triggered By | Database Updates | Side Effects |
|------------|-------------|------------------|--------------|
| Created → Ready | `session_manager::create_session()` | Insert to `classengage_sessions`, insert to `classengage_session_questions` | Questions selected and ordered |
| Ready → Active | `session_manager::start_session()` | `status='active'`, `timestarted=time()`, `questionstarttime=time()` | Other active sessions stopped |
| Active → Next Question | `session_manager::next_question()` | `currentquestion++`, `questionstarttime=time()` | Students detect on next poll |
| Active → Completed | `session_manager::stop_session()` OR last question answered | `status='completed'`, `timecompleted=time()` | Triggers `update_gradebook()` |

**Sources**: [classes/session_manager.php:58-80](), [classes/session_manager.php:124-140](), [classes/session_manager.php:147-160](), [classes/session_manager.php:167-188]()

---

## AJAX Polling Coordination

The system uses AJAX polling rather than WebSockets for broader hosting compatibility. Both instructor and student clients maintain independent polling loops with configurable intervals (default 1000ms).

### Polling Endpoints

The `ajax.php` file exposes three AJAX actions:

| Action | Capability Required | Purpose | Called By | Returns |
|--------|-------------------|---------|-----------|---------|
| `getcurrent` | `mod/classengage:takequiz` | Retrieve current question for session | Student clients | Question data or status message |
| `submitanswer` | `mod/classengage:takequiz` | Submit student answer | Student clients | Correctness and correct answer |
| `getstats` | `mod/classengage:viewanalytics` | Get response statistics | Instructor client | Participant count, response count |

### Coordination Mechanism

The `currentquestion` field in `classengage_sessions` serves as the shared state that coordinates all clients:

```mermaid
sequenceDiagram
    participant Instructor
    participant ajax_php as "ajax.php"
    participant DB as "classengage_sessions"
    participant Student1
    participant Student2
    
    Note over Instructor,Student2: "Session active, currentquestion = 1"
    
    rect rgba(200, 200, 200, 0.1)
        Note over Student1,Student2: "Student Polling Loops (every 1000ms)"
        loop "Every 1000ms"
            Student1->>ajax_php: "POST action=getcurrent"
            ajax_php->>DB: "SELECT currentquestion, status"
            DB-->>ajax_php: "currentquestion=1"
            ajax_php->>DB: "SELECT question WHERE order=1"
            DB-->>ajax_php: "Question data"
            ajax_php-->>Student1: "JSON: question 1"
            
            Student2->>ajax_php: "POST action=getcurrent"
            ajax_php->>DB: "SELECT currentquestion"
            DB-->>ajax_php: "currentquestion=1"
            ajax_php-->>Student2: "JSON: question 1"
        end
    end
    
    Note over Instructor: "Instructor clicks 'Next Question'"
    Instructor->>ajax_php: "Advance to question 2"
    ajax_php->>DB: "UPDATE SET currentquestion=2"
    DB-->>ajax_php: "Success"
    
    Note over Student1,Student2: "On next poll cycle (1s later)..."
    Student1->>ajax_php: "POST action=getcurrent"
    ajax_php->>DB: "SELECT currentquestion"
    DB-->>ajax_php: "currentquestion=2"
    ajax_php->>DB: "SELECT question WHERE order=2"
    ajax_php-->>Student1: "JSON: question 2 (NEW)"
    
    Student2->>ajax_php: "POST action=getcurrent"
    ajax_php->>DB: "SELECT currentquestion"
    DB-->>ajax_php: "currentquestion=2"
    ajax_php-->>Student2: "JSON: question 2 (NEW)"
```

**Sources**: [ajax.php:46-64](), [ajax.php:83-162](), [classes/session_manager.php:167-188]()

---

## Answer Submission Flow

When a student submits an answer, the system performs synchronous processing with immediate feedback:

```mermaid
sequenceDiagram
    participant Student
    participant quiz_js as "quiz.js"
    participant ajax_php as "ajax.php"
    participant DB1 as "classengage_questions"
    participant DB2 as "classengage_responses"
    participant Events as "Event System"
    
    Student->>quiz_js: "Click 'Submit Answer'"
    quiz_js->>quiz_js: "Validate answer selected"
    
    quiz_js->>ajax_php: "POST action=submitanswerquestionid, answer"
    
    ajax_php->>DB2: "Check if already answered"
    DB2-->>ajax_php: "No duplicate"
    
    ajax_php->>DB1: "SELECT correctanswer"
    DB1-->>ajax_php: "correctanswer='B'"
    
    ajax_php->>ajax_php: "Compare answer to correctCalculate iscorrect, score"
    
    ajax_php->>DB2: "INSERT response recordiscorrect, score, responsetime"
    DB2-->>ajax_php: "Success"
    
    ajax_php->>Events: "Trigger question_answered event"
    
    ajax_php-->>quiz_js: "JSON: iscorrect=true, correctanswer='B'"
    
    quiz_js->>quiz_js: "Display feedback alertShow correct answer"
    quiz_js->>Student: "Show success/warning message"
```

### Answer Validation Logic

The answer submission process in `ajax.php` includes several validation steps:

1. **Session Status Check**: Verify session is in `active` state [ajax.php:178-180]()
2. **Duplicate Prevention**: Check if user has already answered this question [ajax.php:183-189]()
3. **Correctness Evaluation**: Case-insensitive comparison with `correctanswer` field [ajax.php:195]()
4. **Response Time Tracking**: Calculate elapsed time since `questionstarttime` [ajax.php:198]()
5. **Score Calculation**: Binary score (1 or 0) stored as decimal [ajax.php:201]()

The response record structure:

```sql
INSERT INTO classengage_responses (
    sessionid,      -- Links to session
    questionid,     -- Links to specific question
    classengageid,  -- Redundant FK for reporting optimization
    userid,         -- Student who answered
    answer,         -- Selected option (A/B/C/D)
    iscorrect,      -- Boolean correctness
    score,          -- Decimal score (0 or 1)
    responsetime,   -- Seconds elapsed since question displayed
    timecreated     -- Timestamp
)
```

**Sources**: [ajax.php:173-234](), [amd/src/quiz.js:178-227]()

---

## Client-Side Implementation

### Student Polling Loop

The `quiz.js` AMD module implements the student-side polling mechanism:

```mermaid
flowchart TD
    Start["init(cmid, sessionid, interval)"] --> InitPoll["startPolling()"]
    InitPoll --> SetTimer["setInterval(interval)"]
    
    SetTimer --> Poll["getCurrentQuestion(sessionid)"]
    
    Poll --> Ajax["AJAX call to ajax.phpaction=getcurrent"]
    Ajax --> Response["Receive JSON response"]
    
    Response --> UpdateDisplay["updateQuestionDisplay(response)"]
    
    UpdateDisplay --> CheckStatus{"response.status"}
    
    CheckStatus -->|"active"| CheckQuestion{"New question?"}
    CheckStatus -->|"completed"| ShowComplete["Show completion messagestopPolling()"]
    CheckStatus -->|"waiting"| ShowWait["Show 'waiting' message"]
    
    CheckQuestion -->|"Yes"| Display["displayQuestion()Render options as radio buttons"]
    CheckQuestion -->|"No"| UpdateTimer["updateTimer()Countdown display"]
    
    Display --> UpdateTimer
    UpdateTimer --> WaitNext["Wait for next poll cycle"]
    ShowWait --> WaitNext
    
    WaitNext --> Poll
```

### Key JavaScript Functions

| Function | Line Numbers | Purpose |
|----------|-------------|---------|
| `init()` | [amd/src/quiz.js:32-42]() | Initialize polling, bind event handlers |
| `startPolling()` | [amd/src/quiz.js:44-54]() | Set up interval timer, make initial request |
| `getCurrentQuestion()` | [amd/src/quiz.js:56-82]() | Call AJAX endpoint, handle response |
| `updateQuestionDisplay()` | [amd/src/quiz.js:84-121]() | Process response, decide what to render |
| `displayQuestion()` | [amd/src/quiz.js:123-152]() | Render question HTML with radio options |
| `updateTimer()` | [amd/src/quiz.js:154-176]() | Update countdown display with color coding |
| `submitAnswer()` | [amd/src/quiz.js:178-227]() | Submit selected answer, show feedback |
| `stopPolling()` | [amd/src/quiz.js:229-238]() | Clear interval timers when session ends |

**Sources**: [amd/src/quiz.js:25-240]()

---

## Server-Side Session Management

The `session_manager` class handles server-side session lifecycle operations:

### Class Structure

```mermaid
classDiagram
    class session_manager {
        -int classengageid
        -context_module context
        
        +__construct(classengageid, context)
        +create_session(data, userid) int
        #select_questions(sessionid, numquestions, shuffle)
        +start_session(sessionid)
        +stop_session(sessionid)
        +next_question(sessionid)
        +get_current_question(sessionid) object
        #update_gradebook(sessionid)
    }
    
    class classengage_sessions_table {
        +id
        +classengageid
        +status
        +currentquestion
        +numquestions
        +timelimit
        +shufflequestions
        +shuffleanswers
        +timestarted
        +timecompleted
        +questionstarttime
    }
    
    class classengage_session_questions_table {
        +id
        +sessionid
        +questionid
        +questionorder
    }
    
    session_manager --> classengage_sessions_table : "Reads/Writes"
    session_manager --> classengage_session_questions_table : "Creates"
```

### Critical Methods

**Question Selection Algorithm** [classes/session_manager.php:89-117]():
```php
protected function select_questions($sessionid, $numquestions, $shuffle) {
    // 1. Fetch all approved questions for this activity
    // 2. Shuffle array if $shuffle is true
    // 3. Slice to take only $numquestions
    // 4. Insert into classengage_session_questions with sequential questionorder
}
```

**Session Start** [classes/session_manager.php:124-140]():
```php
public function start_session($sessionid) {
    // 1. Stop any other active sessions for this activity (only one at a time)
    // 2. Set status = 'active'
    // 3. Set currentquestion = 0 (will be incremented to 1 on first question)
    // 4. Set timestarted and questionstarttime = time()
}
```

**Question Advancement** [classes/session_manager.php:167-188]():
```php
public function next_question($sessionid) {
    // 1. Increment currentquestion
    // 2. Reset questionstarttime to time() (for timer)
    // 3. If currentquestion >= numquestions, set status = 'completed'
    // 4. If completed, trigger update_gradebook()
}
```

**Sources**: [classes/session_manager.php:32-251]()

---

## Data Structures and Timing

### Session Record Structure

The `classengage_sessions` table maintains the live state:

| Field | Type | Purpose |
|-------|------|---------|
| `status` | varchar(50) | Session state: 'ready', 'active', 'completed' |
| `currentquestion` | int | Zero-based cursor (0 means not started, 1 means showing first question) |
| `numquestions` | int | Total questions in session (used to detect completion) |
| `timelimit` | int | Seconds per question (used for countdown timer) |
| `questionstarttime` | bigint | Unix timestamp when current question was displayed |
| `timestarted` | bigint | Unix timestamp when session went active |
| `timecompleted` | bigint | Unix timestamp when session completed |
| `shufflequestions` | tinyint | Boolean: whether to randomize question order |
| `shuffleanswers` | tinyint | Boolean: whether to shuffle A/B/C/D options |

### Timing and Response Time Calculation

The system tracks two different time metrics:

1. **Session Duration**: `timestarted` to `timecompleted` - Total time session was active
2. **Response Time**: Per-answer metric calculated as `time() - questionstarttime` [ajax.php:198]()

Response times are stored in the `classengage_responses` table and can be analyzed to identify questions that students find difficult (longer response times) or too easy (very short response times).

**Sources**: [README.md:295-312](), [ajax.php:198](), [classes/session_manager.php:136](), [classes/session_manager.php:173]()

---

## Scalability and Performance Considerations

### Polling Frequency

The default polling interval is 1000ms (1 second), configurable via plugin settings. This creates the following load profile:

- **Per Student**: 1 HTTP request per second during active session
- **Class of 50 Students**: 50 requests/second to `ajax.php?action=getcurrent`
- **Instructor**: Additional 1 request/second to `ajax.php?action=getstats`

The database queries are simple indexed lookups:
- `SELECT * FROM classengage_sessions WHERE id = ?` - Primary key lookup
- `SELECT q.* FROM classengage_questions q JOIN classengage_session_questions sq ON sq.questionid = q.id WHERE sq.sessionid = ? AND sq.questionorder = ?` - Two-table join with indexed columns [ajax.php:97-101]()

### Optimization Strategies

1. **Moodle Caching**: The plugin relies on Moodle's MUC (Moodle Universal Cache) for database query result caching
2. **Increased Polling Interval**: For large classes (100+ students), increasing the interval to 2000-3000ms reduces load
3. **Redundant Foreign Key**: The `classengageid` field in `classengage_responses` is redundant but optimizes reporting queries that aggregate by activity [ajax.php:207]()
4. **Session Isolation**: Only one active session per activity at a time prevents conflicting state [classes/session_manager.php:130-131]()

### Browser Compatibility

The JavaScript module uses jQuery for AJAX calls and falls back gracefully if Moodle's AMD-based AJAX fails:

```javascript
Ajax.call([{
    methodname: 'mod_classengage_get_current_question',
    // ...
    fail: function() {
        // Fallback to direct jQuery AJAX
        $.ajax({ /* ... */ });
    }
}]);
```

This ensures compatibility with older Moodle installations or custom themes that may not fully support the AMD module system.

**Sources**: [README.md:140-146](), [README.md:483-497](), [amd/src/quiz.js:59-82]()