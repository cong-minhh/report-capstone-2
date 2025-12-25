CHAPTER 1. INTRODUCTION

1.1. Introduction
Building upon the comprehensive requirements analysis conducted in Capstone 1, this second phase of the project transitions from theoretical design to practical implementation. The In-class Learning Engagement Moodle Plugin, now designated as `mod_classengage`, has been developed to address the critical need for real-time, interactive assessment within the Moodle Learning Management System (LMS) ecosystem. This report details the technical architecture, implementation strategies, and operational workflows of the realized solution, which bridges the gap between static lecture materials and dynamic classroom engagement.

1.2. Motivation and Problem Solution
The motivation for this development stems from persistent challenges in educational assessment identified during the initial analysis phase. Specifically, the implementation addresses four key areas:
Content Creation Efficiency: To resolve the time burden of manual question creation, the system now incorporates an automated Natural Language Processing (NLP) pipeline. This feature analyzes uploaded lecture materials to generate contextually relevant questions, significantly streamlining the instructor's workflow.
Student Engagement: Addressing the limitations of passive lecture delivery, the plugin enables real-time quiz sessions. This capability facilitates active participation and immediate feedback, transforming the traditional classroom dynamic.
Response Collection: The implemented solution provides a unified web-based interface for data collection. By integrating directly into the LMS, the system eliminates the technical barriers and equity issues associated with disparate, standalone response platforms.
Integration Gaps: Unlike fragmented external tools, the `mod_classengage` plugin operates entirely within the Moodle environment. This ensures seamless synchronization of authentication, course enrollment, and gradebook data, establishing a cohesive user experience for both instructors and students.

1.3. Project Scope and Implementation Focus
The scope of this implementation phase encompasses the full development of the Moodle activity plugin. Core deliverables include the content management subsystem for slide processing, the NLP integration service, the real-time session orchestration engine, and the analytics dashboard. While the broader project context includes the potential for hardware-based interactions, the current implementation focuses exclusively on the software infrastructure. This includes the development of robust Web Services APIs to support external device connectivity, ensuring the system is "hardware-ready" without including the physical hardware components themselves in the current delivery. Use of the plugin relies primarily on the implemented web-based student interface.

CHAPTER 2. SYSTEM ARCHITECTURE

2.1. System Architecture Overview
The system architecture of the `mod_classengage` ecosystem has been re-architected from a traditional monolithic plugin into a modern Service-Oriented Architecture (SOA). This evolution decouples the Learning Management System (LMS) frontend from the resource-intensive Artificial Intelligence (AI) logic, ensuring scalability and maintainability.

The system is composed of two primary, distinct service boundaries:

1.  **The Client Layer (Moodle Plugin):** The `mod_classengage` PHP module acts as the orchestration and presentation layer. It manages user authentication, session state, and content ingestion within the Moodle environment.
2.  **The Intelligence Layer (NLP Microservice):** A dedicated Node.js/Express microservice (`nlp-question-generator`) responsible for all AI inference, prompt engineering, and content generation tasks.

**[FIGURE 2.1: High-Level System Architecture Diagram]**
_Description: A block diagram showing the Moodle Server (PHP) on the left and the NLP Microservice (Python/FastAPI) on the right. Show the REST API connection between them. Include the Database (MySQL) connected to Moodle and the Redis Cache connected to Python Service._

Communication between these entities is established via a secure RESTful API over HTTP. The Moodle plugin functions as a consumer, dispatching raw content payloads to the NLP service and receiving structured, standardized assessment items in return. This separation of concerns allows the AI service to be scaled independently of the main LMS server, supporting high-load scenarios without degrading the core learning experience.

2.2. Core Components and Design Patterns
The architecture employs several key software design patterns to ensure robustness and extensibility:

- **Factory Design Pattern (Provider Manager):** To prevent vendor lock-in, the NLP service utilizes a 'Provider Manager' that implements the Factory Pattern. This component dynamically instantiates the appropriate AI provider class (e.g., `GeminiProvider`, `OpenAIProvider`, `AnthropicProvider`) based on configuration or runtime availability. All providers adhere to a strict `BaseAIProvider` abstract interface, allowing the system to switch between underlying models (e.g., from GPT-4o to Gemini 1.5 Pro) with zero code changes.
- **Strategy Pattern:** The content generation workflow utilizes the Strategy Pattern to select the optimal processing method. For short texts, a synchronous generation strategy is employed; for large documents, the system seamlessly switches to an asynchronous, chunked parallel processing strategy using `ParallelProcessor`.

  2.3. Data Flow and Integration
  The data flow follows a strict unidirectional pipeline designed for data integrity:

1.  **Ingestion:** Instructors upload lecture materials (PDF, PPTX, DOCX) via the Moodle `slides.php` interface.
2.  **Extraction:** The plugin extracts raw text from these documents.
3.  **Transmission:** The extracted text is packaged into a JSON payload and transmitted to the NLP Service via a `POST /api/generate` request.
4.  **Processing:** The Node.js service routes the request through its intelligence pipeline (see Chapter 3).
5.  **Response:** A standardized JSON array of questions is returned to Moodle.
6.  **Persistence:** Moodle validates the response and stores the questions in the `classengage_questions` table, linked to the specific session.

