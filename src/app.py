"""
Main entry point for the AI Policy Chatbot prototype using Gradio and GPT4All.
"""
import gradio as gr
from gpt4all import GPT4All
import os
import numpy as np
from sentence_transformers import SentenceTransformer
import PyPDF2
import pickle
import shutil
import tempfile
import time
import re

# Add docx support
try:
    from docx import Document as DocxDocument
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    print("python-docx not installed. DOCX files won't be supported.")
# LangChain imports
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document
from langchain.embeddings.base import Embeddings
from langchain_community.vectorstores import Chroma
from langchain.chains import RetrievalQA
from langchain.llms.base import LLM
from typing import List, Optional, Any

"""
Path to your downloaded GPT4All model weights (.gguf or .bin file)
The latest gpt4all expects model_path to be the directory containing the model, not the file itself. For GGUF format, use the .gguf filename.
"""
MODEL_FILE = os.getenv("GPT4ALL_MODEL_FILE", "gpt4all-falcon.Q4_0.gguf")
MODEL_DIR = os.getenv("GPT4ALL_MODEL_DIR", "./models")

# Custom LangChain wrapper for GPT4All
class GPT4AllLLM(LLM):
    """Custom LangChain wrapper for GPT4All"""
    
    def __init__(self, model_path: str, model_name: str, **kwargs):
        super().__init__(**kwargs)
        object.__setattr__(self, '_gpt4all_instance', GPT4All(model_name=model_name, model_path=model_path))
    
    def _call(self, prompt: str, stop: Optional[List[str]] = None, run_manager: Optional[Any] = None) -> str:
        max_prompt_length = 400
        if len(prompt) > max_prompt_length:
            prompt = prompt[:max_prompt_length] + "..."
        response = self._gpt4all_instance.generate(prompt, max_tokens=40)
        return response
    
    @property
    def _llm_type(self) -> str:
        return "gpt4all"

# Custom embeddings class using SentenceTransformers with optimizations
class CustomEmbeddings(Embeddings):
    """Optimized embeddings for 100+ page documents with caching and batch processing"""
    
    def __init__(self):
        # Use faster model optimized for retrieval
        self.model = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')
        # Larger cache for 100+ pages
        self._embedding_cache = {}
        self.max_cache_size = 10000  # Cache up to 10k embeddings
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        # Large batch processing for speed
        print(f"🧠 Embedding {len(texts)} documents in batches...")
        
        # Check cache first
        cached_embeddings = []
        uncached_texts = []
        uncached_indices = []
        
        for i, text in enumerate(texts):
            if text in self._embedding_cache:
                cached_embeddings.append((i, self._embedding_cache[text]))
            else:
                uncached_texts.append(text)
                uncached_indices.append(i)
        
        print(f"📊 Cache hits: {len(cached_embeddings)}, New embeddings needed: {len(uncached_texts)}")
        
        # Embed uncached texts
        if uncached_texts:
            # Use larger batch size for speed
            new_embeddings = self.model.encode(
                uncached_texts, 
                batch_size=64,           # Larger batch for speed
                show_progress_bar=True,
                convert_to_tensor=False
            )
            
            # Cache new embeddings (with size limit)
            for text, embedding in zip(uncached_texts, new_embeddings):
                if len(self._embedding_cache) < self.max_cache_size:
                    self._embedding_cache[text] = embedding.tolist()
        
        # Combine cached and new embeddings in correct order
        all_embeddings = [None] * len(texts)
        
        # Add cached embeddings
        for i, embedding in cached_embeddings:
            all_embeddings[i] = embedding
            
        # Add new embeddings
        if uncached_texts:
            for idx, embedding in zip(uncached_indices, new_embeddings):
                all_embeddings[idx] = embedding.tolist()
        
        return all_embeddings
    
    def embed_query(self, text: str) -> List[float]:
        # Check cache first for fast repeated queries
        if text in self._embedding_cache:
            return self._embedding_cache[text]
        
        embedding = self.model.encode([text], show_progress_bar=False)
        result = embedding[0].tolist()
        
        # Cache the result (with size limit)
        if len(self._embedding_cache) < self.max_cache_size:
            self._embedding_cache[text] = result
        
        return result

