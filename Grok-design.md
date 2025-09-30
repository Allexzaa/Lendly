### Frontend/Backend Details

Based on the provided design, I'll outline the high-level architecture for the frontend and backend. Since this app needs to run on a local server, I'll prioritize lightweight, open-source, and locally runnable technologies to avoid cloud dependencies. The app will be a full-stack web application with a chat-based UI for loan officers.

#### Backend Details
- **Framework**: FastAPI (Python-based, async, easy to set up APIs for ingestion, querying, and RAG). It's lightweight and runs locally via Uvicorn server.
- **Key Libraries/Components**:
  - **PDF Handling**: PyMuPDF (fitz) or pdfplumber for extraction and OCR (handles text/structure robustly; fall back to Tesseract if needed for scanned PDFs).
  - **Text Processing**: NLTK or spaCy for cleaning and chunking text.
  - **Embeddings**: Hugging Face Sentence Transformers (e.g., 'all-MiniLM-L6-v2') for generating vector embeddings locally (no API keys needed).
  - **Vector Database**: FAISS (Facebook AI Similarity Search) for local vector storage and search. It's efficient, runs on CPU/GPU, and supports metadata filtering. Alternatively, Chroma for simplicity if FAISS setup is complex.
  - **Generative AI/RAG**: LangChain for orchestrating RAG pipelines (integrates embeddings, vector search, and LLMs). Use local LLMs via Ollama (e.g., Llama 2 or Mistral) for generation to keep everything on-device.
  - **Storage**: SQLite for metadata and feedback storage (simple local DB). File system for original PDFs (e.g., in a `./uploads` directory).
  - **Orchestration**: Custom endpoints for ingestion, query processing, RAG retrieval, and feedback. Use Pydantic for data models (e.g., BuyerProfile JSON).
  - **Security/Local Setup**: No auth needed initially (local only), but add basic API keys later. Run on localhost:8000.
- **Data Flow**: PDFs uploaded via API → Extract/clean/chunk → Embed → Store in FAISS with metadata → Chat query → Embed query → Retrieve/filter/score → Generate response via LLM.

