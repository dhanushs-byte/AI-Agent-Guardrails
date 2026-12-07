
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Add project root to Python import path
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.main import app
from app.database import init_db


@pytest.fixture
def client():
    init_db()

    with TestClient(app) as test_client:
        yield test_client