# Load the GPT4All model
print("Loading GPT4All model...")
llm = GPT4All(model_name=MODEL_FILE, model_path=MODEL_DIR, n_threads=os.cpu_count())
print("GPT4All model loaded successfully!")

# Initialize LangChain components
print("Initializing LangChain components...")
langchain_llm = GPT4AllLLM(model_path=MODEL_DIR, model_name=MODEL_FILE)
print("LangChain GPT4All wrapper created!")
embeddings = CustomEmbeddings()
print("Custom embeddings initialized!")

vectorstore = None
qa_chain = None

print("💡 Upload and process documents to enable RAG")

def extract_text_from_docx(docx_path):
    """Extract text from DOCX file (COMPREHENSIVE - FULL DOCUMENT)"""
    text = ""
    try:
        if DOCX_AVAILABLE:
            doc = DocxDocument(docx_path)
            # Process ALL paragraphs for full coverage
            print(f"📄 Processing {len(doc.paragraphs)} paragraphs from DOCX...")
            for para in doc.paragraphs:
                if para.text.strip():
                    text += para.text + "\n"
            print(f"📊 Extracted {len(text)} characters from DOCX")
    except Exception as e:
        print(f"Error reading DOCX {docx_path}: {e}")
    return text

def extract_text_from_pdf(pdf_path):
    """Extract text from PDF using PyPDF2 (COMPREHENSIVE - FULL DOCUMENT)"""
    text = ""
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            # Process ALL pages for complete coverage
            max_pages = len(pdf_reader.pages)
            print(f"📄 Processing ALL {max_pages} pages from PDF...")
            
            for i in range(max_pages):
                page_text = pdf_reader.pages[i].extract_text()
                if page_text:
                    # Clean up the text
                    cleaned_text = page_text.replace('\n\n', '\n').strip()
                    text += cleaned_text + "\n"
                    
                # Progress indicator for large documents
                if (i + 1) % 10 == 0:
                    print(f"📊 Processed {i+1}/{max_pages} pages...")
                    
            print(f"📊 Extracted {len(text)} characters from ALL {max_pages} pages")
    except Exception as e:
        print(f"Error reading PDF {pdf_path}: {e}")
    return text

def chunk_text(text, chunk_size=1000, overlap=200):
    """Split text into overlapping chunks"""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start = end - overlap
        if start >= len(text):
            break
    return chunks

