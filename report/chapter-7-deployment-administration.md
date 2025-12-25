CHAPTER 7. DEPLOYMENT AND ADMINISTRATION

7.1. Introduction
Deploying the `mod_classengage` ecosystem moves the system from a development artifact to a production-grade enterprise tool. Due to the Service-Oriented Architecture (SOA) adopted in this project, deployment is a two-stage process involving both the Moodle client plugin and the dedicated NLP Intelligence Service. This chapter details the dual deployment strategy, administrative configuration, and the rigorous data governance mechanisms that ensure the system is ready for institutional adoption.

7.2. Deployment Strategy
The system requires two distinct runtime environments: a PHP-based web server for Moodle and a Node.js runtime for the AI Microservice.

7.2.1. Part A: Moodle Plugin Installation
The Client Layer is distributed as a standard Moodle activity module.

1.  **File Deployment**: The package must be extracted to the `{moodle_root}/mod/classengage` directory.
2.  **Database Initialization**: Moodle's kernel automatically detects the new component upon visiting the "Notifications" page unless run via CLI. The `xmldb` manager reads `db/install.xml` and generates the seven core schema tables.
3.  **Verification**: Administrators should verify the installation at "Site administration > Plugins > Activity modules".

**[FIGURE 7.1: Deployment Topology Diagram]**
_Description: A deployment diagram showing the server layout: Node 1 (Web Server): Apache/Nginx + PHP + Moodle Code. Node 2 (App Server): Docker Container running the Python NLP Service. Node 3 (Data): MySQL Database + Redis Cache. External: Connections to OpenAI/Google Gemini APIs._

7.2.2. Part B: NLP Service Initialization
The Intelligence Layer (`nlp-question-generator`) operates as a standalone microservice. It utilizes a containerized approach for portability and ease of management.

**Option 1: Docker Deployment (Recommended)**
For enterprise environments, Docker provides a consistent runtime that isolates dependencies.

```bash
# 1. build the container
docker build -t nlp-service .

# 2. Run in background with environment injection
docker run -d \
  -p 3000:3000 \
  --env-file .env.production \
  --name classengage-nlp \
  nlp-service
```

This exposes the service on port 3000, which should be protected by a reverse proxy (Nginx) in a production setup.

**Option 2: Systemd Service (Linux Native)**
For bare-metal deployments, a Systemd unit ensures high availability and automatic restarts.

```ini
[Unit]
Description=ClassEngage NLP Service
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/classengage-nlp
ExecStart=/usr/bin/npm start
Restart=always
EnvironmentFile=/opt/classengage-nlp/.env

[Install]
WantedBy=multi-user.target
```

7.3. Environment Configuration
The NLP Service relies on a strict configuration manifest defined in a `.env` file. This separates code from configuration, adhering to the 12-Factor App methodology.

7.3.1. API Keys and Providers
Security credentials for AI providers must be injected via environment variables. The system supports multiple concurrent providers features a fallback mechanism:

- `GEMINI_API_KEY`: Primary connector for Google's Gemini models.
- `OPENAI_API_KEY`: Connector for GPT-4o and GPT-3.5.
- `ANTHROPIC_API_KEY`: Connector for Claude 3.5 Sonnet.
- `DEFAULT_PROVIDER`: Defines the preferred model (e.g., `gemini`, `openai`, `anthropic`).

  7.3.2. Feature Flags & Operational Settings
  Administrators can tune the service behavior using feature flags:

- `SMART_ROUTING_ENABLED=true`: Activates the cost/performance routing engine.
- `QUEUE_ENABLED=true`: Enables the asynchronous job queue for processing large PDF/PPTX files.
- `CACHE_ENABLED=true`: Activates the SQLite semantic cache to reduce API costs.
- `SERVER_API_KEY`: A shared secret that **must** match the "NLP API Key" entered in the Moodle Plugin settings to authorize requests.

  7.4. Physical Clicker Integration Setup
  To bridge the gap between physical hardware and the Moodle software, the system specifically utilizes Moodle's native Web Services API.

1.  **Service Account**: A dedicated service user (`clicker_hub`) is created to represent the physical hub software.
2.  **Role Definition**: A custom "Clicker Hub Service" role is defined with specific capabilities: `mod/classengage:submitclicker` and `webservice/rest:use`.
3.  **Token Generation**: An access token is generated via "Manage tokens" for this user. The physical hub software uses this token to authenticate its bulk `submit_bulk_responses` calls.

7.5. Database Upgrade Path
Maintaining the plugin requires a robust schema migration strategy. The plugin leverages Moodle's upgrade API (`db/upgrade.php`) to handle version transitions without data loss.

- **Sequential Steps**: Each upgrade block (e.g., adding the `classengage_clicker_devices` table) is wrapped in a version check.
- **Savepoints**: The function `upgrade_mod_savepoint` ensures transactional integrity during schema changes.

  7.6. Privacy and GDPR Compliance
  In compliance with the General Data Protection Regulation (GDPR), `mod_classengage` implements the Moodle Privacy API.

- **Data Collection**: Explicitly declares storage of Student Responses and Device Mappings.
- **Export & Deletion**: Fully supports "Right to Access" via `export_user_data()` and "Right to be Forgotten" via `delete_data_for_user()`, ensuring no orphan records remain after user deletion.

  7.7. Summary
  By decoupling the AI logic into a manageable microservice and adhering to strict Moodle standards for the client plugin, `mod_classengage` achieves a balance of cutting-edge intelligence and enterprise stability.
