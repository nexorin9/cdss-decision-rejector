"""
NEWS和SOFA评分计算引擎
NEWS（National Early Warning Score）和SOFA（Sequential Organ Failure Assessment）
是ICU预警的事实标准
"""

from typing import Dict, Any, Optional


# NEWS评分因子权重
NEWS_FACTORS = {
    "respiration_rate": {
        "weight": 3,
        "ranges": [
            (3, 8, 3),    # ≤8: 3分
            (9, 11, 1),   # 9-11: 1分
            (12, 20, 0),  # 12-20: 0分
            (21, 24, 2),  # 21-24: 2分
            (25, 999, 3), # ≥25: 3分
        ]
    },
    "spo2": {
        "weight": 2,
        "ranges": [
            (0, 91, 3),    # ≤91: 3分
            (92, 93, 2),  # 92-93: 2分
            (94, 95, 1),  # 94-95: 1分
            (96, 999, 0), # ≥96: 0分
        ]
    },
    "oxygen": {
        "weight": 2,
        "values": {
            "air": 0,           # 室内空气
            "supplemental": 2,  # 吸氧
        }
    },
    "mental_status": {
        "weight": 3,
        "values": {
            "alert": 0,           # 清醒
            "voice": 1,           # 对声音有反应
            "pain": 2,            # 对疼痛有反应
            "unresponsive": 3,    # 无反应
        }
    },
    "temperature": {
        "weight": 1,
        "ranges": [
            (0, 35.0, 3),    # ≤35.0: 3分
            (35.1, 36.0, 1), # 35.1-36.0: 1分
            (36.1, 38.5, 0), # 36.1-38.5: 0分
            (38.6, 39.0, 1), # 38.6-39.0: 1分
            (39.1, 999, 2),  # ≥39.1: 2分
        ]
    },
    "systolic_bp": {
        "weight": 3,
        "ranges": [
            (0, 90, 3),     # ≤90: 3分
            (91, 100, 2),   # 91-100: 2分
            (101, 110, 1),  # 101-110: 1分
            (111, 219, 0), # 111-219: 0分
            (220, 999, 3),  # ≥220: 3分
        ]
    }
}


def _calculate_factor_score(factor_name: str, value: Any) -> int:
    """
    计算单个因子的得分

    Args:
        factor_name: 因子名称
        value: 因子值

    Returns:
        该因子的得分
    """
    if factor_name not in NEWS_FACTORS:
        return 0

    factor_config = NEWS_FACTORS[factor_name]

    # 分类变量（有固定值映射）
    if "values" in factor_config:
        return factor_config["values"].get(value, 0)

    # 连续变量（按范围计分）
    if "ranges" in factor_config:
        try:
            num_value = float(value)
        except (TypeError, ValueError):
            return 0

        for min_val, max_val, score in factor_config["ranges"]:
            if min_val <= num_value <= max_val:
                return score

    return 0


def calculate_news_score(factors_dict: Dict[str, Any]) -> int:
    """
    计算NEWS评分

    Args:
        factors_dict: 包含各因子原始值的字典
            - respiration_rate: 呼吸频率（次/分钟）
            - spo2: 血氧饱和度（%）
            - oxygen: 是否吸氧（air/supplemental）
            - mental_status: 意识状态（alert/voice/pain/unresponsive）
            - temperature: 体温（℃）
            - systolic_bp: 收缩压（mmHg）

    Returns:
        NEWS总分（0-20）
    """
    score = 0

    for factor_name in NEWS_FACTORS.keys():
        if factor_name in factors_dict:
            factor_score = _calculate_factor_score(factor_name, factors_dict[factor_name])
            score += factor_score

    return min(score, 20)  # NEWS最高20分


def get_news_clinical_zone(score: int) -> str:
    """
    根据NEWS评分返回临床分区

    Args:
        score: NEWS评分（0-20）

    Returns:
        临床分区字符串：low/medium/high/critical
    """
    if score <= 4:
        return "low"
    elif score <= 6:
        return "medium"
    elif score <= 8:
        return "high"
    else:
        return "critical"