def process_documents():
    """Process all documents in the data directory and create ChromaDB vector store with detailed logging"""
    global vectorstore, qa_chain
    
    print(f"\n{'='*60}")
    print("🔄 STARTING FRESH DOCUMENT PROCESSING")
    print(f"{'='*60}")
    
    data_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
    print(f"📁 Data directory: {data_dir}")
    
    if not os.path.exists(data_dir):
        print("❌ Data directory not found")
        return "Data directory not found"
    
    # FORCE DELETE old ChromaDB to ensure fresh processing
    persist_directory = os.path.join(data_dir, "chroma_db")
    if os.path.exists(persist_directory):
        print(f"🗑️ DELETING old vector database: {persist_directory}")
        try:
            shutil.rmtree(persist_directory)
            print("✅ Old database deleted")
        except Exception as e:
            print(f"⚠️ Error deleting old database: {e}")
    
    print(f"💾 ChromaDB directory: {persist_directory}")
    
    # Reset global variables
    vectorstore = None
    qa_chain = None
    
    # Load PDF and DOCX documents
    documents = []
    try:
        pdf_files = [f for f in os.listdir(data_dir) if f.endswith('.pdf')]
        docx_files = [f for f in os.listdir(data_dir) if f.endswith('.docx')]
    except Exception as e:
        print(f"❌ Error listing files: {e}")
        return f"Error accessing data directory: {e}"
    
    all_files = pdf_files + docx_files
    
    print(f"📄 Found files: {len(pdf_files)} PDF, {len(docx_files)} DOCX")
    for file in all_files:
        print(f"   - {file}")
    
    if not all_files:
        print("❌ No PDF or DOCX files found")
        return "No PDF or DOCX files found in data directory"
    
    print(f"\n🔍 EXTRACTING TEXT FROM {len(all_files)} FILES...")
    for file_name in all_files:
        print(f"\n📄 Processing: {file_name}")
        file_path = os.path.join(data_dir, file_name)
        
        try:
            if file_name.endswith('.pdf'):
                text = extract_text_from_pdf(file_path)
            elif file_name.endswith('.docx'):
                text = extract_text_from_docx(file_path)
            else:
                continue
            
            print(f"   📝 Extracted {len(text)} characters")
            print(f"   🔤 First 200 chars: {text[:200]}...")
            
            if text.strip():
                # Create LangChain Document with metadata
                doc = Document(
                    page_content=text,
                    metadata={"source": file_name, "type": "pdf" if file_name.endswith('.pdf') else "docx"}
                )
                documents.append(doc)
                print(f"   ✅ Document added to processing queue")
            else:
                print(f"   ❌ No text extracted from {file_name}")
        except Exception as e:
            print(f"   ❌ Error processing {file_name}: {e}")
    
    if not documents:
        print("❌ No valid content extracted from any files")
        return "No valid content found in uploaded files"
    
    print(f"\n✂️ SPLITTING {len(documents)} DOCUMENTS INTO CHUNKS...")
    # Optimized chunking for complete document coverage
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""]  # Better splitting points
    )
    splits = text_splitter.split_documents(documents)
    print(f"✅ Created {len(splits)} text chunks (optimized for complete coverage)")
    
    # Show sample chunks with size info
    total_chars = sum(len(chunk.page_content) for chunk in splits)
    avg_chunk_size = total_chars / len(splits) if splits else 0
    print(f"📊 Total content: {total_chars:,} characters, Average chunk: {avg_chunk_size:.0f} chars")
    
    # Show first and last few chunks to verify complete coverage
    for i, chunk in enumerate(splits[:2]):  # Show first 2 chunks
        print(f"\n📄 CHUNK {i+1} (from {chunk.metadata['source']}) - {len(chunk.page_content)} chars:")
        print(f"   {chunk.page_content[:150]}...")
    
    if len(splits) > 4:
        print(f"\n📄 ... ({len(splits)-4} chunks in between) ...")
        for i, chunk in enumerate(splits[-2:], len(splits)-1):  # Show last 2 chunks
            print(f"\n📄 CHUNK {i} (from {chunk.metadata['source']}) - {len(chunk.page_content)} chars:")
            print(f"   {chunk.page_content[:150]}...")
    
    # Create ChromaDB vector store with optimized settings for speed
    try:
        print("🚀 Using batch embedding for speed...")
        vectorstore = Chroma.from_documents(
            documents=splits,
            embedding=embeddings,
            persist_directory=persist_directory,
            collection_name="policy_docs"
        )
        print("✅ Vector store created successfully")
        
        # Create index for faster retrieval
        print("🔧 Optimizing vector store for fast retrieval...")
        vectorstore.persist()  # Ensure persistence
        
    except Exception as e:
        print(f"❌ Error creating vector store: {e}")
        return f"Error creating vector store: {e}"
    
    # Verify vector store creation
    try:
        count = vectorstore._collection.count()
        print(f"✅ Vector store created with {count} embeddings")
    except Exception as e:
        print(f"⚠️ Could not verify vector store count: {e}")
    
    # Create optimized RetrievalQA chain for fast responses
    print(f"🔗 SETTING UP FAST RAG CHAIN...")
    try:
        qa_chain = RetrievalQA.from_chain_type(
            llm=langchain_llm,
            chain_type="stuff",
            retriever=vectorstore.as_retriever(
                search_type="mmr",
                search_kwargs={
                    "k": 6,
                    "fetch_k": 32,
                    "lambda_mult": 0.7
                }
            ),
            return_source_documents=True
        )
        print("✅ Optimized RAG chain created successfully")
    except Exception as e:
        print(f"❌ Error creating RAG chain: {e}")
        return f"Error creating RAG chain: {e}"
    
    print(f"✅ RAG SYSTEM READY!")
    print(f"{'='*60}\n")
    
    result = f"✅ Processed {len(all_files)} files → {len(splits)} chunks → Fresh ChromaDB ready!"
    print(f"📊 FINAL STATUS: {result}")
    return result

