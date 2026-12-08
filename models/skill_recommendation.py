import json
from sklearn.feature_extraction.text import TfidfVectorizer
import pandas as pd
from sklearn.neighbors import NearestNeighbors
from data.model_data.dataset.skill_recommendation.skills import skills_list
from data.model_data.dataset.skill_recommendation.discription import discription_list
import pickle
from sklearn.metrics.pairwise import cosine_similarity


class SkillRecommendation:
    def __init__(
        self,
        resume_path="data/model_data/json-data/resume.json",
        model_path="data/pickled_models/skill_model.pkl",
        preds_path="data/model_data/json-data/similar_skills.json",
        n_neighbors=3,
        n_top=3,
    ):
        self.resume_path = resume_path
        self.model_path = model_path
        self.preds_path = preds_path
        self.n_neighbors = n_neighbors
        self.n_top = n_top

    @staticmethod
    def extract_skills_from_data(data):
        """Extract a list of skill names from supported resume JSON payloads."""
        if not isinstance(data, dict):
            return []

        if isinstance(data.get("filename"), dict):
            data = data["filename"]

        extracted_skills = []
        for project in data.get("projects") or []:
            if isinstance(project, dict):
                extracted_skills.extend(project.get("technologies") or [])

        raw_skills = data.get("skills") or []
        for skill in raw_skills:
            if isinstance(skill, dict) and skill.get("name"):
                extracted_skills.append(skill["name"])
            elif isinstance(skill, str) and skill.strip():
                extracted_skills.append(skill.strip())

        return extracted_skills

    def get_data(self):
        with open(self.resume_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        skills = skills_list
        discription = discription_list
        project_skills = self.extract_skills_from_data(data)
        return skills, discription, project_skills

    def _build_knn_index(self):
        skill_data = pd.DataFrame({"skill": skills_list, "description": discription_list})
        tfidf_vectorizer = TfidfVectorizer(stop_words="english")
        tfidf_skills = tfidf_vectorizer.fit_transform(skill_data["description"])
        knn_model = NearestNeighbors(metric="cosine", algorithm="auto", n_neighbors=5)
        knn_model.fit(tfidf_skills)
        return knn_model, skill_data, tfidf_skills

    def get_model(self):
        _, _, project_skills = self.get_data()
        knn_model, skill_data, tfidf_skills = self._build_knn_index()
        skill_vectors = (
            TfidfVectorizer(stop_words="english").fit_transform(project_skills)
            if project_skills
            else None
        )
        return knn_model, skill_data, project_skills, tfidf_skills, skill_vectors

    def create_skill_list(self, target_skills):
        knn_bundle = self._build_knn_index()
        similar_skills_dict = {}
        for skill in target_skills:
            if not isinstance(skill, str) or not skill.strip():
                continue
            skill_name = skill.strip()
            try:
                recommended_skills = self.recommend_similar_skills_knn(
                    skill_name, knn_bundle=knn_bundle
                )
            except IndexError:
                try:
                    recommended_skills = self.recommend_similar_skills_sim(skill_name)
                except Exception as e:
                    print(f"The following error occuerd: {e}")
                    recommended_skills = []
            similar_skills_dict[skill_name] = recommended_skills
        return similar_skills_dict

    def recommend_similar_skills_sim(self, skill_name):
        vectorizer = TfidfVectorizer(stop_words="english")
        corpus = list(discription_list) + [skill_name]
        vectorized_corpus = vectorizer.fit_transform(corpus)
        similarities = cosine_similarity(
            vectorized_corpus[-1:],
            vectorized_corpus[:-1],
        ).flatten()
        ranking = similarities.argsort()[::-1]
        recommended_skills = [
            skills_list[j]
            for j in ranking
            if similarities[j] > 0 and skills_list[j].lower() != skill_name.lower()
        ]
        return recommended_skills[: self.n_top]

    def recommend_similar_skills_knn(self, skill_name, knn_bundle=None):
        if knn_bundle is None:
            knn_model, skill_data, tfidf_skills = self._build_knn_index()
        else:
            knn_model, skill_data, tfidf_skills = knn_bundle

        matches = skill_data[skill_data["skill"].str.lower() == skill_name.lower()]
        skill_index = matches.index[0]

        skill_vector = tfidf_skills[skill_index]
        n_neighbors = min(self.n_neighbors, len(skill_data))
        _, indices = knn_model.kneighbors(skill_vector, n_neighbors)
        similar_skills = []
        for index in indices[0]:
            if index != skill_index:
                similar_skills.append(skill_data["skill"][index])
        return similar_skills

    def recommend_from_resume(self):
        _, _, project_skills = self.get_data()
        return self.create_skill_list(project_skills)

    def get_predictions(self):
        similar_skills = self.recommend_from_resume()
        with open(self.preds_path, "w", encoding="utf-8") as f:
            json.dump({"similar_skills": similar_skills}, f, indent=4)

    def save_model(self):
        knn_model, _, _ = self._build_knn_index()
        with open(self.model_path, "wb") as f:
            pickle.dump(knn_model, f)


if __name__ == "__main__":
    model = SkillRecommendation()
    model.get_predictions()
    model.save_model()
