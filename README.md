# ContextCompress

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![NumPy](https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white)](https://numpy.org/)
[![Tiktoken](https://img.shields.io/badge/Tiktoken-gpt--4o-black?style=for-the-badge)](https://github.com/openai/tiktoken)
[![Tests Passed](https://img.shields.io/badge/Tests-6%20Passed-0fa336?style=for-the-badge)](https://github.com/cloudai-x/compresscontext)

ContextCompress is a high-performance, enterprise-grade prompt minimization engine and API designed to dramatically reduce LLM token costs without degrading context, meaning, or intent. Built in Python using FastAPI, tiktoken, and custom mathematical pruning algorithms, the engine processes massive text prompts in **under 10ms** with zero external dependencies.

---

## ⚡ Core Architectural Highlights

```
[ Input Payload ] ────> [ Filler / Whitespace Cleanup ] ────> [ Sentence Splitter ]
                                                                       │
[ Output Rebuilt ] <──── [ Order-Preserving Filter ] <──── [ Centroid & Similarity Pruning ]
```

### 1. Zero-Dependency NumPy Vectorization
To achieve single-digit millisecond latency, ContextCompress rejects heavy neural networks (e.g., PyTorch, Hugging Face Transformers) and external API-driven embeddings. Instead, it compiles document-level TF-IDF representations and computes sentence-to-sentence Cosine Similarity using optimized C-implemented **NumPy vector algorithms**. This provides localized, high-speed semantic distance matching with a near-zero memory footprint.

### 2. Async Non-Blocking Concurrency
Matrix operations and regex parsing are CPU-bound. If executed directly inside standard async handlers, they block FastAPI's single-threaded event loop, preventing incoming I/O requests from being processed. ContextCompress offloads this computation to a background worker thread pool using Python's native `loop.run_in_executor()`, ensuring concurrent safety and high throughput under heavy traffic.

### 3. The Text Optimization Pipeline
1. **Filler & Spacing Cleanup**: Wordy filler phrases (e.g., `"in order to"` $\rightarrow$ `"to"`, `"needless to say"` $\rightarrow$ `""`) are regex-pruned. Whitespace and newlines are normalized.
2. **Robust Segmentation**: Prompts are split into sentence boundaries using custom regex engines that respect abbreviations (e.g., `e.g.`, `i.e.`, `vs.`).
3. **Redundancy Pruning**: A similarity matrix is generated. If two sentences exceed a cosine similarity threshold of **`0.75`**, the redundant sentence is pruned.
4. **Centroid Ranking**: A document-wide centroid vector is computed. Remaining sentences are ranked by their cosine distance to the centroid. The lowest-relevance sentences are pruned iteratively until the token budget is met.
5. **Context flow Preservation**: The remaining sentences are sorted and stitched together using their **original relative offsets**, keeping narrative and logical flow intact.

---

## 📂 Repository Layout

```
compresscontext/
├── requirements.txt         # Project dependency listings
├── run.bat                  # Local Windows startup execution script
├── benchmark_results.json   # Exported benchmark metrics output
├── app/
│   ├── __init__.py
│   ├── main.py              # Entrypoint: handles CORS, exceptions, UI serving
│   ├── core/
│   │   └── config.py        # Pydantic v2 settings, default costs ($5/1M tokens)
│   ├── models/
│   │   └── schemas.py       # Pydantic schema contracts & input validation
│   ├── services/
│   │   ├── tokenizer.py     # Wraps tiktoken for gpt-4o (o200k_base)
│   │   └── compressor.py    # Cleanups, NumPy TF-IDF, and centroid math
│   └── api/
│       └── v1/
│           ├── router.py    # V1 Router registration
│           └── endpoints/
│               └── compress.py # Non-blocking API router (using run_in_executor)
├── scripts/
│   └── benchmark.py         # Automated execution testing & metrics logger
└── tests/
    └── test_compress.py     # Pytest verification suite (6/6 passing tests)
```

---

## 📊 Benchmarking Metrics

The benchmark suite evaluated ContextCompress across different text corpora using targets of 30%, 50%, and 70% compression ratios.

| Dataset Type | Target Ratio | Original Tokens | Compressed Tokens | % Tokens Saved | Execution Time (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Technical Documentation** | 0.30 | 808 | 241 | 70.2% | 8.71ms |
| **Technical Documentation** | 0.50 | 808 | 382 | 52.7% | 6.61ms |
| **Technical Documentation** | 0.70 | 808 | 563 | 30.3% | 5.91ms |
| **Legal Contract Clause** | 0.30 | 908 | 273 | 69.9% | 4.95ms |
| **Legal Contract Clause** | 0.50 | 908 | 434 | 52.2% | 4.51ms |
| **Legal Contract Clause** | 0.70 | 908 | 636 | 30.0% | 5.98ms |
| **Conversational Transcript**| 0.30 | 630 | 184 | 70.8% | 6.55ms |
| **Conversational Transcript**| 0.50 | 630 | 299 | 52.5% | 4.90ms |
| **Conversational Transcript**| 0.70 | 630 | 426 | 32.4% | 4.22ms |

### Benchmark Analysis
- **Sub-10ms Latency**: The maximum execution time recorded across all runs was **8.71ms**, making it highly viable for real-time API middleware.
- **Accurate Compression Budgeting**: The actual token savings closely match the targets (e.g., achieving 52.5% reduction for a 50% target).
- **Format Agnostic**: The engine scales robustly across varying formats, from highly structured legal clauses to messy, unstructured transcripts.

---

## 🚀 Quickstart Guide

### 1. Local Environment Setup
Ensure you have Python 3.10+ installed. Clone the repository and execute:

```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Run the Server
Use the helper script to run the local server on Windows:
```cmd
run.bat
```
Or use Uvicorn directly:
```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Once started, access the BMW M-inspired dashboard test interface at **`http://127.0.0.1:8000`**.

### 3. Run Automated Tests
Execute the unit and integration tests using Pytest:
```bash
pytest tests/
```

### 4. Run the Benchmarks
To reproduce the benchmark statistics and generate `benchmark_results.json`, run:
```bash
python scripts/benchmark.py
```

---

## 🛠️ Production Deployment Strategy

For high-volume production loads, scaling the application across multiple workers on a bare-metal server or VM (without Docker virtualization overhead) ensures the lowest possible networking overhead.

### Multi-worker Process Management
Use **Gunicorn** with **Uvicorn workers** to scale processes across CPU cores natively.

1. **Install Gunicorn**:
   ```bash
   pip install gunicorn
   ```

2. **Launch Gunicorn with Uvicorn Worker Class**:
   Calculate the number of workers as `(2 * CPU_Cores) + 1`. For a 4-core machine:
   ```bash
   gunicorn app.main:app \
            -w 9 \
            -k uvicorn.workers.UvicornWorker \
            -b 0.0.0.0:8000 \
            --worker-tmp-dir /dev/shm \
            --log-level info
   ```
   *Note: Using `/dev/shm` (shared memory) for `--worker-tmp-dir` prevents disk-bound worker heartbeat synchronization lockups.*

3. **Systemd Service Management**:
   Configure a systemd service descriptor to ensure persistent process lifecycle management:
   ```ini
   # /etc/systemd/system/contextcompress.service
   [Unit]
   Description=ContextCompress Production Daemon
   After=network.target

   [Service]
   User=deploy
   Group=deploy
   WorkingDirectory=/var/www/compresscontext
   ExecStart=/var/www/compresscontext/.venv/bin/gunicorn app.main:app -w 9 -k uvicorn.workers.UvicornWorker -b 127.0.0.1:8000 --worker-tmp-dir /dev/shm
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```
   Enable and start the service:
   ```bash
   sudo systemctl enable contextcompress
   sudo systemctl start contextcompress
   ```