#### Frontend Details
- **Framework**: Streamlit (Python-based, ideal for quick local prototyping of chat UIs with minimal JS). If more advanced interactivity is needed, switch to React.js with a simple HTML/JS setup served via FastAPI.
- **Key Components**:
  - **UI Elements**: Chat interface (Streamlit's st.chat_message for conversational flow), file uploader for PDFs, forms for feedback (e.g., thumbs up/down + comments).
  - **Integration**: Use Streamlit's session state for chat history. Call backend APIs via requests library or Streamlit's built-in API calls.
  - **Display**: Render recommendations as cards/tables with explanations, top 3-5 matches, and links to original PDFs.
  - **Hosting**: Run locally via `streamlit run app.py` on localhost:8501, proxy to backend if needed.
- **Why This Stack?**: Fully local, no cloud costs, easy to test iteratively. Total setup: Python 3.10+, pip install requirements (fastapi, uvicorn, sentence-transformers, faiss-cpu, langchain, ollama, streamlit, etc.).

Now, I'll break the app into manageable phases aligned with the feature breakdown. Each phase builds on the previous, is testable independently, and includes:
- **Objectives**: What to build.
- **Test Criteria**: How to verify it works before proceeding.
- **AI Prompt**: A ready-to-use prompt you can feed to an AI (e.g., Grok or similar) to generate the code for that phase. The prompt assumes the AI can output code/files.

### Phase 1: Document Ingestion & Storage
**Objectives**: Build backend API for uploading PDFs, storing originals, and extracting raw text. Focus on robust PDF handling.
**Test Criteria**: Upload a sample PDF via API (e.g., using curl or Postman), verify file is stored in `./uploads`, and extracted text is returned/saved to a text file. Check OCR on a scanned PDF sample.

**AI Prompt**:
"Act as a senior Python developer. Build Phase 1 of a local loan program recommendation app using FastAPI. Create an API endpoint '/upload-pdf' that accepts a PDF file upload, stores the original in './uploads' directory, extracts raw text using PyMuPDF (handle OCR if needed with Tesseract), and saves the text to './extracted/{filename}.txt'. Return the extracted text in the response. Include error handling for invalid PDFs. Provide the full code in a single 'app.py' file, including requirements.txt for dependencies. Make it runnable with uvicorn app:app --reload."

### Phase 2: Document Processing & Embedding
**Objectives**: Add text cleaning, chunking, embedding generation, and metadata storage. Integrate with Phase 1 output.
**Test Criteria**: Feed extracted text from Phase 1 into a new API endpoint, verify cleaned/chunked text, generated embeddings (as lists), and metadata (e.g., JSON with FICO, LTV placeholders) are stored in SQLite. Test with sample text chunks.

**AI Prompt**:
"Act as a senior Python developer. Build Phase 2 on top of Phase 1 code for the loan app. Add an API endpoint '/process-document' that takes extracted text (from Phase 1), cleans it using NLTK (remove noise, normalize), splits into chunks (e.g., 512 tokens), generates embeddings using Sentence Transformers 'all-MiniLM-L6-v2', and stores chunks + embeddings + metadata (e.g., program attributes like FICO, LTV as JSON) in a local SQLite DB. Use Pydantic for models. Update 'app.py' with this, and include tests for chunking/embedding in a separate 'test_phase2.py' script."

### Phase 3: Knowledge Base / Vector Database
**Objectives**: Set up FAISS for storing embeddings and metadata. Add indexing and basic vector search.
**Test Criteria**: Use an API to index embeddings from Phase 2, then query with a sample embedding. Verify top-k results return chunks with metadata. Test filtering (e.g., by FICO > 700).

**AI Prompt**:
"Act as a senior Python developer. Build Phase 3 integrating with Phases 1-2. Use FAISS to create a local vector index. Add API '/index-documents' to add embeddings and metadata from Phase 2 to FAISS (store metadata separately in dict or SQLite). Add '/search-vectors' endpoint for querying with an embedding, returning top-5 chunks with metadata filters (e.g., query param for FICO min). Handle saving/loading FAISS index to disk. Update 'app.py' and provide a test script 'test_phase3.py' to index sample data and search."

### Phase 4: User Interface (UI) & Query Processing
**Objectives**: Build frontend chat UI and backend for converting user input to buyer profile JSON and query embedding.
**Test Criteria**: Run the frontend, chat a sample query (e.g., "Buyer with 720 FICO, 20% down"), verify backend generates structured JSON profile and embedding. Test chat persistence.

**AI Prompt**:
"Act as a senior full-stack developer. Build Phase 4: Create a Streamlit frontend 'frontend.py' for a chat UI that connects to the FastAPI backend. The chat takes user input, sends to backend endpoint '/process-query' which uses a local LLM via Ollama (e.g., Llama2) to convert conversational input to structured JSON buyer profile (e.g., {fico: int, ltv: float, ...}). Then generate embedding for the profile. Return profile and embedding to frontend for display. Update backend 'app.py' with the new endpoint. Include setup for Ollama. Provide test: Run frontend, input query, check JSON output."

### Phase 5: Retrieval-Augmented Generation (RAG) System
**Objectives**: Integrate vector search with scoring/filtering and RAG generation using retrieved chunks.
**Test Criteria**: From a buyer profile embedding (Phase 4), retrieve candidates, apply filters (e.g., hard rules on LTV), score/rank (custom logic, e.g., cosine + metadata match), then generate response via LLM. Test end-to-end with sample data.

**AI Prompt**:
"Act as a senior Python developer. Build Phase 5 RAG system on previous phases. Add backend endpoint '/rag-recommend' that takes buyer profile embedding, retrieves from FAISS (Phase 3) with metadata filters, applies custom scoring (e.g., similarity + rule-based weights for FICO/LTV), ranks top-5, then uses LangChain + Ollama LLM to generate human-readable recommendations/explanations from context. Integrate with Phase 4. Update 'app.py' and add 'test_phase5.py' for E2E test with mock data."

### Phase 6: Recommendation & Explanation
**Objectives**: Enhance UI to display recommendations, explanations, and collect feedback. Store feedback in DB.
**Test Criteria**: In chat UI, show top matches as formatted output, allow feedback (confirm/reject + comments), verify stored in SQLite. Test feedback loop.

**AI Prompt**:
"Act as a senior full-stack developer. Build Phase 6: Update Streamlit frontend to display RAG output (Phase 5) as cards/tables with explanations. Add feedback buttons/forms in chat, send to backend '/feedback' endpoint which stores in SQLite (case ID, feedback). Format LLM output nicely. Update 'app.py' and 'frontend.py'. Provide test: Simulate chat, give feedback, query DB to verify storage."

### Phase 7: Memory & Case History (Enhanced Session Management)
**Objectives**: Add storage for past interactions, embed buyer profiles for similarity search in a separate FAISS index.
**Test Criteria**: After a session, save history to DB/FAISS. Query similar past cases (e.g., "Show similar buyers"). Test auditing by listing histories.

**AI Prompt**:
"Act as a senior Python developer. Build Phase 7: Add backend '/save-history' to store full case (profile, matches, feedback) in SQLite and embed profile in a separate FAISS 'memory_index'. Add '/search-memory' for similarity search on past profiles, returning cross-references. Integrate into Phase 6 feedback flow and add UI button in Streamlit for 'View Similar Cases'. Update all files. Provide 'test_phase7.py' for saving and searching history."