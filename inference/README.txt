1. What does the CSA CCoP require for incident response reporting?
2. Does ISO 9001 require documented approval for IT system changes?
3. How often should user access rights be reviewed according to best practices?
4. What steps should be taken immediately after detecting a cybersecurity incident?
5. Does ISO 27001 require an asset inventory?
6. Does CCoP require logging of all administrative activities?
7. Does ISO 27001 require an incident response plan?

# AI Policy Chatbot - LLM Pipeline Documentation

## Overview
This AI Policy Chatbot uses a Retrieval-Augmented Generation (RAG) pipeline that combines document processing, vector embeddings, and local language model inference to answer questions about uploaded policy documents.

## Pipeline Architecture

[Document Upload] -> [Text Extraction] -> [Chunking] -> [Embeddings] -> [Vector Store] -> [Retrieval] -> [LLM Inference] -> [Response]

## Step-by-Step Pipeline Process

### 1. APPLICATION STARTUP
Starting AI Policy Chatbot...
|- Load GPT4All model (gpt4all-falcon.Q4_0.gguf)
|- Initialize LangChain GPT4All wrapper
|- Initialize SentenceTransformer embeddings (all-MiniLM-L6-v2)
|- Set vectorstore and qa_chain to None
'- Launch Gradio interface

Components Initialized:
- GPT4All LLM: Local language model for inference
- CustomEmbeddings: SentenceTransformer for text vectorization
- LangChain Wrapper: Bridge between GPT4All and LangChain
- Global Variables: vectorstore, qa_chain (initially None)

### 2. DOCUMENT UPLOAD PHASE
User Action: Drag & drop PDF/DOCX files
|- Files saved to /data directory
|- Display upload confirmation
'- Status: "Click 'Process Documents' to enable RAG search"

File Handling:
- Multiple file support (PDF/DOCX)
- Files copied to data directory
- Persist until manually deleted
- No processing yet - just storage

### 3. DOCUMENT PROCESSING PHASE (Process Documents Button)
STARTING FRESH DOCUMENT PROCESSING
|- Delete old ChromaDB database (force fresh start)
|- Scan /data directory for PDF/DOCX files
|- Text Extraction:
|   |- PDF: PyPDF2 (up to 20 pages, 15,000 chars)
|   '- DOCX: python-docx (up to 20 paragraphs, 2,000 chars)
|- Text Chunking:
|   |- RecursiveCharacterTextSplitter
|   |- Chunk size: 1,000 characters
|   |- Overlap: 100 characters
|   '- Creates LangChain Document objects with metadata
|- Vector Embeddings:
|   |- SentenceTransformer processes all chunks
|   |- Convert text to 384-dimensional vectors
|   '- Batch processing for efficiency
|- ChromaDB Vector Store:
|   |- Create Chroma.from_documents()
|   |- Store embeddings in /data/chroma_db
|   '- Collection name: "policy_docs"
'- RAG Chain Setup:
    |- RetrievalQA.from_chain_type()
    |- Chain type: "stuff"
    '- Retriever: k=2 (top 2 matches)

Key Technical Details:
- Text Extraction: Comprehensive extraction from large documents
- Chunking Strategy: Overlapping chunks preserve context across boundaries
- Embedding Model: all-MiniLM-L6-v2 (384-dim, CPU-optimized)
- Vector Store: ChromaDB with persistence
- Metadata: Source filename and document type stored

### 4. QUERY PROCESSING PHASE
User Query: "What does section 9 say about logging?"
|- Check vector store status (document count)
|- Similarity Search:
|   |- Convert query to embedding vector
|   |- ChromaDB.similarity_search(query, k=8)
|   '- Retrieve top 8 most similar chunks
|- Content Filtering:
|   |- Skip document metadata (version history, copyright)
|   |- Skip table of contents with dots
|   |- KEEP numbered sections (6.1, 9.2.1, etc.)
|   '- Require substantial content (>150 chars)
|- Context Assembly:
|   |- Combine top 3 filtered chunks
|   |- 800 chars per chunk = 2,400 total context
|   '- Add source metadata for each chunk
'- LLM Inference Ready

