"""
SOFA评分模块单元测试
"""

import pytest

from src.engine.icu_scorer import calculate_sofa_score, get_sofa_clinical_zone


class TestSofaScoreScorer:
    """SOFA评分计算器测试"""

    def test_respiration_factor(self):
        """测试呼吸因子（PaO2/FiO2）"""
        factors = {
            "respiration": 200,  # 2分
            "liver": 1.0,
            "blood": 200,
            "kidney": 0.8,
            "cardiovascular": {"map": 65, "vasopressor": "none"},
            "neurological": 15
        }
        assert calculate_sofa_score(factors) == 2

        factors["respiration"] = 350
        assert calculate_sofa_score(factors) == 1

        factors["respiration"] = 150
        assert calculate_sofa_score(factors) == 2

        factors["respiration"] = 100
        assert calculate_sofa_score(factors) == 4

        factors["respiration"] = 50
        assert calculate_sofa_score(factors) == 5

    def test_liver_factor(self):
        """测试肝脏因子（胆红素）"""
        factors = {
            "respiration": 400,
            "liver": 1.0,  # 0分
            "blood": 200,
            "kidney": 0.8,
            "cardiovascular": {"map": 85, "vasopressor": "none"},
            "neurological": 15
        }
        assert calculate_sofa_score(factors) == 0

        factors["liver"] = 1.5
        assert calculate_sofa_score(factors) == 1

        factors["liver"] = 3.0
        assert calculate_sofa_score(factors) == 2

        factors["liver"] = 8.0
        assert calculate_sofa_score(factors) == 3

        factors["liver"] = 15.0
        assert calculate_sofa_score(factors) == 4

    def test_blood_factor(self):
        """测试血液系统因子（血小板）"""
        factors = {
            "respiration": 400,
            "liver": 1.0,
            "blood": 200,  # 0分：≥200
            "kidney": 0.8,
            "cardiovascular": {"map": 85, "vasopressor": "none"},
            "neurological": 15
        }
        assert calculate_sofa_score(factors) == 0

        factors["blood"] = 180
        assert calculate_sofa_score(factors) == 1

        factors["blood"] = 125
        assert calculate_sofa_score(factors) == 2

        factors["blood"] = 75
        assert calculate_sofa_score(factors) == 3

        factors["blood"] = 30
        assert calculate_sofa_score(factors) == 4

    def test_kidney_factor(self):
        """测试肾脏因子（肌酐）"""
        factors = {
            "respiration": 400,
            "liver": 1.0,
            "blood": 200,
            "kidney": 0.8,  # 0分：<1.1
            "cardiovascular": {"map": 85, "vasopressor": "none"},
            "neurological": 15
        }
        assert calculate_sofa_score(factors) == 0

        factors["kidney"] = 1.5
        assert calculate_sofa_score(factors) == 1

        factors["kidney"] = 2.5
        assert calculate_sofa_score(factors) == 2

        factors["kidney"] = 4.0
        assert calculate_sofa_score(factors) == 3

        factors["kidney"] = 6.0
        assert calculate_sofa_score(factors) == 4

    def test_cardiovascular_factor(self):
        """测试心血管因子"""
        factors = {
            "respiration": 400,
            "liver": 1.0,
            "blood": 200,
            "kidney": 0.8,
            "cardiovascular": {"map": 85, "vasopressor": "none"},
            "neurological": 15
        }
        assert calculate_sofa_score(factors) == 0

        factors["cardiovascular"] = {"map": 65, "vasopressor": "none"}
        assert calculate_sofa_score(factors) == 1

        factors["cardiovascular"] = {"map": 85, "vasopressor": "dopamine_low"}
        assert calculate_sofa_score(factors) == 2

        factors["cardiovascular"] = {"map": 85, "vasopressor": "epinephrine"}
        assert calculate_sofa_score(factors) == 4

    def test_neurological_factor(self):
        """测试神经因子（GCS）"""
        factors = {
            "respiration": 400,
            "liver": 1.0,
            "blood": 200,
            "kidney": 0.8,
            "cardiovascular": {"map": 85, "vasopressor": "none"},
            "neurological": 15  # 0分：15
        }
        assert calculate_sofa_score(factors) == 0

        factors["neurological"] = 13
        assert calculate_sofa_score(factors) == 1

        factors["neurological"] = 11
        assert calculate_sofa_score(factors) == 2

        factors["neurological"] = 7
        assert calculate_sofa_score(factors) == 3

        factors["neurological"] = 4
        assert calculate_sofa_score(factors) == 4

    def test_total_score_boundary(self):
        """测试总分边界"""
        # 全正常值
        normal_factors = {
            "respiration": 450,
            "liver": 0.9,
            "blood": 220,
            "kidney": 0.7,
            "cardiovascular": {"map": 85, "vasopressor": "none"},
            "neurological": 15
        }
        assert calculate_sofa_score(normal_factors) == 0

        # 全最高分
        critical_factors = {
            "respiration": 40,
            "liver": 15.0,
            "blood": 20,
            "kidney": 6.5,
            "cardiovascular": {"map": 85, "vasopressor": "norepinephrine"},
            "neurological": 3
        }
        assert calculate_sofa_score(critical_factors) == 24

    def test_clinical_zone(self):
        """测试临床分区"""
        assert get_sofa_clinical_zone(0) == "minor"
        assert get_sofa_clinical_zone(4) == "minor"
        assert get_sofa_clinical_zone(5) == "moderate"
        assert get_sofa_clinical_zone(8) == "moderate"
        assert get_sofa_clinical_zone(9) == "severe"
        assert get_sofa_clinical_zone(12) == "severe"
        assert get_sofa_clinical_zone(13) == "critical"
        assert get_sofa_clinical_zone(20) == "critical"

    def test_multi_organ_failure(self):
        """测试多器官衰竭组合"""
        factors = {
            "respiration": 100,
            "liver": 4.0,
            "blood": 80,
            "kidney": 2.5,
            "cardiovascular": {"map": 85, "vasopressor": "none"},
            "neurological": 12
        }
        score = calculate_sofa_score(factors)
        assert score == 12  # 3+2+3+2+0+2 = 12


if __name__ == "__main__":
    pytest.main([__file__, "-v"])