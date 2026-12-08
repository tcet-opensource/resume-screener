import importlib.util
import json
import os
import sys

from flask import Flask
import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

_ROUTE_PATH = os.path.join(REPO_ROOT, "routes", "recommend_skills.py")
_SPEC = importlib.util.spec_from_file_location("recommend_skills", _ROUTE_PATH)
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)
recommend_skills_bp = _MODULE.recommend_skills_bp


@pytest.fixture()
def client():
    app = Flask(__name__)
    app.config["TESTING"] = True
    app.register_blueprint(recommend_skills_bp)
    with app.test_client() as test_client:
        yield test_client


def test_get_recommend_skills_default_resume(client):
    response = client.get("/recommend-skills")
    assert response.status_code == 200
    data = response.get_json()
    assert "similar_skills" in data
    similar = data["similar_skills"]
    assert isinstance(similar, dict)
    assert "Python" in similar
    assert isinstance(similar["Python"], list)
    assert len(similar["Python"]) > 0


def test_get_recommend_skills_query_param(client):
    response = client.get("/recommend-skills?skills=Python,React")
    assert response.status_code == 200
    data = response.get_json()
    assert set(data["similar_skills"].keys()) == {"Python", "React"}
    assert len(data["similar_skills"]["Python"]) > 0
    assert len(data["similar_skills"]["React"]) > 0


def test_post_recommend_skills_list(client):
    response = client.post(
        "/recommend-skills",
        data=json.dumps({"skills": ["Python", "React.js"]}),
        content_type="application/json",
    )
    assert response.status_code == 200
    data = response.get_json()
    similar = data["similar_skills"]
    assert "Python" in similar
    assert "React.js" in similar
    assert len(similar["Python"]) > 0
    assert "React" in similar["React.js"]


def test_post_recommend_skills_resume_schema(client):
    payload = {
        "projects": [{"title": "API", "technologies": ["Flask"]}],
        "skills": [{"name": "SQL"}],
    }
    response = client.post("/recommend-skills", json=payload)
    assert response.status_code == 200
    data = response.get_json()
    assert "Flask" in data["similar_skills"]
    assert "SQL" in data["similar_skills"]


def test_post_recommend_skills_pyresparser_schema(client):
    payload = {"filename": {"skills": ["Python", "Sql"]}}
    response = client.post("/recommend-skills", json=payload)
    assert response.status_code == 200
    data = response.get_json()
    assert "Python" in data["similar_skills"]
    assert "Sql" in data["similar_skills"]
    assert len(data["similar_skills"]["Sql"]) > 0


def test_post_recommend_skills_invalid_payloads(client):
    resp_empty = client.post("/recommend-skills", json={})
    assert resp_empty.status_code == 400
    assert "error" in resp_empty.get_json()

    resp_bad = client.post(
        "/recommend-skills", data="not-json", content_type="text/plain"
    )
    assert resp_bad.status_code == 400
    assert "error" in resp_bad.get_json()
