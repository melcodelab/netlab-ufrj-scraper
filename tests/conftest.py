import json
from pathlib import Path
import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"

@pytest.fixture
def sample_api_json():
    caminho = FIXTURES_DIR / "api_response.json"
    with caminho.open(encoding="utf-8") as f:
        return json.load(f)

@pytest.fixture
def sample_html_content():
    caminho = FIXTURES_DIR / "rendered_page.html"
    with caminho.open(encoding="utf-8") as f:
        return f.read()
