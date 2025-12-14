from fastapi.testclient import TestClient
from main import app
import os

client = TestClient(app)

def test_arxiv_search():
    print("Testing /arxiv_search...")
    response = client.get("/arxiv_search?q=quantum")
    assert response.status_code == 200
    data = response.json()
    assert "results" in data
    assert len(data["results"]) > 0
    first_result = data["results"][0]
    assert "id" in first_result
    assert "pdf_url" in first_result
    print("Search test passed!")
    return first_result["id"]

def test_arxiv_download(paper_id):
    print(f"Testing /arxiv_download/{paper_id}...")
    # Clean ID just in case, though the endpoint takes raw ID
    # Usually endpoint expects something like "2101.00001v1"
    response = client.get(f"/arxiv_download/{paper_id}")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    content = response.content
    assert len(content) > 1000 # Should be a valid PDF size
    print("Download test passed!")

if __name__ == "__main__":
    try:
        if not os.getenv("OPENROUTER_API_KEY"):
            # Mock key for startup if needed, though we don't hit LLM endpoints
            os.environ["OPENROUTER_API_KEY"] = "sk-mock-key"
            
        paper_id = test_arxiv_search()
        test_arxiv_download(paper_id)
        print("All tests passed successfully.")
    except Exception as e:
        print(f"Test FAILED: {e}")