def chat(query, history):
    """Ultra-fast chat function with comprehensive RAG debugging"""
    global qa_chain, vectorstore
    
    print(f"\n{'='*50}")
    print(f"🔍 NEW QUERY: {query}")
    print(f"{'='*50}")
    
    # Check if RAG system is available
    if qa_chain is None or vectorstore is None:
        print("❌ RAG SYSTEM NOT AVAILABLE - Vector store not loaded")
        print("💡 Please click 'Process Documents' first")
        response = f"⚠️ RAG system not ready. Please upload and process documents first.\n\nBasic response: {llm.generate(f'Q: {query[:80]}\nA:', max_tokens=30)}"
        print(f"📤 RESPONSE: {response}")
        return response
    
    try:
        # Check if vector store has any documents
        collection_count = vectorstore._collection.count()
        print(f"📊 VECTOR STORE STATUS: {collection_count} documents indexed")
        
        if collection_count == 0:
            print("❌ NO DOCUMENTS IN VECTOR STORE")
            return "⚠️ No documents found in vector store. Please upload and process documents."
        
        # FAST similarity search with MMR for better relevance
        print(f"🔎 FAST SEARCH using MMR algorithm...")
        start_time = time.time()
        docs = vectorstore.max_marginal_relevance_search(
            query,
            k=8,
            fetch_k=40
        )
        
        search_time = time.time() - start_time
        print(f"⚡ Search completed in {search_time:.2f} seconds")
        
        # Filter out document headers, TOC, and other non-content chunks
        filtered_docs = []
        for doc in docs:
            content = doc.page_content.lower()
            
            # Skip only document metadata and generic headers, NOT section content
            skip_phrases = [
                'document history', 'version no.', 'effective date', 'first release',
                'iso copyright office', 'ch-1214 vernier', 'phone:', 'email:',
                'any trade name used', 'patent declarations', 'iso/iec directives',
                'annex sl', 'this common approach', 'harmonized structure'
            ]
            
            # Skip if it's clearly document metadata
            if any(skip_phrase in content for skip_phrase in skip_phrases):
                print(f"   ⏭️ SKIPPING metadata chunk: {doc.page_content[:100]}...")
                continue
            
            # Skip if it's just dots (table of contents formatting)
            if '...........' in content or content.count('.') > 20:
                print(f"   ⏭️ SKIPPING TOC dots: {doc.page_content[:100]}...")
                continue
                
            # KEEP section headers and content - these are important!
            # Don't skip numbered sections like "6.1 Logging", "9.2.1 General", etc.
            
            # Prefer chunks with substantial content (more than 150 chars)
            if len(doc.page_content.strip()) > 150:
                filtered_docs.append(doc)
                print(f"   ✅ KEEPING content chunk: {doc.page_content[:100]}...")
                
        # Use filtered docs or fall back to original if nothing substantial found
        docs = filtered_docs if filtered_docs else docs[:5]
        
        if not docs:
            print("❌ NO MATCHING DOCUMENTS FOUND")
            return "⚠️ No relevant documents found for your query."
        
        print(f"✅ FOUND {len(docs)} MATCHING DOCUMENTS")
        
        # Show what we retrieved with clear source information
        for i, doc in enumerate(docs):
            print(f"\n📄 DOCUMENT {i+1}:")
            print(f"   📁 Source: {doc.metadata.get('source', 'Unknown')}")
            print(f"   📝 Content preview: {doc.page_content[:200]}...")
        
        # Use the best match for context, but combine multiple relevant chunks
        best_doc = docs[0]
        
        # Combine context from multiple relevant documents for comprehensive answers
        combined_context = ""
        context_sources = []
        
        for i, doc in enumerate(docs):  # Use all retrieved chunks
            chunk_context = doc.page_content[:400]  # smaller chunk for speed
            source = doc.metadata.get('source', 'Unknown')
            combined_context += f"[Source {i+1}: {source}]\n{chunk_context}\n\n"
            context_sources.append(source)
            if len(combined_context) >= 1200:  # tighter context for faster gen
                break
        context = combined_context[:1200]
        
        # VALIDATION: Check if context is sufficient and relevant
        if len(context.strip()) < 100:
            print("❌ INSUFFICIENT CONTEXT - Less than 100 characters")
            return "⚠️ Insufficient relevant content found in documents to answer this question. Please ensure your documents contain information about the topic you're asking about."
        
        # VALIDATION: Check if context relates to the query (IMPROVED)
        query_keywords = [word.lower() for word in query.split() if len(word) > 2][:8]  # Take more keywords, shorter minimum length
        context_lower = context.lower()
        
        # More flexible matching - look for partial matches and synonyms
        matching_keywords = []
        for keyword in query_keywords:
            if keyword in context_lower:
                matching_keywords.append(keyword)
            elif any(keyword in word for word in context_lower.split()):
                matching_keywords.append(keyword)
        
        # Also check for topic-related words for better relevance
        topic_matches = []
        if 'password' in query.lower():
            password_terms = ['password', 'authentication', 'credential', 'access', 'login', 'passphrase']
            topic_matches = [term for term in password_terms if term in context_lower]
        elif 'table' in query.lower() and 'a.1' in query.lower():
            table_terms = ['table', 'annex', 'control', 'security control', 'appendix']
            topic_matches = [term for term in table_terms if term in context_lower]
        elif 'bibliography' in query.lower():
            biblio_terms = ['bibliography', 'reference', 'standard', 'iso', 'publication']
            topic_matches = [term for term in biblio_terms if term in context_lower]
        
        # Accept if we have keyword matches OR topic matches
        total_matches = len(matching_keywords) + len(topic_matches)
        
        if len(query_keywords) > 0 and total_matches == 0:
            print(f"⚠️ CONTEXT RELEVANCE CHECK: No query keywords or topic terms found")
            print(f"Query keywords: {query_keywords}")
            print(f"Topic matches: {topic_matches}")
            return "⚠️ The retrieved document content doesn't appear directly relevant to your question. Please try rephrasing your question or check if the information exists in your uploaded documents."
        
        print(f"\n🎯 USING COMBINED CONTEXT FROM {len(docs)} SOURCES")
        print(f"📝 CONTEXT LENGTH: {len(context)} characters")
        print(f"📄 SOURCES: {', '.join(set(context_sources))}")
        print(f"🔍 CONTEXT VALIDATION:")
        print(f"   - Query keywords: {query_keywords}")
        print(f"   - Matching keywords in context: {matching_keywords}")
        print(f"📄 CONTEXT PREVIEW (first 300 chars):")
        print(f"{context[:300]}...")
        print(f"{'='*60}")
        
        # Determine response mode based on number of distinct sources
        unique_sources = sorted(set(context_sources))
        multiple_sources = len(unique_sources) > 1
        
        # Create a restrictive prompt that prevents instruction echo and forces provenance
        if multiple_sources:
            prompt = f"""Answer using ONLY the content below. Do not repeat instructions. Begin directly with the answer.

DOCUMENT CONTENT:
{context}

QUESTION: {query}

RESPONSE RULES (do not restate):
- Synthesize key points from the sections above (3–5 concise bullets).
- Do not use outside knowledge.
- If the answer is not present, reply exactly: "Not found in provided documents".
- End with a Sources list of the file names used.
"""
        else:
            prompt = f"""Answer using ONLY the content below. Do not repeat instructions. Begin directly with the answer.

DOCUMENT CONTENT:
{context}

QUESTION: {query}

RESPONSE RULES (do not restate):
- Quote at least one short exact phrase (≤ 40 words) from the content above.
- Do not use outside knowledge.
- If the answer is not present, reply exactly: "Not found in provided documents".
- End with a Sources list of the file name used.
"""
        
        print(f"\n🤖 OPTIMIZED PROMPT:")
        print(f"Prompt length: {len(prompt)} characters")
        print(f"{'='*60}")
        
        # Fast path: if multiple sources, use extractive fallback (no LLM) for sub-10s response
        def build_extractive_fallback() -> str:
            if multiple_sources:
                sentences = re.split(r"(?<=[.!?])\s+", context)
                bullets = []
                for s in sentences:
                    if s.strip().startswith("[Source"):
                        continue
                    s_clean = s.strip()
                    if 40 <= len(s_clean) <= 240:
                        bullets.append(f"- {s_clean}")
                    if len(bullets) >= 4:
                        break
                if not bullets:
                    bullets = ["- Not found in provided documents"]
                return "\n".join(bullets)
            else:
                parts = context.split(']\n', 1)
                quote = (parts[1] if len(parts) > 1 else context).strip()
                quote = quote[:280].rsplit('\n', 1)[0] if len(quote) > 280 else quote
                return f"\"{quote}\""
        
        if multiple_sources:
            print("⚡ Fast path: multiple sources → extractive synthesis (no LLM)")
            response = build_extractive_fallback()
            generation_time = 0.0
        else:
            generation_start = time.time()
            response = llm.generate(
                prompt,
                max_tokens=80,   # smaller for speed
                temp=0.1,
                top_k=30,
                top_p=0.9,
                repeat_penalty=1.1
            )
            generation_time = time.time() - generation_start
            print(f"⚡ LLM generation completed in {generation_time:.2f} seconds")
        
        # Append normalized Sources block to guarantee provenance
        sources_block = "Sources:\n" + "\n".join(f"- {s}" for s in unique_sources)
        response = response.strip()
        if "sources:" not in response.lower():
            response = f"{response}\n\n{sources_block}"
        
        # Hallucination/version-guard: block years not present in context
        ctx_lower = context.lower()
        resp_lower = response.lower()
        years = set(re.findall(r"\b(?:19|20)\d{2}\b", resp_lower))
        years_not_in_ctx = [y for y in years if y not in ctx_lower]
        if years_not_in_ctx:
            print(f"⚠️ Year(s) in response not present in context: {years_not_in_ctx}")
            response = "Not found in provided documents\n\n" + sources_block
        
        # Known ISO hallucination patterns
        bad_patterns = [
            "iso27001:2005", "iso27001:2013", "iso 27001:2005", "iso 27001:2013"
        ]
        if any(p in resp_lower for p in bad_patterns) and not any(p in ctx_lower for p in bad_patterns):
            print("⚠️ ISO version pattern detected in response but not in context")
            response = "Not found in provided documents\n\n" + sources_block
        
        total_time = time.time() - start_time
        print(f"\n✅ TOTAL PROCESSING TIME: {total_time:.2f} seconds")
        print(f"📊 PERFORMANCE BREAKDOWN:")
        print(f"   - Search: {search_time:.2f}s")
        print(f"   - Generation: {generation_time:.2f}s")
        print(f"   - Processing: {total_time - search_time - generation_time:.2f}s")
        print(f"✅ Response length: {len(response)} characters")
        print(f"{'='*50}\n")
        
        return response
        
    except Exception as e:
        error_msg = f"❌ RAG ERROR: {str(e)}"
        print(error_msg)
        print(f"{'='*50}\n")
        return f"⚠️ Error processing your query: {str(e)}"

