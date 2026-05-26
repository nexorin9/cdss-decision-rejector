"""
NEWS评分模块单元测试
"""

import pytest

from src.engine.icu_scorer import calculate_news_score, get_news_clinical_zone


class TestNewScoreScorer:
    """NEWS评分计算器测试"""

    def test_respiration_rate_boundaries(self):
        """测试呼吸频率边界值"""
        # NEWS评分因子：呼吸频率
        # ≤8: 3分, 9-11: 1分, 12-20: 0分, 21-24: 2分, ≥25: 3分

        factors = {
            "respiration_rate": 8,
            "spo2": 96,
            "oxygen": "air",
            "mental_status": "alert",
            "temperature": 36.5,
            "systolic_bp": 120
        }
        assert calculate_news_score(factors) == 3  # ≤8

        factors["respiration_rate"] = 11
        assert calculate_news_score(factors) == 1  # 9-11

        factors["respiration_rate"] = 15
        assert calculate_news_score(factors) == 0  # 12-20

        factors["respiration_rate"] = 22
        assert calculate_news_score(factors) == 2  # 21-24

        factors["respiration_rate"] = 28
        assert calculate_news_score(factors) == 3  # ≥25

    def test_spo2_boundaries(self):
        """测试血氧饱和度边界值"""
        base_factors = {
            "respiration_rate": 15,
            "spo2": 96,
            "oxygen": "air",
            "mental_status": "alert",
            "temperature": 36.5,
            "systolic_bp": 120
        }

        base_factors["spo2"] = 90
        assert calculate_news_score(base_factors) == 3  # ≤91: 3分

        base_factors["spo2"] = 93
        assert calculate_news_score(base_factors) == 2  # 92-93: 2分

        base_factors["spo2"] = 95
        assert calculate_news_score(base_factors) == 1  # 94-95: 1分

        base_factors["spo2"] = 97
        assert calculate_news_score(base_factors) == 0  # ≥96: 0分

    def test_oxygen_supplemental(self):
        """测试吸氧因子"""
        factors = {
            "respiration_rate": 15,
            "spo2": 96,
            "oxygen": "supplemental",
            "mental_status": "alert",
            "temperature": 36.5,
            "systolic_bp": 120
        }
        score = calculate_news_score(factors)
        assert score == 2  # 吸氧加2分

    def test_mental_status(self):
        """测试意识状态因子"""
        base_factors = {
            "respiration_rate": 15,
            "spo2": 96,
            "oxygen": "air",
            "mental_status": "alert",
            "temperature": 36.5,
            "systolic_bp": 120
        }

        base_factors["mental_status"] = "alert"
        assert calculate_news_score(base_factors) == 0

        base_factors["mental_status"] = "voice"
        assert calculate_news_score(base_factors) == 1

        base_factors["mental_status"] = "pain"
        assert calculate_news_score(base_factors) == 2

        base_factors["mental_status"] = "unresponsive"
        assert calculate_news_score(base_factors) == 3

    def test_temperature_boundaries(self):
        """测试体温边界值"""
        base_factors = {
            "respiration_rate": 15,
            "spo2": 96,
            "oxygen": "air",
            "mental_status": "alert",
            "temperature": 36.5,
            "systolic_bp": 120
        }

        base_factors["temperature"] = 34.0
        assert calculate_news_score(base_factors) == 3  # ≤35.0: 3分

        base_factors["temperature"] = 35.5
        assert calculate_news_score(base_factors) == 1  # 35.1-36.0: 1分

        base_factors["temperature"] = 37.0
        assert calculate_news_score(base_factors) == 0  # 36.1-38.5: 0分

        base_factors["temperature"] = 38.8
        assert calculate_news_score(base_factors) == 1  # 38.6-39.0: 1分

        base_factors["temperature"] = 40.0
        assert calculate_news_score(base_factors) == 2  # ≥39.1: 2分

    def test_systolic_bp_boundaries(self):
        """测试收缩压边界值"""
        base_factors = {
            "respiration_rate": 15,
            "spo2": 96,
            "oxygen": "air",
            "mental_status": "alert",
            "temperature": 36.5,
            "systolic_bp": 120
        }

        base_factors["systolic_bp"] = 85
        assert calculate_news_score(base_factors) == 3  # ≤90: 3分

        base_factors["systolic_bp"] = 95
        assert calculate_news_score(base_factors) == 2  # 91-100: 2分

        base_factors["systolic_bp"] = 105
        assert calculate_news_score(base_factors) == 1  # 101-110: 1分

        base_factors["systolic_bp"] = 115
        assert calculate_news_score(base_factors) == 0  # 111-219: 0分

        base_factors["systolic_bp"] = 230
        assert calculate_news_score(base_factors) == 3  # ≥220: 3分

    def test_total_score_boundary(self):
        """测试总分边界"""
        # 全正常值
        normal_factors = {
            "respiration_rate": 15,
            "spo2": 96,
            "oxygen": "air",
            "mental_status": "alert",
            "temperature": 36.5,
            "systolic_bp": 120
        }
        assert calculate_news_score(normal_factors) == 0

        # 全最高分
        critical_factors = {
            "respiration_rate": 30,  # 3分
            "spo2": 85,  # 3分
            "oxygen": "supplemental",  # 2分
            "mental_status": "unresponsive",  # 3分
            "temperature": 32.0,  # 3分
            "systolic_bp": 80  # 3分
        }
        assert calculate_news_score(critical_factors) == 17  # 最高17分（实际实现最高17分）

    def test_clinical_zone(self):
        """测试临床分区"""
        assert get_news_clinical_zone(0) == "low"
        assert get_news_clinical_zone(4) == "low"
        assert get_news_clinical_zone(5) == "medium"
        assert get_news_clinical_zone(6) == "medium"
        assert get_news_clinical_zone(7) == "high"
        assert get_news_clinical_zone(8) == "high"
        assert get_news_clinical_zone(9) == "critical"
        assert get_news_clinical_zone(15) == "critical"
        assert get_news_clinical_zone(20) == "critical"

    def test_typical_pneumonia_case(self):
        """测试典型肺炎患者NEWS评分"""
        # 典型肺炎患者参数
        factors = {
            "respiration_rate": 24,  # 2分
            "spo2": 92,  # 2分
            "oxygen": "supplemental",  # 2分
            "mental_status": "alert",  # 0分
            "temperature": 38.8,  # 1分
            "systolic_bp": 95  # 2分
        }
        score = calculate_news_score(factors)
        assert score == 9  # 2+2+2+0+1+2 = 9


if __name__ == "__main__":
    pytest.main([__file__, "-v"])