**[FIGURE 2.2: Entity Relationship Diagram (ERD) for mdl_classengage]**
_Description: A detailed schema diagram showing custom tables: mdl_classengage_sessions, mdl_classengage_questions, mdl_classengage_responses, and mdl_classengage_slides. Show the foreign keys linking them to the core Moodle mdl_user and mdl_course tables._

2.4. User Roles and Capabilities
Access control is enforced within the Moodle layer. The "Teacher" role holds the `mod/classengage:managequestions` capability, authorizing them to trigger the NLP generation process. The NLP service itself is secured via an API Key mechanism (`x-api-key` header), ensuring that only authorized Moodle instances can consume the generation resources.

CHAPTER 3. CORE MODULE: CONTENT MANAGEMENT & AI

3.1. Content Management Subsystem
While the architecture has shifted to microservices, the entry point remains the Content Management subsystem within Moodle. The `slide_processor` component in PHP serves as the gateway. It handles file validation (MIME type checks, size limits) and initial text extraction. Ideally, this subsystem now focuses on _preparation_ rather than _generation_. It acts as a data sanitizer, ensuring that the text sent to the NLP microservice is clean, UTF-8 encoded, and devoid of binary artifacts.

**[FIGURE 3.1: Slide Upload and Parsing Workflow]**
_Description: A flowchart showing the journey of a file: Instructor Uploads PDF -> PHP validates file -> File sent to Python Service -> pypdf/unstructured extracts text -> Text cleaning -> Ready for Prompting._

3.2. The Provider Abstraction Layer
The heart of the new Intelligence Layer is the Provider Abstraction System. This architectural component allows the `nlp-question-generator` service to remain "model agnostic."

Referencing the internal system design (`nlp-question-generator/providers/`), the system defines a `ProviderInterface` that dictates the contract for all AI interactions. Whether the backing model is Google's Gemini, OpenAI's GPT-4, or a locally hosted Llama 3 model via Ollama, the interface remains consistent. This abstraction provides two critical benefits:

1.  **Fault Tolerance:** If a primary provider (e.g., OpenAI) experiences downtime, the `ProviderManager` can automatically failover to a secondary provider (e.g., Anthropic Claude), ensuring uninterrupted service.
2.  **Cost Optimization:** The `SmartRouter` component can dynamically route requests to different models based on complexity and cost. For example, simple bloom's taxonomy classification tasks might be routed to a faster, cheaper model (e.g., Gemini Flash), while complex reasoning tasks are sent to a more capable model (e.g., GPT-4o).

**[FIGURE 3.2: AI Provider Factory Pattern Class Diagram]**
_Description: A UML Class diagram showing the ProviderInterface (Abstract Base Class) and the concrete implementations: OpenAIProvider, GeminiProvider, ClaudeProvider. Show how the ProviderManager selects one based on configuration._

3.3. Prompt Engineering and Quality Control
The generation of high-quality educational content requires more than a simple API call. The service implements a sophisticated "Quality Enhancement Pipeline" comprising three distinct stages:

1.  **Context Construction & Prompt Chaining:** The system does not simply ask for questions. It constructs a rich context prompt that includes the source text, specific instruction sets for Bloom's Taxonomy levels (Remember, Understand, Apply, Analyze), and Chain-of-Thought (CoT) reasoning requirements. This forces the AI to "think" about the pedagogical value of a question before generating it.
2.  **Generation & Parsing:** The AI generates the content, which is then passed to a `safeJSONParse` utility. This utility is resilient to the common "hallucinations" of LLMs, such as including markdown formatting or conversational text in a JSON response. It attempts to repair malformed JSON before rejecting the output.
3.  **Post-Processing & Enhancement:**
    - **Quality Scoring (`QualityScorer`):** An internal heuristic engine evaluates the generated questions. It checks for distractor quality (ensuring incorrect answers are plausible) and stem clarity.
    - **Deduplication (`Deduplicator`):** A semantic similarity check removes questions that are too similar to each other, ensuring a diverse quiz set.
    - **Difficulty Balancing (`DifficultyBalancer`):** The system ensures a distribution of difficulty levels, preventing a quiz from being entirely too easy or too hard.

**[FIGURE 3.3: The 'Quality Enhancement' Generation Pipeline]**
_Description: A sequence diagram showing the advanced logic: Raw Text + Prompt -> LLM -> LLM Output -> Validator (Check JSON format) -> If Valid -> Content Filter (Check pedagogical value) -> If Invalid -> Retry Loop (Self-Correction Prompt) -> Final Output -> Moodle Question Bank._

3.4. Resilience and Performance
To support enterprise-grade reliability, the NLP service incorporates several advanced engineering features:

- **Asynchronous Job Queues:** For large documents that require significant processing time, the system utilizes an in-memory `JobQueue` (or Redis-backed queue in production). The Moodle client receives a Job ID immediately (`202 Accepted`) and polls the `/api/jobs/:id/status` endpoint. This prevents HTTP timeouts during long generation cycles.
- **Semantic Caching:** A SQLite-based semantic cache stores generated questions indexed by a hash of the input text and configuration parameters. If an instructor re-uploads the same slide deck, the system serves the cached questions instantly, eliminating API costs and latency.
- **Rate Limiting:** To protect the potentially expensive AI provider quotas, the service implements token bucket rate limiting at the API gateway level, ensuring fair usage across different courses.