def main():
    # Custom CSS for ChatGPT-like dark mode
    custom_css = """
    .gradio-container {
        background-color: #212121 !important;
    }
    .contain {
        background-color: #212121 !important;
    }
    .block {
        background-color: #181818 !important;
        border: none !important;
    }
    .chat-container {
        background-color: #212121 !important;
    }
    """
    
    with gr.Blocks(theme=gr.themes.Soft(), css=custom_css) as demo:
        with gr.Row():
            # Left sidebar
            with gr.Column(scale=1, elem_classes=["sidebar"]):
                gr.Markdown("# 📝 AI Policy Chatbot")
                gr.Markdown("### Upload Policy Documents")
                file_upload = gr.File(
                    label="📁 Drag & drop PDF/DOCX files (multiple files supported)", 
                    file_types=[".pdf", ".docx"], 
                    type="filepath",
                    file_count="multiple"  # Enable multiple file upload
                )
                upload_status = gr.Markdown("", visible=True)
                
                # Process documents button
                process_btn = gr.Button("🔄 Process Documents", variant="primary")
                process_status = gr.Markdown("", visible=True)
                
                clear = gr.Button("Clear Chat", variant="secondary")
                
            # Main chat area
            with gr.Column(scale=3):
                chatbot = gr.Chatbot(
                    height=600, 
                    show_copy_button=True, 
                    type='messages',
                    elem_classes=["chat-container"]
                )
                with gr.Row():
                    msg = gr.Textbox(
                        label="", 
                        placeholder="Ask about HR, IT, or ISO policies...", 
                        scale=4,
                        lines=1
                    )
                    send = gr.Button("Send", variant="primary", scale=1)

        def respond(message, history):
            if not message.strip():
                return history, ""
            
            # Convert history to proper format for chat function
            chat_history = []
            for msg in history:
                if msg.get("role") == "user":
                    chat_history.append([msg["content"], ""])
                elif msg.get("role") == "assistant" and chat_history:
                    chat_history[-1][1] = msg["content"]
            
            response = chat(message, chat_history)
            
            # Add new message to history
            history.append({"role": "user", "content": message})
            history.append({"role": "assistant", "content": response})
            
            return history, ""

        def save_file(file_paths):
            if file_paths is None or len(file_paths) == 0:
                return "No files selected"
                
            data_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
            os.makedirs(data_dir, exist_ok=True)
            
            uploaded_files = []
            for file_path in file_paths:
                filename = os.path.basename(file_path)
                dest = os.path.join(data_dir, filename)
                shutil.copy(file_path, dest)
                uploaded_files.append(filename)
            
            file_list = "\n".join([f"   • {f}" for f in uploaded_files])
            return f"✅ **Uploaded {len(uploaded_files)} files:**\n{file_list}\n\n💡 Click 'Process Documents' to enable RAG search"

        def process_docs():
            """Process documents and return status"""
            print("🚨 PROCESS_DOCS FUNCTION CALLED!")  # Debug print
            try:
                status = process_documents()
                result = f"🔄 {status}\n✅ RAG system ready!"
                print(f"🎯 RETURNING STATUS: {result}")  # Debug print
                return result
            except Exception as e:
                error_msg = f"❌ ERROR in process_docs: {str(e)}"
                print(error_msg)  # Debug print
                return error_msg

        def clear_chat():
            return []

        msg.submit(respond, [msg, chatbot], [chatbot, msg])
        send.click(respond, [msg, chatbot], [chatbot, msg])
        clear.click(clear_chat, None, chatbot)
        file_upload.upload(save_file, file_upload, upload_status)
        process_btn.click(process_docs, None, process_status)
        
    demo.launch()

if __name__ == "__main__":
    print("🚀 Starting AI Policy Chatbot...")
    print(f"Model file: {MODEL_FILE}")
    print(f"Model directory: {MODEL_DIR}")
    main()
