import pytest
from app.engines.recommendation_engine import get_recommendations
from app.engines.skill_gap_engine import analyze_skill_gap
from app.engines.pathway_engine import analyze_pathway

def test_recommendation_engine_deterministic_output():
    profile = {
        "target_career": "Software Developer",
        "academic_stream": "Science",
        "skills": {
            "programming": 90,
            "logic": 85
        }
    }
    recs = get_recommendations(profile)
    assert isinstance(recs, list)
    if len(recs) > 0:
        assert 'occupation_id' in recs[0]
        assert 'final_score' in recs[0]
        assert recs[0]['status'] == 'RANKABLE'
        assert recs[0]['evidence_count'] >= 2

def test_skill_gap_engine():
    profile = {
        "skills": {
            "programming": 90,
            "mathematics": 45
        }
    }
    # OCC_0001 might be software developer in canonical data
    sg = analyze_skill_gap(profile, "OCC_0001")
    assert "strengths" in sg
    assert "gaps" in sg
    assert "unassessed_skills" in sg

def test_pathway_engine_unavailable_behavior():
    pw = analyze_pathway("UNKNOWN_OCCUPATION_ID")
    assert pw["status"] == "UNAVAILABLE"

def test_skill_fit_coverage_weighting():
    from app.engines.recommendation_engine import RecommendationEngine
    eng = RecommendationEngine()
    eng._initialized = True
    # Two synthetic occupations, each requiring 20 skills;
    # OCC_1_OF_20 has 1 matched UI skill, OCC_12_OF_20 has 12 matched UI skills.
    sids_1 = {f"S{i}" for i in range(20)}
    sids_12 = {f"S{i}" for i in range(20)}
    eng.graph = {
        "occupations": {"OCC_1_OF_20": "Sparse Skill Role", "OCC_12_OF_20": "Rich Skill Role"},
        "cluster_to_occ": {},
        "occ_to_cluster": {},
        "edu_to_occ": {},
        "field_to_edu_id": {},
        "occ_required_skills": {"OCC_1_OF_20": sids_1, "OCC_12_OF_20": sids_12},
        "skill_name_to_id": {},
        "skill_id_to_ui": {f"S{i}": "programming" for i in range(12)},
        "market_scores": {
            "OCC_1_OF_20": {"score": 0.5, "posting_count": 10, "source_type": "SYNTHETIC_PROTOTYPE", "mapping_status": "MATCHED"},
            "OCC_12_OF_20": {"score": 0.5, "posting_count": 10, "source_type": "SYNTHETIC_PROTOTYPE", "mapping_status": "MATCHED"},
        },
        "progression_scores": {
            "OCC_1_OF_20": {"score": 0.5, "out_edges": 1, "in_edges": 1},
            "OCC_12_OF_20": {"score": 0.5, "out_edges": 1, "in_edges": 1},
        },
    }
    # For OCC_1_OF_20, only S0 is in skill_id_to_ui? Wait: both share S0..S11 if we use the same IDs.
    # Give OCC_1_OF_20 S0 + S12..S30 so only 1 of 20 matches.
    eng.graph["occ_required_skills"]["OCC_1_OF_20"] = {"S0"} | {f"U{i}" for i in range(19)}
    recs = eng.recommend({"skills": {"programming": 100}})
    scores = {r["occupation_id"]: r for r in recs}
    assert scores["OCC_12_OF_20"]["factors"]["skill_fit"] > scores["OCC_1_OF_20"]["factors"]["skill_fit"]
    assert scores["OCC_12_OF_20"]["final_score"] > scores["OCC_1_OF_20"]["final_score"]

def test_matched_skill_ranks_above_unmatched():
    from app.engines.recommendation_engine import RecommendationEngine
    eng = RecommendationEngine()
    eng._initialized = True
    eng.graph = {
        "occupations": {"OCC_MATCHED": "Matched Role", "OCC_UNMATCHED": "Unmatched Role"},
        "cluster_to_occ": {},
        "occ_to_cluster": {},
        "edu_to_occ": {},
        "field_to_edu_id": {},
        "occ_required_skills": {"OCC_MATCHED": {"S0"}, "OCC_UNMATCHED": {"U0"}},
        "skill_name_to_id": {},
        "skill_id_to_ui": {"S0": "programming"},
        "market_scores": {
            "OCC_MATCHED": {"score": 0.6, "posting_count": 10, "source_type": "SYNTHETIC_PROTOTYPE", "mapping_status": "MATCHED"},
            "OCC_UNMATCHED": {"score": 0.6, "posting_count": 10, "source_type": "SYNTHETIC_PROTOTYPE", "mapping_status": "MATCHED"},
        },
        "progression_scores": {
            "OCC_MATCHED": {"score": 0.6, "out_edges": 1, "in_edges": 1},
            "OCC_UNMATCHED": {"score": 0.6, "out_edges": 1, "in_edges": 1},
        },
    }
    recs = eng.recommend({"skills": {"programming": 90}})
    assert recs[0]["occupation_id"] == "OCC_MATCHED"
    assert "skill_fit" in recs[0]["factors"]
    assert "skill_fit" not in recs[1]["factors"]

def test_strong_programmer_outscores_weak_and_single_match_capped():
    from backend.app.engines.recommendation_engine import RecommendationEngine
    eng = RecommendationEngine()
    eng._initialized = True
    eng.graph = {
        "occupations": {"OCC_DEV": "Software Developer"},
        "cluster_to_occ": {},
        "occ_to_cluster": {},
        "edu_to_occ": {},
        "field_to_edu_id": {},
        "occ_required_skills": {"OCC_DEV": {"S0"} | {f"U{i}" for i in range(19)}},
        "skill_name_to_id": {},
        "skill_id_to_ui": {"S0": "programming"},
        "market_scores": {"OCC_DEV": {"score": 0.6, "posting_count": 10, "source_type": "SYNTHETIC_PROTOTYPE", "mapping_status": "MATCHED"}},
        "progression_scores": {"OCC_DEV": {"score": 0.6, "out_edges": 1, "in_edges": 1}},
    }
    strong = eng.recommend({"skills": {"programming": 95}})[0]
    weak = eng.recommend({"skills": {"programming": 25}})[0]
    assert strong["final_score"] > weak["final_score"]

    perfect_one = eng.recommend({"skills": {"programming": 100}})[0]
    # n = 1 matched skill -> 1.0 * 1 / (1 + 2) = 0.3333 (cannot score near 1.0)
    assert abs(perfect_one["factors"]["skill_fit"] - (1.0 / 3.0)) < 1e-3
    assert perfect_one["factors"]["skill_fit"] < 0.4
