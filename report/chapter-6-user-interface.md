CHAPTER 6. USER INTERFACE

6.1. Introduction
The user interface (UI) of `mod_classengage` is designed to support the distinct cognitive modes of its two primary user groups: Instructors, who require complex control and monitoring tools, and Students, who need a frictionless, distraction-free participation experience. This chapter details the frontend architecture and the design decisions driving these distinct interfaces.

6.2. Frontend Architecture
The plugin utilizes Moodle's modern frontend stack to deliver a dynamic, Single-Page Application (SPA) feel within the context of the LMS.

6.2.1. AMD Modules
To manage client-side logic and dependency injection, the system extensively uses Asynchronous Module Definition (AMD) modules located in `amd/src/`.

- **Encapsulation**: Scripts like `slides_manager.js` and `analytics_charts.js` are modularized, ensuring they only load on relevant pages.
- **Dependency Management**: Libraries such as `Chart.js` (for analytics) and `JQuery` are injected only when needed, optimizing page load performance.

6.2.2. Mustache Templates
The separation of presentation and logic is enforced through **Mustache templates**.

- **Logic-less Views**: HTML structure is defined in `.mustache` files (e.g., `templates/mobile_view.mustache`), which accept JSON data objects from the PHP renderers.
- **Reusability**: Components like the "Question Card" are defined once and reused across the Instructor Preview, Student Web Interface, and Analytics Review, ensuring consistent visual language throughout the application.

6.3. User Experience Design

6.3.1. The Student Interface: "Focus and Flow"
The student view is designed with a **Mobile-First** philosophy. Since many students participate via smartphones in lecture halls, the interface prioritizes:

- **Minimalism**: Navigation bars and Moodle blocks are suppressed during active quizzes to maximize screen real estate for the question content.
- **Large Interaction Targets**: Buttons are sized for touch interaction to prevent mis-clicks during timed events.
- **Real-time Feedback**: AJAX polling (described in Chapter 4) updates the view instantly when a new question is unlocked, removing the need for manual page refreshes.

**[FIGURE 6.1: Student Mobile Interface Flow]**
_Description: A series of 3 mobile screens: 1) "Waiting for Instructor" 2) "Active Question" (Multiple Choice buttons large and clickable) 3) "Instant Feedback" (Correct/Incorrect notification)._

6.3.2. The Instructor Control Panel: "Command Center"
In contrast, the Instructor Control Panel is a dashboard-dense interface designed for desktop use. It empowers the instructor to orchestrate the room.

- **Live Monitoring**: A real-time response counter shows exactly how many students have submitted, helping the instructor decide when to close a question.
- **Navigation Control**: Clear controls to Start, Stop, and Advance questions.
- **Privacy Controls**: Student names are hidden by default on the projector view, preventing accidental ferpa violations during class display.

**[FIGURE 6.2: Instructor Live Control Panel]**
_Description: A screenshot of the desktop view during a live class. Show the "Next Slide" button, the "Start Quiz" button, and the real-time response counter (e.g., "45/50 students answered")._

6.4. Summary
The User Interface of `mod_classengage` balances technical constraint with user-centric design. By leveraging Moodle's native AMD and Mustache systems, it delivers a modern, responsive experience that adapts seamlessly to the divergent needs of lecturers and students.
