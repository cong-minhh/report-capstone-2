# Capstone Presentation Script: mod_classengage
**Presenters:** 2 (P1, P2)
**Tone:** Semi-professional, enthusiastic, student capstone level.
**Duration:** ~12-14 minutes.

---

### **Slide 1: Title Slide**
**Visual:** Project Title "mod_classengage", Team Name, University Logo.

**P1:** Good morning/afternoon everyone. We are [Team Name], and today we are excited to present our capstone project: **mod_classengage**. This is an AI-powered in-class engagement system built specifically for Moodle. I’m [Name 1]...

**P2:** ...and I’m [Name 2]. Let's get started.

---

### **Slide 2: Problem Statement**
**Visual:** Image of a bored classroom, students on phones vs. engaged students. Text: "Passive Learning", "Lack of Real-time Feedback".

**P1:** We started this project with a simple observation: traditional lectures can be passive. Students often sit through slides without much interaction, and instructors don't really know if the class is following along until the midterm exam—which is often too late.

**P1:** Existing tools like Kahoot or Quizizz are great, but they are external platforms. They don't integrate well with Moodle's gradebook, and switching between tabs breaks the flow of the lecture.

---

### **Slide 3: Solution Overview**
**Visual:** mod_classengage logo, keywords: "Native Moodle Plugin", "AI-Powered", "Real-time".

**P1:** Our solution, **mod_classengage**, bridges this gap. It is a native Moodle activity plugin that transforms static presentations into interactive, real-time quizzes.

**P1:** It allows teachers to upload slides, automatically generates questions using AI, and lets students participate using their laptops or even physical clickers—all without leaving Moodle.

---

### **Slide 4: System Architecture**
**Visual:** The 5-layer architecture diagram (Content, Session, Real-time Engagement, Analytics, Data layers).

**P2:** Let's dive into how we built this. The system is architected into five distinct layers to ensure scalability and maintainability.

**P2:** First, we have the **Content Management Layer** handling file uploads. Then the **Session Management Layer** which orchestrates the live state. The **Real-time Engagement Layer** handles the high-frequency traffic from students. All of this feeds into our **Analytics Layer**, and finally, everything is persisted in the **Data Layer**.

---

### **Slide 5: Content Management**
**Visual:** Slide upload interface, 'Processing' status, and Moodle File Storage diagram.

**P2:** It all starts with content. We built a robust slide upload system where instructors can drag and drop PDF or PowerPoint files using `slides.php`.

**P2:** Behind the scenes, we use a custom `slide_processor` class. It validates the files and extracts text content. This text extraction is crucial because it feeds directly into our most exciting feature...

---

### **Slide 6: AI Question Generation**
**Visual:** Workflow: Slide Text -> NLP Service -> JSON Response -> Question Bank.

**P2:** ...AI-powered question generation. Instead of teachers manually typing out 20 questions, our system does it for them.

**P2:** We integrated an external NLP service. When a slide is processed, the text is sent to the NLP endpoint. The service analyzes the content and returns a JSON array of relevant multiple-choice questions, which we then automatically populate "pending" in the question bank for the teacher to review and approve.

---

### **Slide 7: Live Quiz System**
**Visual:** Session lifecycle diagram: Ready -> Active -> Completed. AJAX Polling flow.

**P1:** Once the content is ready, we move to the core experience: the Live Quiz.

**P1:** The `session_manager` is the brain here. It controls the state of the quiz. We implemented a synchronous delivery system where client-side **AJAX polling** ensures all students see the current question at the exact same time, capturing responses without delay.

---

### **Slide 8: Dual Participation Modes**
**Visual:** Web interface on laptop vs. Physical Clicker device and Hub.

**P1:** Inclusivity was a big goal for us. We support **Dual Participation Modes**.

**P1:** Most students will use the web interface. However, for environments with poor internet, we integrated support for **Physical Clickers**. These devices talk to a local Hub software, which aggregates responses and sends them in batches to our system via Moodle's **Web Services REST API**.

