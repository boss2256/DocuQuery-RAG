# AI Policy Chatbot - Setup and Usage Instructions

## Overview
This AI Policy Chatbot uses Retrieval-Augmented Generation (RAG) with local GPT4All model to answer questions about uploaded policy documents. The system is designed to prevent hallucination and only use information from your uploaded documents.

## 1. Install Dependencies
Activate your virtual environment, then run:

    pip install -r requirements.txt

Required packages:
- gradio (web interface)
- gpt4all (local language model)
- langchain (RAG framework)
- sentence-transformers (embeddings)
- chromadb (vector database)
- PyPDF2 (PDF processing)
- python-docx (DOCX processing)

## 2. Download GPT4All Model
- Visit https://gpt4all.io/models/ 
- Download: gpt4all-falcon.Q4_0.gguf (recommended)
- Create a 'models' folder in your project root
- Place the .gguf file in the models folder

Model requirements:
- File format: .gguf (not .bin)
- Recommended: gpt4all-falcon.Q4_0.gguf (~4GB)
- Storage: Ensure 5GB+ free space

## 3. Run the Application
From the project root directory:

    python src/app.py

Or with virtual environment:

    venv\Scripts\python.exe src\app.py

The Gradio interface will open automatically in your browser (usually http://127.0.0.1:7860)

## 4. Using the Chatbot

### Document Upload:
1. Click "Drag & drop PDF/DOCX files" 
2. Select multiple policy documents (supports PDF and DOCX)
3. Wait for upload confirmation
4. Click "Process Documents" button
5. Wait for processing completion (may take 30-60 seconds)

### Asking Questions:
- Type questions about your uploaded documents
- Examples: "What does section 9 say about logging?"
- The system will only use information from your documents
- Responses include source document references

### Anti-Hallucination Features:
- Strict prompting prevents external knowledge usage
- Context validation ensures relevance
- Hallucination detection for common false patterns
- Debug output shows actual document content used

## 5. Environment Configuration
Set environment variables if needed:

    GPT4ALL_MODEL_FILE=gpt4all-falcon.Q4_0.gguf
    GPT4ALL_MODEL_DIR=./models

## 6. Performance Notes
- Document processing: 30-60 seconds (depends on file size)
- Query responses: 10-30 seconds (CPU inference)
- Memory usage: 3-5GB RAM
- Supports up to 64-page documents
- PDF limit: 20 pages, 15,000 characters
- DOCX limit: 20 paragraphs, 2,000 characters

## 7. Troubleshooting

### Common Issues:
- **Import errors**: Check virtual environment activation and requirements.txt
- **Model loading fails**: Verify model file path and .gguf format
- **Slow responses**: Normal for CPU inference (10-30 seconds)
- **Generic answers**: Ensure documents are processed successfully
- **Memory errors**: Reduce document size or restart application

### Debug Information:
The application provides detailed debug output including:
- Document processing status
- Context validation results
- Actual content sent to the language model
- Hallucination detection warnings

### Accuracy Validation:
- System validates context relevance before generating responses
- Detects and prevents common hallucination patterns
- Shows exact document content used for each response
- Warns if retrieved content doesn't match query

## 8. File Structure
```
Project/
├── src/app.py                 # Main application
├── models/                    # GPT4All model storage
│   └── gpt4all-falcon.Q4_0.gguf
├── data/                      # Document storage (auto-created)
│   ├── uploaded_files.pdf     # Your policy documents
│   └── chroma_db/             # Vector database
├── requirements.txt           # Python dependencies
├── README.txt                # This file
└── project_details.txt       # Technical documentation
```

## 9. Data Privacy
- All processing happens locally on your machine
- No data sent to external APIs
- Documents stored locally in /data folder
- Vector database persists between sessions

## 10. Advanced Configuration
See project_details.txt for:
- Performance tuning parameters
- Technical architecture details
- Pipeline optimization options
- Debugging guidelines

For issues or questions, check the debug output in the terminal for detailed processing information.
