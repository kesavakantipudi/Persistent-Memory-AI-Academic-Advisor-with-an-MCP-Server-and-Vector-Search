# Camera-Only Script (No Practical Demo)

## 2-3 Minute Version

Hi everyone.
Today I am presenting my project: Persistent-Memory AI Academic Advisor using an MCP server and vector search.

The core problem I solved is that large language models have limited context windows.
When conversations become long, the model can lose important older details.
For an academic advisor, this is a serious issue, because students expect continuity, personalization, and long-term guidance.

My solution is based on the MCP architecture: Memory, Control, and Process.
In this design, the LLM is the Process unit.
The Control layer decides when to call tools.
The Memory layer is external and persistent.

I implemented a hybrid memory system.
For structured and transactional data, I used SQLite with SQLAlchemy.
This stores conversation history, user preferences, and milestones.
For semantic retrieval, I used ChromaDB.
This allows the advisor to retrieve relevant information by meaning, not only by exact keywords.

I defined strong schemas using Pydantic v2.
The required models are Conversation, UserPreferences, and Milestone.
This improves reliability by validating data before storage.

The MCP server exposes three core tools.
First, memory_write to persist memory.
Second, memory_read to retrieve structured records.
Third, memory_retrieve_by_context to perform semantic search.

I also designed the solution for practical deployment.
The full application is containerized with Docker and orchestrated with docker-compose.
The server has a health check endpoint, and configuration is externalized using environment variables.

For submission readiness, I included all required artifacts:
docker-compose configuration, Dockerfile, .env.example, source code, submission.json, README, and architecture diagram.

In summary, this project demonstrates a robust long-term memory backend for an AI academic advisor.
It supports persistent personalization, structured memory operations, and context-aware retrieval.
This creates a more reliable and student-specific advising experience over multiple sessions.

Thank you.

## 60-Second Short Version

Hi everyone.
My project is a Persistent-Memory AI Academic Advisor built with MCP architecture.

The key problem is that LLMs forget earlier context in long conversations.
To solve this, I separated memory from the model.

I used SQLite with SQLAlchemy for structured data such as conversation turns, preferences, and milestones.
I used ChromaDB for semantic retrieval so the advisor can recall relevant past information by meaning.

The MCP server exposes three tools: memory_write, memory_read, and memory_retrieve_by_context.
Schemas are validated with Pydantic v2 for consistency.

The system is fully containerized with Docker and configured through environment variables for reproducibility.

Overall, this project enables long-term, context-aware, and personalized academic advising across sessions.
Thank you.