---

### **Slide 9: Instructor Control Panel - Session Control**
**Visual:** Interface showing "Start Session", "Pause", settings configuration.

**P1:** For the instructor, we built a dedicated Control Panel. This first view handles **Session Control**.

**P1:** Before starting, the instructor can configure settings like time limits per question. Once live, they have complete control to start, pause, or end the session, or even extend the time on-the-fly if a discussion runs long.

---

### **Slide 10: Instructor Control Panel - Real-Time Monitoring**
**Visual:** Live view showing response counts, active student list, and question progress.

**P1:** The second key part of the Control Panel is **Real-Time Monitoring**.

**P1:** As students answer, the instructor sees the response counter tick up instantly. This "god mode" allows them to gauge class participation at a glance and decide exactly when to close the question and reveal the answer.

---

### **Slide 11: Analytics Dashboard - Overview**
**Visual:** Dashboard summary with Engagement, Comprehension, and Performance metrics.

**P2:** After the session ends, the learning continues. We developed a comprehensive **Analytics Dashboard**.

**P2:** We track three main categories: **Engagement Metrics** (like participation rates), **Comprehension Metrics** (how well they understood), and **Performance Metrics** (scores over time).

---

### **Slide 12: Analytics Dashboard - Question Performance**
**Visual:** Detailed charts for specific questions, difficulty levels, and heatmaps.

**P2:** Drilling deeper, looking at the **Question Performance** view.

**P2:** Here, teachers can identify exactly which questions stumped the class. We visualize difficulty levels and accuracy, helping instructors find "problem areas" to review in the next lecture.

---

### **Slide 13: Database Design**
**Visual:** ER Diagram showing 7 tables: `classengage`, `sessions`, `questions`, `slides`, `responses`, `session_questions`, `clicker_devices`.

**P2:** On the backend, data integrity is key. We designed a normalized schema with **seven core tables**.

**P2:** You can see the relationships here: `classengage_sessions` links to `questions` and `responses`. We optimized this schema to handle the high volume of writes during a live quiz.

---

### **Slide 14: Moodle Integration**
**Visual:** List of Moodle APIs: Database, File Storage, Event System, Gradebook, Web Services, Cache.

**P2:** Being a native plugin means we play by Moodle's rules. We integrated deeply with Moodle Core APIs.

**P2:** We use the **Gradebook API** to sync scores automatically. We use the **Event System** to log actions for GDPR compliance, and—very importantly—we use the **Moodle Cache API** with a 2-second TTL to reduce database load during polling.

---

### **Slide 15: Technical Implementation**
**Visual:** Backend components: `session_manager.php`, `analytics_engine.php`, `slide_processor.php`, `external.php`.

**P1:** Technically, our backend is structured around key classes.

**P1:** `session_manager.php` orchestrates the lifecycle. `slide_processor.php` handles the NLP integration. `analytics_engine.php` crunches the numbers for reports, and `external.php` exposes the endpoints needed for the physical clickers.

---

### **Slide 16: Demo / Workflow**
**Visual:** User Journey flow: Content Creation -> Session Setup -> Participation -> Analytics.

**P1:** *(Narrating the demo)* Here is the complete user journey.
**P1:** It starts with **Content Creation** (uploading slides), moves to **Session Setup**, then the **Participation** phase where students answer in real-time, and finally **Analytics** where we review the data. It's a seamless loop.

---

### **Slide 17: Conclusion & Future Work**
**Visual:** Summary points and Future Work bullets (Expanded Question Types, Mobile App, Predictive Analytics).

**P2:** To summarize, **mod_classengage** successfully transforms lectures into interactive experiences.

**P2:** In the future, we plan to support **Open-ended questions**, deeper integration with the **Moodle Mobile App**, and use **Predictive Analytics** to identify at-risk learners early.

**P1 & P2:** Thank you for listening. We are now happy to answer any questions.
