CHAPTER 9. CONCLUSION & FUTURE WORK

9.1. Achievements
This Capstone project has successfully delivered `mod_classengage`, a production-ready Moodle Activity Module that bridges the gap between traditional Learning Management Systems and modern Student Response Systems (SRS).
*   **Unified Experience**: By integrating directly into Moodle, we have eliminated the need for external accounts and disjointed gradebooks.
*   **AI-Enhanced Workflow**: The successful integration of NLP microservices demonstrates that AI can be practically applied to reduce instructor workload in content generation.
*   **Hybrid Access**: The system uniquely supports both the Modern Web (via reactive SPA interfaces) and Legacy Hardware (via Clicker integration), ensuring equity of access.

9.2. Limitations
Despite the functional success, specific constraints remain:
*   **External AI Dependency**: The "AI Question Generation" feature relies on the availability and latency of the external NLP provider. A timeout in the API layer can currently stall the slide processing workflow.
*   **Polling Architecture**: While robust, the AJAX polling mechanism (1-second intervals) creates constant server load per active user. For extremely large cohorts (>1000), a WebSocket-based architecture would be more efficient.
*   **Clicker Hardware**: The current integration is software-agnostic but requires a "Clicker Hub" middleware to perform the actual radio frequency communication, which is outside the scope of this plugin.

9.3. Future Work (Capstone 3 Outlook)
The next phase of development will focus on refinement and real-world validation:
*   **User Trials**: Deploying the plugin in a live pilot course to gather qualitative feedback from instructors and students.
*   **Offline Mode**: Investigating PWA (Progressive Web App) capabilities to allow students to participate with intermittent connectivity.
*   **Advanced Analytics**: Expanding the analytics engine to provide longitudinal studies tracking student engagement trends across an entire semester.

9.4. Final Thoughts
`mod_classengage` proves that the Moodle architecture is sufficiently flexible to support high-performance, synchronous interactivity. It stands as a robust foundation for the future of in-class digital engagement.
