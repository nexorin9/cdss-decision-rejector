"""
置信度分布模块单元测试
"""

import pytest

from src.engine.confidence import (
    ConfidenceDistribution,
    get_confidence_distribution
)


class TestConfidenceDistribution:
    """置信度分布计算器测试"""

    def test_news_zero_low_zone(self):
        """测试NEWS=0时全概率应在低区间"""
        calculator = ConfidenceDistribution(news_score=0)
        result = calculator.calculate()

        # NEWS=0时应该在低分区概率最高
        assert result["low"] > result["high"]
        assert result["low"] > result["medium"]
        assert result["low"] > result["critical"]

    def test_news_high_critical_zone(self):
        """测试NEWS=9+时大部分概率应在危急区间"""
        calculator = ConfidenceDistribution(news_score=12)
        result = calculator.calculate()

        # NEWS高分区时危急区概率应该较高
        assert result["critical"] > 0.3

    def test_distribution_sum_to_one(self):
        """测试各区间概率和为1"""
        calculator = ConfidenceDistribution(news_score=5)
        result = calculator.calculate()

        total = result["critical"] + result["high"] + result["medium"] + result["low"]
        assert abs(total - 1.0) < 0.01

    def test_to_distribution_dict(self):
        """测试输出格式"""
        calculator = ConfidenceDistribution(
            news_factors={
                "respiration_rate": 18,
                "spo2": 96,
                "oxygen": "air",
                "mental_status": "alert",
                "temperature": 36.5,
                "systolic_bp": 120
            }
        )
        result = calculator.to_distribution_dict()

        assert "critical" in result
        assert "high" in result
        assert "medium" in result
        assert "low" in result
        assert "news_score" in result
        assert "clinical_zone" in result

        # 百分比应该合理
        assert result["critical"] <= 100
        assert result["high"] <= 100
        assert result["medium"] <= 100
        assert result["low"] <= 100

    def test_get_confidence_distribution_function(self):
        """测试便捷函数"""
        result = get_confidence_distribution(news_score=7)

        assert isinstance(result, dict)
        assert "news_score" in result
        assert result["news_score"] == 7
        assert "clinical_zone" in result

    def test_news_score_calculation(self):
        """测试从因子计算评分"""
        calculator = ConfidenceDistribution(
            news_factors={
                "respiration_rate": 22,  # 2分
                "spo2": 93,  # 1分
                "oxygen": "supplemental",  # 2分
                "mental_status": "alert",  # 0分
                "temperature": 38.8,  # 1分
                "systolic_bp": 95  # 2分
            }
        )

        # 2+2+2+0+1+2 = 9分
        assert calculator.news_score == 9

    def test_all_zones_sum_to_hundred(self):
        """测试输出百分比和为100"""
        result = get_confidence_distribution(news_score=5)

        total = result["critical"] + result["high"] + result["medium"] + result["low"]
        assert abs(total - 100) < 0.2  # 允许0.2的浮点误差

    def test_different_scores_different_distributions(self):
        """测试不同NEWS评分产生不同分布"""
        result_low = get_confidence_distribution(news_score=2)
        result_high = get_confidence_distribution(news_score=12)

        # 高分区和低分区的分布应该明显不同
        assert result_low["low"] > result_high["low"]
        assert result_high["critical"] > result_low["critical"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])