Search & Retrieval Logic:
- Embedding Query: User question -> 384-dim vector
- Similarity Matching: Cosine similarity against stored vectors
- Smart Filtering: Preserve section content, remove noise
- Multi-Source Context: Combine relevant chunks from different documents

### 5. LLM INFERENCE PHASE
LLM Processing:
|- Prompt Construction:
|   |- System instruction: "Based on document content below..."
|   |- Document context: Combined chunks (2,000 chars)
|   |- User question: Original query
|   '- Instructions: "Be specific, include section numbers"
|- GPT4All Generation:
|   |- Local CPU inference
|   |- max_tokens: 200
|   |- Processing time: 10-30 seconds
|   '- Generate response text
'- Source Attribution:
    |- Primary source: Best matching document
    |- Additional sources: Other relevant documents
    '- Format with markdown

Inference Details:
- Model: GPT4All Falcon Q4_0 quantized
- Hardware: CPU-only inference
- Context Window: ~2,000 characters of relevant content
- Response Length: Up to 200 tokens
- Processing: Sequential token generation

### 6. RESPONSE ASSEMBLY & OUTPUT
Response Generation:
|- LLM Response: Generated answer text
|- Source Attribution:
|   |- "Source Document: CCOP2.0_2022.pdf"
|   '- "Additional relevant sources: ISO27001_2022.pdf"
|- Gradio Display:
|   |- User message added to chat history
|   |- Assistant response with sources
|   '- Copy button enabled
'- Debug Logging:
    |- Query processing time
    |- Documents retrieved and filtered
    |- Context used and LLM response
    '- Complete pipeline status

## RAG Pipeline Components Deep Dive

### Vector Database (ChromaDB)
ChromaDB Structure:
|- Collection: "policy_docs"
|- Storage: /data/chroma_db/
|- Embeddings: 384-dimensional vectors
|- Metadata: {source: filename, type: pdf/docx}
|- Persistence: Survives app restarts
'- Operations: similarity_search(), count(), from_documents()

### LangChain Integration
LangChain Components:
|- GPT4AllLLM: Custom wrapper for local model
|- CustomEmbeddings: SentenceTransformer integration
|- RetrievalQA: Question-answering chain
|- RecursiveCharacterTextSplitter: Intelligent chunking
'- Document: Text + metadata container

### Document Processing Strategy
Processing Optimization:
|- PDF: 20 pages max, 15,000 characters
|- DOCX: 20 paragraphs max, 2,000 characters  
|- Chunking: 1,000 chars with 100 overlap
|- Filtering: Remove headers, keep sections
'- Caching: Embedding cache for repeated queries

## Performance Characteristics

### Speed Benchmarks
- Document Processing: 5-15 seconds (depends on file size)
- Query Embedding: 0.5-1 second
- Vector Search: 1-3 seconds
- LLM Inference: 10-30 seconds (CPU bottleneck)
- Total Query Time: 12-35 seconds

### Memory Usage
- Model Loading: ~2-4 GB RAM (GPT4All)
- Embeddings: ~100-500 MB (SentenceTransformer)
- Vector Store: ~10-100 MB (depends on document count)
- Total: ~3-5 GB RAM for typical usage

### Scalability Limits
- Documents: Tested up to 64-page PDFs
- Vector Store: Thousands of chunks supported
- Concurrent Users: Single user (local deployment)
- Hardware: CPU-only, no GPU required

## File Structure
Project/
|- src/app.py                 # Main application
|- models/                    # GPT4All model files
|   '- gpt4all-falcon.Q4_0.gguf
|- data/                      # Document storage
|   |- uploaded_files.pdf     # User uploads
|   '- chroma_db/             # Vector database
'- venv/                      # Python environment