# SOFA评分因子配置
SOFA_FACTORS = {
    "respiration": {
        # PaO2/FiO2 (mmHg)
        "ranges": [
            (0, 53, 4),
            (54, 107, 3),
            (108, 149, 2),
            (150, 239, 1),
            (240, 999, 0),
        ]
    },
    "liver": {
        # 胆红素 (mg/dL)
        "ranges": [
            (0, 1.2, 0),
            (1.2, 1.9, 1),
            (2.0, 5.9, 2),
            (6.0, 11.9, 3),
            (12.0, 999, 4),
        ]
    },
    "blood": {
        # 血小板 (×10^3/μL)
        "ranges": [
            (0, 49, 4),
            (50, 99, 3),
            (100, 149, 2),
            (150, 199, 1),
            (200, 999, 0),
        ]
    },
    "kidney": {
        # 肌酐 (mg/dL) 或 尿量
        "ranges": [
            (0, 1.1, 0),
            (1.2, 1.9, 1),
            (2.0, 3.4, 2),
            (3.5, 4.9, 3),
            (5.0, 999, 4),
        ]
    },
    "cardiovascular": {
        # 平均动脉压 / 血管活性药物
        "ranges_map": [
            (0, 70, 1),
            (71, 999, 0),
        ],
        "vasopressor": {
            "none": 0,
            "dopamine_low": 2,
            "dopamine_mid": 3,
            "epinephrine": 4,
            "norepinephrine": 4,
        }
    },
    "neurological": {
        # GCS评分
        "ranges": [
            (15, 15, 0),
            (13, 14, 1),
            (10, 12, 2),
            (6, 9, 3),
            (0, 5, 4),
        ]
    }
}


def _calculate_sofa_factor(factor_name: str, value: Any) -> int:
    """计算SOFA单个因子得分"""
    if factor_name not in SOFA_FACTORS:
        return 0

    factor_config = SOFA_FACTORS[factor_name]

    if factor_name == "cardiovascular":
        # 心血管系统：考虑血管活性药物
        if isinstance(value, dict):
            map_score = 0
            if "map" in value:
                try:
                    map_val = float(value["map"])
                    for min_val, max_val, score in factor_config["ranges_map"]:
                        if min_val <= map_val <= max_val:
                            map_score = score
                            break
                except (TypeError, ValueError):
                    pass

            if "vasopressor" in value and value["vasopressor"] != "none":
                vaso_score = factor_config["vasopressor"].get(value["vasopressor"], 0)
                return max(map_score, vaso_score)
            return map_score
        return 0

    if "ranges" in factor_config:
        try:
            num_value = float(value)
        except (TypeError, ValueError):
            return 0

        for min_val, max_val, score in factor_config["ranges"]:
            if min_val <= num_value <= max_val:
                return score

    return 0


def calculate_sofa_score(factors_dict: Dict[str, Any]) -> int:
    """
    计算SOFA评分

    Args:
        factors_dict: 包含各器官系统因子原始值的字典
            - respiration: PaO2/FiO2 (mmHg)
            - liver: 胆红素 (mg/dL)
            - blood: 血小板 (×10^3/μL)
            - kidney: 肌酐 (mg/dL)
            - cardiovascular: 平均动脉压或血管活性药物
            - neurological: GCS评分

    Returns:
        SOFA总分（0-24）
    """
    score = 0

    for factor_name in SOFA_FACTORS.keys():
        if factor_name in factors_dict:
            factor_score = _calculate_sofa_factor(factor_name, factors_dict[factor_name])
            score += factor_score

    return min(score, 24)  # SOFA最高24分


def get_sofa_clinical_zone(score: int) -> str:
    """
    根据SOFA评分返回临床分区

    Args:
        score: SOFA评分（0-24）

    Returns:
        临床分区字符串
    """
    if score <= 4:
        return "minor"
    elif score <= 8:
        return "moderate"
    elif score <= 12:
        return "severe"
    else:
        return "critical"