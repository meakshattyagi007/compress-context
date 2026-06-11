import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.tokenizer import tokenizer_service
from app.services.compressor import compressor_service

client = TestClient(app)

def test_health_check():
    """Verifies health check endpoint returns 200 and correct payload."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_tokenizer_service():
    """Verifies tiktoken counting behaves correctly for sample texts."""
    text = "Hello, world! This is a test."
    tokens = tokenizer_service.encode(text)
    assert len(tokens) > 0
    assert tokenizer_service.count_tokens(text) == len(tokens)
    assert tokenizer_service.decode(tokens) == text

def test_filler_phrase_removal():
    """Verifies that clean_filler_phrases successfully strips fillers and collapses whitespace."""
    text = "Basically, in order to learn, we actually need to practice. Needless to say, it is important to note that it works."
    cleaned = compressor_service.clean_filler_phrases(text)
    
    # "Basically, " -> ""
    # "in order to" -> "to"
    # "we actually" -> "we"
    # "Needless to say, " -> ""
    # "it is important to note that " -> ""
    
    assert "Basically" not in cleaned
    assert "in order to" not in cleaned
    assert "actually" not in cleaned
    assert "Needless to say" not in cleaned
    assert "it is important to note that" not in cleaned
    assert "  " not in cleaned  # no double spaces

def test_compress_validation_errors():
    """Verifies validation errors for invalid payload schemas."""
    # 1. Empty text
    response = client.post(
        "/api/v1/compress",
        json={"text": "   ", "target_compression_ratio": 0.5}
    )
    assert response.status_code == 422
    assert "text" in response.json()["detail"]

    # 2. Invalid ratio (too low)
    response = client.post(
        "/api/v1/compress",
        json={"text": "Valid prompt text here.", "target_compression_ratio": -0.1}
    )
    assert response.status_code == 422

    # 3. Invalid ratio (too high)
    response = client.post(
        "/api/v1/compress",
        json={"text": "Valid prompt text here.", "target_compression_ratio": 1.5}
    )
    assert response.status_code == 422

def test_compress_flow():
    """Verifies a full successful context compression execution."""
    payload = {
        "text": (
            "We want to implement context compression. In order to do this, we need to split sentences. "
            "Basically, splitting sentences helps us vectorize them. Vectorization lets us check semantic similarity. "
            "We check semantic similarity to identify redundant content. Redundant content can be pruned to save cost. "
            "We want to implement context compression in order to prune redundancy and save token costs."
        ),
        "target_compression_ratio": 0.50
    }
    
    response = client.post("/api/v1/compress", json=payload)
    assert response.status_code == 200
    
    data = response.json()
    assert "original_token_count" in data
    assert "compressed_token_count" in data
    assert "tokens_saved" in data
    assert "cost_saved_estimation" in data
    assert "compressed_text" in data
    
    # Assert counts are correct mathematically
    assert data["original_token_count"] >= data["compressed_token_count"]
    assert data["tokens_saved"] == data["original_token_count"] - data["compressed_token_count"]
    assert data["cost_saved_estimation"] == round(data["tokens_saved"] * 0.000005, 6)

def test_order_preservation():
    """Verifies relative order of remaining sentences is preserved after compression."""
    text = (
        "First sentence sets the scene. "
        "Second sentence adds detail. "
        "Third sentence introduces conflict. "
        "Fourth sentence provides resolution."
    )
    
    # High compression to force centroid pruning
    result = compressor_service.compress(text, target_ratio=0.5)
    compressed = result["compressed_text"]
    
    # Find positions of words in the compressed text to ensure ordering is maintained
    # (e.g. "First" must appear before "Second" if both are present, etc.)
    order_words = ["First", "Second", "Third", "Fourth"]
    found_indices = [compressed.find(word) for word in order_words if word in compressed]
    
    # Ensure they are sorted (e.g. strictly increasing indices)
    assert found_indices == sorted(found_indices)
