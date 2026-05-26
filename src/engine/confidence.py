"""
置信度分布计算模块
基于NEWS/SOFA临床分区和高斯建模，展示预警置信度分布而非单一阈值
"""

import math
from typing import Dict, Any

from .icu_scorer import calculate_news_score, get_news_clinical_zone, get_sofa_clinical_zone


class ConfidenceDistribution:
    """
    置信度分布计算器
    基于临床分区边界和高斯建模，计算预警置信度分布
    """

    # NEWS临床分区边界
    NEWS_ZONES = {
        "low": (0, 4),
        "medium": (5, 6),
        "high": (7, 8),
        "critical": (9, 20)
    }

    # 置信度分布概率参数（基于临床经验的简化高斯建模）
    # 每个分区的均值和标准差
    ZONE_PARAMS = {
        "low": {"mean": 2, "std": 1.5},
        "medium": {"mean": 5.5, "std": 0.8},
        "high": {"mean": 7.5, "std": 0.6},
        "critical": {"mean": 11, "std": 1.5}
    }

    def __init__(self, news_factors: Dict[str, Any] = None, news_score: int = None):
        """
        初始化置信度分布计算器

        Args:
            news_factors: NEWS各因子原始值字典
            news_score: 直接传入NEWS评分（如果已有）
        """
        self.news_factors = news_factors
        self._news_score = news_score
        self._distribution = None

    @property
    def news_score(self) -> int:
        """获取NEWS评分（如果尚未计算则先计算）"""
        if self._news_score is None and self.news_factors is not None:
            self._news_score = calculate_news_score(self.news_factors)
        return self._news_score or 0

    def gaussian_model(self, score: float, mean: float, std: float) -> float:
        """
        简化高斯建模概率密度

        Args:
            score: 评分值
            mean: 均值
            std: 标准差

        Returns:
            概率密度值
        """
        if std <= 0:
            return 0.0
        # 标准化高斯概率密度
        exponent = -((score - mean) ** 2) / (2 * std ** 2)
        return math.exp(exponent) / (std * math.sqrt(2 * math.pi))

    def calculate(self) -> Dict[str, float]:
        """
        计算置信度分布

        Returns:
            包含各区间概率的字典：critical, high, medium, low
        """
        score = self.news_score

        # 计算各分区的概率密度
        densities = {}
        for zone, params in self.ZONE_PARAMS.items():
            # 使用该分区的均值作为代表值计算概率密度
            density = self.gaussian_model(score, params["mean"], params["std"])
            densities[zone] = density

        # 归一化得到概率分布
        total = sum(densities.values())
        if total <= 0:
            # 防止除零，返回均匀分布
            self._distribution = {
                "critical": 0.25,
                "high": 0.25,
                "medium": 0.25,
                "low": 0.25
            }
        else:
            self._distribution = {
                zone: dens / total for zone, dens in densities.items()
            }

        # 应用临床先验调整
        self._apply_clinical_prior()

        return self._distribution

    def _apply_clinical_prior(self):
        """
        应用临床先验调整概率分布
        基于NEWS评分区的实际分布统计进行调整
        """
        if self._distribution is None:
            return

        score = self.news_score
        zone = get_news_clinical_zone(score)

        # 根据当前评分所在分区，调整该分区概率
        # 临床实际中，高分区应该更集中在高分区
        if zone == "critical":
            # 危急情况：高区/危急区概率更高
            self._distribution["critical"] = min(0.85, self._distribution["critical"] * 1.3)
            self._distribution["high"] *= 0.8
            self._distribution["medium"] *= 0.5
            self._distribution["low"] *= 0.3
        elif zone == "high":
            self._distribution["high"] = min(0.70, self._distribution["high"] * 1.2)
            self._distribution["critical"] *= 0.7
            self._distribution["medium"] *= 0.8
            self._distribution["low"] *= 0.4
        elif zone == "medium":
            self._distribution["medium"] = min(0.55, self._distribution["medium"] * 1.1)
            self._distribution["high"] *= 0.9
            self._distribution["critical"] *= 0.4
            self._distribution["low"] *= 0.7
        else:
            self._distribution["low"] = min(0.60, self._distribution["low"] * 1.1)
            self._distribution["critical"] *= 0.2
            self._distribution["high"] *= 0.5
            self._distribution["medium"] *= 0.7

        # 再次归一化
        total = sum(self._distribution.values())
        if total > 0:
            self._distribution = {
                zone: prob / total for zone, prob in self._distribution.items()
            }

    def to_distribution_dict(self) -> Dict[str, float]:
        """
        输出前端可视化所需格式

        Returns:
            包含 percentage（百分比）和其他元数据的字典
        """
        if self._distribution is None:
            self.calculate()

        return {
            "critical": round(self._distribution["critical"] * 100, 1),
            "high": round(self._distribution["high"] * 100, 1),
            "medium": round(self._distribution["medium"] * 100, 1),
            "low": round(self._distribution["low"] * 100, 1),
            "news_score": self.news_score,
            "clinical_zone": get_news_clinical_zone(self.news_score)
        }


def get_confidence_distribution(news_factors: Dict[str, Any] = None, news_score: int = None) -> Dict[str, Any]:
    """
    获取置信度分布（便捷函数）

    Args:
        news_factors: NEWS各因子原始值字典
        news_score: 直接传入NEWS评分

    Returns:
        前端可视化所需格式的字典
    """
    calculator = ConfidenceDistribution(news_factors=news_factors, news_score=news_score)
    return calculator.to_distribution_dict()