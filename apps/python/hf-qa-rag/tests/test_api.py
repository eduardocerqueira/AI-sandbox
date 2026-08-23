import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from hf_qa_rag.api import app
from hf_qa_rag.rag import KnowledgeBase
from hf_qa_rag.config import settings

client = TestClient(app)

@pytest.fixture
def mock_knowledge_load():
    with patch.object(KnowledgeBase, 'load', return_value=None) as mock_load:
        yield mock_load

@pytest.fixture
def mock_knowledge():
    mock_kb = MagicMock()
    mock_kb.content = "This is a mock knowledge base content."
    mock_kb.char_count = len(mock_kb.content)
    mock_kb.path.relative_to.return_value = "mock_path"
    with patch('hf_qa_rag.api.knowledge', mock_kb):
        yield mock_kb

def test_health(mock_knowledge_load, mock_knowledge):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "ok": True,
        "model": settings.hf_model,
        "knowledge_loaded": True,
    }

def test_get_knowledge(mock_knowledge_load, mock_knowledge):
    response = client.get("/knowledge")
    assert response.status_code == 200
    assert response.json() == {
        "path": "mock_path",
        "char_count": mock_knowledge.char_count,
        "preview": "This is a mock knowledge base content.",
    }

def test_reload_knowledge(mock_knowledge_load, mock_knowledge):
    response = client.post("/knowledge/reload")
    assert response.status_code == 200
    assert response.json() == {"ok": True, "char_count": mock_knowledge.char_count}

def test_chat_success(mock_knowledge_load, mock_knowledge):
    mock_chat = MagicMock()
    mock_chat.complete.return_value = "This is a mock response."
    
    with patch('hf_qa_rag.api.get_hf_chat', return_value=mock_chat):
        response = client.post("/chat", json={
            "message": "What is the capital of France?",
            "history": []
        })
    
    assert response.status_code == 200
    assert response.json() == {
        "answer": "This is a mock response.",
        "sources": ["mock_path"],
    }

def test_chat_failure(mock_knowledge_load, mock_knowledge):
    mock_chat = MagicMock()
    mock_chat.complete.side_effect = Exception("Inference error")
    
    with patch('hf_qa_rag.api.get_hf_chat', return_value=mock_chat):
        response = client.post("/chat", json={
            "message": "What is the capital of France?",
            "history": []
        })
    
    assert response.status_code == 502
    assert response.json() == {"detail": "Hugging Face inference failed: Inference error"}
