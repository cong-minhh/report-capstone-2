CHAPTER 8. SYSTEM TESTING

8.1. Introduction
To ensure `mod_classengage` meets the reliability standards required for high-stakes live classroom environments, a multi-layered testing strategy was devised. This approach moves from granular unit verification to large-scale load simulation, ensuring that the system remains stable even under the pressure of hundreds of simultaneous connections.

8.2. Testing Strategy
The testing methodology is broken down into three logical phases:
*   **Unit Testing**: Validating individual business logic classes.
*   **Integration Testing**: Verifying the interaction between the plugin and Moodle Core APIs.
*   **Performance / Load Testing**: Simulating high-concurrency classroom scenarios.

8.3. Unit Testing (PHPUnit)
Using Moodle's standard PHPUnit integration, critical logic within the `classes/` directory was isolated and tested.
*   **Analytics Engine**: Tests verified that the `analytics_engine` correctly calculated complex metrics like the *Discrimination Index* given a known set of response vectors.
*   **Slide Processing**: The `slide_processor` was tested against various file types (PDF, PPTX) to ensure it correctly handled MIME type validation and gracefully failed on corrupt inputs.

8.4. Integration Testing
This phase focused on the "handshakes" between the plugin and the Moodle platform.
*   **Gradebook Synchronization**: Automated tests verified that a `grade_update()` call from the plugin utilized the correct logic to update the Moodle grade table without overwriting manual teacher overrides.
*   **Event Logging**: Tests confirmed that events such as `\mod_classengage\event\session_started` were correctly dispatched to the Moodle log store, ensuring auditability.
*   **Clicker API**: The Web Services endpoint `submit_bulk_responses` was tested to ensure it correctly authenticated the service user and mapped device IDs to student accounts.

8.5. Load Testing & Performance Verification
Given the synchronous nature of the tool, performance is the critical non-functional requirement. A custom load testing script (`tests/load_test_api.php`) was developed to simulate a lecture environment.

8.5.1. Test Scenario
The script simulates a "thundering herd" scenario common in live quizzes:
*   **Parameters**: 500 concurrent users.
*   **Action**: All users polling `ajax.php` every 1 second, and submitting answers within a 5-second window.

8.5.2. Results & Optimizations
Initial tests revealed database contention on the `classengage_responses` table.
*   **Optimization**: The implementation of the `response_stats` application cache (MUC) with a 2-second TTL reduced database reads by approximately 85% during the "polling" phase.
*   **Outcome**: The system successfully handled 500 concurrent users with a median response latency of <200ms, satisfying the real-time requirement.

8.6. Summary
The testing regime confirms that `mod_classengage` is functionally correct and performance-optimized. The successful load tests provide high confidence for deployment in medium-to-large lecture halls.
