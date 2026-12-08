import os
import sys
from flask import Blueprint, jsonify, request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from models.skill_recommendation import SkillRecommendation  # noqa: E402

DEFAULT_RESUME_PATH = os.path.join(
    BASE_DIR, "data", "model_data", "json-data", "resume.json"
)

recommend_skills_bp = Blueprint("recommend_skills", __name__)


@recommend_skills_bp.route("/recommend-skills", methods=["GET", "POST"])
def recommend_skills():
    """Return skill recommendations based on resume data or provided skills."""
    recommender = SkillRecommendation(resume_path=DEFAULT_RESUME_PATH)

    if request.method == "POST":
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Invalid or missing JSON payload"}), 400

        skills = SkillRecommendation.extract_skills_from_data(payload)
        if not skills:
            return jsonify({"error": "No skills provided in request payload"}), 400

        recommendations = recommender.create_skill_list(skills)
        return jsonify({"similar_skills": recommendations}), 200

    skills_param = request.args.get("skills", "").strip()
    if skills_param:
        skills = [s.strip() for s in skills_param.split(",") if s.strip()]
        if not skills:
            return jsonify({"error": "No valid skills provided in query parameter"}), 400
        recommendations = recommender.create_skill_list(skills)
        return jsonify({"similar_skills": recommendations}), 200

    recommendations = recommender.recommend_from_resume()
    return jsonify({"similar_skills": recommendations}), 200
