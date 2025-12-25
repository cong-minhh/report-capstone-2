CHAPTER 4. CORE MODULE: LIVE QUIZ ENGINE

4.1. Introduction
The Live Quiz Engine represents the interactive core of the `mod_classengage` plugin. Unlike the asynchronous nature of standard Moodle quizzes, this module requires precise real-time synchronization between the instructor's control panel and all participating student devices. This chapter details the software architecture responsible for orchestrating these synchronous sessions, managing real-time data flow, and integrating external hardware devices through a unified software interface.

4.2. Real-time Session Orchestration
The coordination of a live session is managed by the `session_manager` class, which serves as the central state machine for the activity. This component is responsible for enforcing the rigid rules of a synchronous event, ensuring that all participants encounter the same question simultaneously.

The session lifecycle moves through distinct states:

1.  **Ready**: The session is initialized, and the `classengage_sessions` record is created. Students can join the "waiting room" but cannot see questions.
2.  **Active**: The instructor triggers the start. The system timestamps the start event (`timestarted`) and initializes the first question.
3.  **In-Progress**: As the instructor advances through questions, the `session_manager` updates the `currentquestion` pointer in the database and triggers event logs (`question_started`).
4.  **Completed**: The session is finalized, preventing further submissions and triggering the calculation of final analytics.

This centralized state management ensures data consistency. Regardless of when a student connects—or if they reconnect after a network drop—their client immediately queries the `session_manager` to synchronize with the current live state.

**[FIGURE 4.1: Quiz Session State Machine Diagram]**
_Description: A state diagram showing the lifecycle of a quiz session: STATUS_WAITING -> STATUS_ACTIVE -> STATUS_PAUSED -> STATUS_FINISHED. Show the triggers (Instructor clicks "Start", "Next Question") that move the state._

4.3. Real-time Communication Architecture
To achieve the "real-time" experience within the constraints of a traditional LAMP (Linux, Apache, MySQL, PHP) stack, the system implements a robust client-server synchronization mechanism. While persistent connection technologies like WebSockets offer full bi-directional channels, they introduce significant deployment complexity and firewall challenges in typical university network environments.

To maximize compatibility and reliability, the `mod_classengage` plugin utilizes a high-frequency **AJAX Polling** architecture.

4.3.1. AJAX Implementation
The Web Participant Interface relies on a lightweight polling mechanism implemented in `amd/src/slides_manager.js`.

- **Client-Side**: The browser executes a `setInterval` loop (configured to 1000ms by default) that dispatches asynchronous HTTP GET requests to `ajax.php`.
- **Server-Side**: The `ajax.php` endpoint acts as a simplified controller. It bypasses the heavier page rendering pipeline to perform a quick state check against the `session_manager`.
- **Payload Efficiency**: Data transmission is optimized using JSON. Responses contain only the delta of information required (e.g., "status": "new_question", "question_id": 123), minimizing network overhead even with hundreds of concurrent connections.

This approach balances responsiveness with server load. By leveraging the `response_stats` application cache (described in Chapter 2), the system serves these high-frequency read requests directly from memory, avoiding database bottlenecks.

**[FIGURE 4.2: Real-Time Response Sequence Diagram]**
_Description: A vertical sequence diagram involving 3 actors: Student Device, Moodle Server, Instructor Screen. Student clicks "Submit" -> AJAX Post to Moodle -> Moodle saves to DB -> Updates "Live State" -> Instructor Screen polls/receives update -> Updates Bar Chart immediately._

4.4. Software Interface for External Devices (Clicker Integration)
A key requirement of the project was to support physical response hardware ("clickers") alongside web-based participation. Consistent with the project scope, the `mod_classengage` plugin does not manage hardware drivers directly. Instead, it provides a standardized **Software Interface** that allows external hardware hubs to communicate with the Moodle system.

4.4.1. Integration Architecture
Physical clicker integration is built upon Moodle's **Web Services API**, utilizing the REST protocol. This architecture decouples the hardware layer from the specific LMS implementation. The "Clicker Hub"—software running on the instructor's computer that receives radio signals—acts as a client to this API.

4.4.2. API Endpoints
The plugin exposes specific endpoints defined in `external.php` to handle external data insertion:

- `mod_classengage_submit_clicker_response`: Accepts a single response. Used for testing or sparse updates.
- `mod_classengage_submit_bulk_responses`: The primary endpoint for production use. It accepts a JSON array of response objects. This allows the Clicker Hub to aggregate multiple votes (e.g., from 50 students) and submit them in a single HTTP POST request, significantly reducing network traffic.

4.4.3. Device Registration and Mapping
To attribute a physical signal to a student grade, the system maintains a mapping table `classengage_clicker_devices`.

- **Registration**: Students use the generic "Register Device" interface in the Moodle activity to input their physical device ID (e.g., the serial number printed on the clicker).
- **Identification logic**: When the Clicker Hub submits a response tagged with `device_id: "A1B2"`, the API queries the mapping table to resolve this to `userid: 45`. If resolved, the response is recorded in `classengage_responses` exactly as if the student had clicked a button on the web interface.

4.4.4. Security and Access Control
Security for this external interface is enforced through a specialized Service Role. A dedicated user account (e.g., "Clicker Service") is created and assigned a token with improved privileges.

- **Capability**: `mod/classengage:submitclicker` is a restricted capability that allows this user to submit responses _on behalf of other users_.
- **Token Authentication**: Moodle's built-in token system authenticates every API request, ensuring that only trusted hardware hubs can inject data into the quiz session.

4.5. Summary
The Live Quiz Engine successfully unifies two distinct participation streams—web clients and physical devices—into a single coherent assessment stream. By leveraging AJAX polling for web accessibility and a structured REST API for device integration, the system achieves the flexibility required for modern hybrid classrooms without compromising on the security or architectural standards of the Moodle platform.
