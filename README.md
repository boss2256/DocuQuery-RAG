# 📄 DocuQuery-RAG

> **A Local AI-Powered Document Q&A Chatbot using Retrieval-Augmented Generation (RAG)**

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python)](https://python.org)
[![Gradio](https://img.shields.io/badge/Gradio-UI-orange?logo=gradio)](https://gradio.app)
[![GPT4All](https://img.shields.io/badge/GPT4All-LLM-green)](https://gpt4all.io)
[![LangChain](https://img.shields.io/badge/LangChain-RAG-purple)](https://langchain.com)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

---

## 🎯 Problem Statement

Organizations and individuals often struggle with:

- **Information Overload**: Large PDF documents (policy manuals, technical docs, research papers) are difficult to search through manually
- **Time-Consuming Research**: Finding specific information in 100+ page documents takes hours
- **Context Loss**: Traditional keyword search misses semantic meaning and context
- **Privacy Concerns**: Uploading sensitive documents to cloud-based AI services poses security risks
- **Cost**: API-based solutions (OpenAI, Claude) can be expensive for frequent use

---

## 💡 Solution

**DocuQuery-RAG** is a fully **local, privacy-focused** AI chatbot that allows you to:

1. **Upload PDF/DOCX documents** directly through a web interface
2. **Ask natural language questions** about your documents
3. **Get context-aware answers** with source references
4. **Run everything locally** - no data leaves your machine

### How It Works

```
┌─────────────┐    ┌──────────────┐    ┌─────────────┐    ┌─────────────┐
│   Upload    │───▶│    Text      │───▶│  Vector     │───▶│   Query     │
│   PDF/DOCX  │    │  Extraction  │    │  Embeddings │    │  Processing │
└─────────────┘    └──────────────┘    └─────────────┘    └─────────────┘
                                                                  │
                                                                  ▼
┌─────────────┐    ┌──────────────┐    ┌─────────────┐    ┌─────────────┐
│   Answer    │◀───│     LLM      │◀───│  Relevant   │◀───│  Similarity │
│   Display   │    │  Generation  │    │   Chunks    │    │   Search    │
└─────────────┘    └──────────────┘    └─────────────┘    └─────────────┘
```

---

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| 🔒 **100% Local & Private** | All processing happens on your machine - no cloud APIs |
| 📄 **Multi-Format Support** | Upload PDF and DOCX files |
| 🧠 **RAG Pipeline** | Context-aware responses using document retrieval |
| 💾 **Persistent Storage** | ChromaDB stores embeddings for fast subsequent queries |
| 🎨 **Modern UI** | Clean Gradio-based web interface |
| ⚡ **Optimized for Large Docs** | Handles 100+ page documents efficiently |
| 🔄 **Batch Processing** | Upload multiple documents at once |
| 📊 **Source Citations** | Know exactly which document section answered your query |

---

## 🚀 Use Cases

### 📋 Policy & Compliance
- Query ISO 27001, ISO 9001 standards
- Search HR policy manuals
- Find specific compliance requirements

### 📚 Research & Academia
- Extract insights from research papers
- Cross-reference multiple academic documents
- Quick literature review assistance

### 💼 Business & Legal
- Search contract documents
- Query employee handbooks
- Navigate technical specifications

### 🎓 Education & Training
- Study from textbooks and course materials
- Quick revision using document Q&A
- Create study notes from uploaded content

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| **LLM** | GPT4All (Falcon Q4 GGUF) |
| **Embeddings** | SentenceTransformers (all-MiniLM-L6-v2) |
| **Vector Store** | ChromaDB |
| **RAG Framework** | LangChain |
| **Web UI** | Gradio |
| **PDF Processing** | PyPDF2 |
| **DOCX Processing** | python-docx |

---

## 📦 Installation

### Prerequisites

- Python 3.8 or higher
- 8GB+ RAM recommended
- ~5GB disk space (for model)

### Step 1: Clone the Repository

```bash
git clone https://github.com/yourusername/DocuQuery-RAG.git
cd DocuQuery-RAG
```

### Step 2: Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Download the LLM Model

Download the GPT4All model and place it in the `models/` directory:

```bash
# Create models directory if it doesn't exist
mkdir -p models

# Download the model (choose one method):
# Option 1: Download from GPT4All website
# Visit: https://gpt4all.io/index.html and download "gpt4all-falcon-newbpe-q4_0.gguf"

# Option 2: Using wget (if available)
wget -P models/ https://gpt4all.io/models/gguf/gpt4all-falcon-newbpe-q4_0.gguf
```

> **Note**: The model file is ~4GB. Rename it to `gpt4all-falcon.Q4_0.gguf` if needed.

### Step 5: Run the Application

```bash
cd src
python app.py
```

The application will launch at `http://localhost:7860`

---

## 📖 Usage Guide

### 1. Upload Documents

- Click the **"Upload Documents"** section
- Drag & drop or select PDF/DOCX files
- Click **"Process Documents"** to index them

### 2. Ask Questions

- Type your question in the chat input
- Examples:
  - *"What are the password requirements in the IT policy?"*
  - *"Summarize section 9 of ISO 27001"*
  - *"What are the employee leave policies?"*

### 3. View Results

- The AI will respond with relevant information
- Source documents are cited for reference
- Follow-up questions maintain context

---

## 📁 Project Structure

```
DocuQuery-RAG/
├── src/
│   └── app.py              # Main application
├── models/
│   └── gpt4all-falcon.Q4_0.gguf  # LLM model (download separately)
├── data/
│   ├── chroma_db/          # Vector database (auto-generated)
│   └── README.txt          # Data directory info
├── requirements.txt        # Python dependencies
├── README.md              # This file
└── .gitignore             # Git ignore rules
```

---

## ⚙️ Configuration

### Environment Variables (Optional)

```bash
# Custom model path
export GPT4ALL_MODEL_FILE="your-model.gguf"
export GPT4ALL_MODEL_DIR="./models"
```

### Performance Tuning

| Parameter | Default | Description |
|-----------|---------|-------------|
| `chunk_size` | 1000 | Characters per text chunk |
| `chunk_overlap` | 150 | Overlap between chunks |
| `k` (retrieval) | 8 | Number of chunks to retrieve |
| `max_tokens` | 40 | Max response tokens |

---

## 🔧 Troubleshooting

### Common Issues

**1. Model not found error**
```
Ensure the model file exists in ./models/ directory
Check the MODEL_FILE name matches your downloaded model
```

**2. Out of memory**
```
- Close other applications
- Use a smaller/quantized model
- Process fewer documents at once
```

**3. Slow responses**
```
- First query indexes documents (takes time)
- Subsequent queries are faster
- Consider using GPU if available
```

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [GPT4All](https://gpt4all.io) - Local LLM inference
- [LangChain](https://langchain.com) - RAG framework
- [Gradio](https://gradio.app) - UI components
- [ChromaDB](https://trychroma.com) - Vector database
- [SentenceTransformers](https://sbert.net) - Text embeddings

---

## 📬 Contact

If you have any questions or suggestions, feel free to open an issue!

---

<p align="center">
  <b>⭐ Star this repo if you find it useful! ⭐</b>
</p>