## Error Handling & Debugging

### Debug Output Examples
NEW QUERY: What does section 9 say?
VECTOR STORE STATUS: 43 documents indexed
SEARCHING for similar documents...
FOUND 5 MATCHING DOCUMENTS
DOCUMENT 1: Source: ISO27001_2022.pdf
USING COMBINED CONTEXT FROM 3 SOURCES
PROMPT TO LLM (first 400 chars)...
LLM RESPONSE: [Generated answer with sources]

### Common Issues & Solutions
- Empty responses: Check document processing success
- Generic answers: Verify relevant content in vector store
- Slow performance: Normal for CPU inference (10-30s)
- Memory errors: Reduce document size or chunk count

## Technical Dependencies
Core Libraries:
|- gradio: Web interface
|- gpt4all: Local LLM inference
|- langchain: RAG framework
|- sentence-transformers: Embeddings
|- chromadb: Vector database
|- PyPDF2: PDF processing
|- python-docx: DOCX processing
'- numpy: Numerical operations

## Code Architecture

### Main Components

1. GPT4AllLLM Class
   - Custom LangChain wrapper for GPT4All
   - Handles prompt truncation for speed (400 chars max)
   - Token generation: 40 tokens minimum for ultra-fast responses
   - CPU-only inference with local model

2. CustomEmbeddings Class
   - SentenceTransformer integration (all-MiniLM-L6-v2)
   - Embedding caching for repeated queries
   - Batch processing for efficiency (batch_size=32)
   - 384-dimensional vector output

3. Document Processing Functions
   - extract_text_from_pdf(): PyPDF2 with 20-page/15000-char limits
   - extract_text_from_docx(): python-docx with 20-paragraph/2000-char limits
   - RecursiveCharacterTextSplitter: 1000-char chunks, 100-char overlap

4. Chat Function
   - Query processing and vector similarity search
   - Smart content filtering (remove headers, keep sections)
   - Multi-document context assembly (2000 chars total)
   - LLM inference with source attribution

5. Gradio Interface
   - Dark mode CSS styling
   - Multiple file upload support
   - Real-time chat with copy functionality
   - Document processing status display

### Key Design Decisions

1. Local-First Architecture
   - No external API dependencies
   - Privacy-preserving document processing
   - Offline capability for sensitive documents

2. Speed Optimizations
   - Aggressive prompt truncation (400 chars)
   - Minimal token generation (40 tokens)
   - Embedding caching for repeated queries
   - Forced database refresh to prevent stale data

3. Document Processing Strategy
   - Large document support (64+ pages)
   - Section-aware content filtering
   - Metadata preservation for source attribution
   - Overlap chunking for context continuity

4. RAG Implementation
   - Multi-document context assembly
   - Smart content filtering
   - Source document attribution
   - Comprehensive debug logging

This pipeline provides a complete end-to-end solution for document-based question answering using local, privacy-preserving AI components.

## Configuration Options

### Environment Variables
- GPT4ALL_MODEL_FILE: Model filename (default: gpt4all-falcon.Q4_0.gguf)
- GPT4ALL_MODEL_DIR: Model directory (default: ./models)

### Tunable Parameters
- max_pages: PDF page processing limit (default: 20)
- max_chars: Character extraction limit (default: 15000 for PDF, 2000 for DOCX)
- chunk_size: Text chunk size (default: 1000)
- chunk_overlap: Chunk overlap size (default: 100)
- k: Number of similar documents to retrieve (default: 8)
- max_tokens: LLM response length (default: 200)
- context_limit: Combined context size (default: 2000)

### Performance Tuning
- Reduce max_tokens for faster responses (trade-off: shorter answers)
- Increase chunk_size for better context (trade-off: fewer chunks)
- Adjust k value for retrieval quality vs speed
- Modify embedding batch_size for memory optimization
