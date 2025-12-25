CHAPTER 5. ANALYTICS & MOODLE INTEGRATION

5.1. Introduction
While the Live Quiz Engine provides the synchronous engagement layer, the long-term value of the `mod_classengage` plugin lies in its robust data processing and seamless integration with the broader Moodle ecosystem. This chapter details the Analytics Subsystem and specifically examines the deep technical integrations with Moodle’s Core APIs—Gradebook and Events—that ensure the plugin operates as a native citizen of the LMS rather than an isolated tool.

5.2. Analytics Subsystem
The post-session analysis is driven by the `analytics_engine` class, a dedicated calculation layer that processes raw response data into actionable insights.

5.2.1. Metrics Calculation
The engine implements over 20 distinct metric algorithms. Unlike simple score accumulation, these metrics provide a multi-dimensional view of student performance:

- **Comprehension Index**: Weighted accuracy across difficulty levels.
- **Engagement Score**: A composite metric derived from response time and participation rates.
- **Discrimination Index**: Identifying questions that effectively differentiate between high and low-performing students.

These calculations are triggered upon session completion and cached immediately (as described in Chapter 2), ensuring that the Analytics Dashboard renders instantly without re-querying the raw `classengage_responses` table.

**[FIGURE 5.1: Screenshot of the Instructor Analytics Dashboard]**
_Description: A UI mock-up or screenshot showing the "Post-Class Report." Clearly visible: "Participation Rate," "Average Score," and the "Confusing Questions" list (questions with <40% accuracy)._

5.3. Gradebook Integration
A critical requirement for institutional adoption is the automated synchronization of assessment data. The plugin integrates directly with Moodle’s Gradebook API, eliminating the need for manual grade entry.

5.3.1. Technical Implementation
Integration is handled via the `classengage_grade_item_update` function in `lib.php`.

- **Synchronization Trigger**: Every time a student submits a valid response (whether via Web or Clicker), the system calculates their cumulative session score.
- **API Call**: The plugin calls `grade_update()`, passing a standardize grade object to Moodle core.
  ```php
  $grade = new stdClass();
  $grade->userid = $userid;
  $grade->rawgrade = $score;
  grade_update('mod/classengage', $courseid, 'mod', 'classengage', $iteminstance, 0, $grade);
  ```
- **Scalability**: This synchronous update ensures that the "Grades" tab in Moodle always reflects the real-time state of the quiz. To prevent performance degradation during large sessions, these updates are batched where possible or handled via ad-hoc tasks for extremely large courses.

5.4. Moodle Event System Integration
To support institutional auditing and learning analytics research, `mod_classengage` implements a comprehensive event logging strategy using Moodle’s Event API (`\core\event\base`).

5.4.1. Defined Events
The system defines six custom event classes, covering the entire activity lifecycle. These events allows administrators and external logs to track usage patterns granularly:

1.  `\mod_classengage\event\course_module_viewed`: Standard tracking of page views.
2.  `\mod_classengage\event\slide_uploaded`: Tracks content creation by instructors.
3.  `\mod_classengage\event\questions_generated`: Logs usage of the AI/NLP service.
4.  `\mod_classengage\event\session_started`: Marks the beginning of a synchronous event.
5.  `\mod_classengage\event\question_answered`: A high-volume event providing a timestamped record of every student interaction.
6.  `\mod_classengage\event\session_ended`: Marks the conclusion of an activity.

5.4.2. Architecture Benefits
By extending the base event classes, these events are automatically compatible with Moodle’s standard log stores. This means data appears in standard "Course Logs" reports and can be consumed by external Learning Record Stores (LRS) or analytics plugins (like Moodle Learning Analytics) without additional configuration.

**[FIGURE 5.2: Secure Data Transmission Model]**
*Description: A diagram showing the security layers: Client (HTTPS/TLS 1.3) -> Moodle (Session Auth / Capability Checks) -> Python Service (Private VNET / Bearer Token Auth) -> External AI API (Encrypted API Call).*

5.5. Summary
The integration strategies employed in `mod_classengage` demonstrate a commitment to "Moodle-native" architecture. By leveraging the Gradebook API for assessment reliability and the Event API for transparent auditing, the module ensures it meets the rigorous data governance standards required by educational institutions.
