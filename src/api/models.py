"""
CDSS审计记录数据模型
定义Override和ICU预警的Pydantic模型，确保字段完整且符合飞检/内审要求
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator


class OverrideRecord(BaseModel):
    """Override审计记录模型"""
    timestamp: datetime = Field(default_factory=datetime.now, description="操作时间戳")
    doctor_id: str = Field(..., description="医生ID")
    patient_id: str = Field(..., description="患者ID占位符")
    order_id: str = Field(..., description="医嘱ID")
    ai_suggestion: Dict[str, Any] = Field(..., description="AI建议内容")
    # ai_suggestion 包含: review_level (拦截/警告/仅记录), reason (理由文本), confidence (置信度)
    override_reason_category: str = Field(..., description="Override理由分类")
    # 预设分类：patient_individual_diff / emergency / data_lag / other
    override_reason_text: Optional[str] = Field(None, description="自由文本理由")
    confidence_change: Optional[str] = Field(None, description="置信度变化描述")

    @field_validator('override_reason_category')
    @classmethod
    def validate_category(cls, v):
        allowed = ['patient_individual_diff', 'emergency', 'data_lag', 'other']
        if v not in allowed:
            raise ValueError(f"override_reason_category must be one of {allowed}")
        return v

    @field_validator('ai_suggestion')
    @classmethod
    def validate_ai_suggestion(cls, v):
        if 'review_level' not in v:
            raise ValueError("ai_suggestion must contain 'review_level'")
        return v

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典"""
        return {
            "timestamp": self.timestamp.isoformat(),
            "doctor_id": self.doctor_id,
            "patient_id": self.patient_id,
            "order_id": self.order_id,
            "ai_suggestion": self.ai_suggestion,
            "override_reason_category": self.override_reason_category,
            "override_reason_text": self.override_reason_text,
            "confidence_change": self.confidence_change
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OverrideRecord":
        """从字典反序列化"""
        if isinstance(data.get("timestamp"), str):
            data["timestamp"] = datetime.fromisoformat(data["timestamp"])
        return cls(**data)


class ICUAlertRecord(BaseModel):
    """ICU预警记录模型"""
    timestamp: datetime = Field(default_factory=datetime.now, description="操作时间戳")
    nurse_id: str = Field(..., description="护士ID")
    patient_id: str = Field(..., description="患者ID占位符")
    news_score: int = Field(..., ge=0, le=20, description="NEWS评分0-20")
    news_factors: Dict[str, Any] = Field(..., description="NEWS各因子原始值")
    sofa_score: Optional[int] = Field(None, ge=0, le=24, description="SOFA评分0-24")
    sofa_factors: Optional[Dict[str, Any]] = Field(None, description="SOFA各因子原始值")
    confidence_distribution: Dict[str, Any] = Field(..., description="置信度分布")
    # confidence_distribution 包含: critical, high, medium, low (百分比), 以及可选的 news_score, clinical_zone
    response_action: Optional[str] = Field(None, description="响应动作")
    # response_action: confirm / delay / no_response
    response_time: Optional[datetime] = Field(None, description="响应时间")

    @field_validator('news_score')
    @classmethod
    def validate_news_score(cls, v):
        if v < 0 or v > 20:
            raise ValueError("news_score must be between 0 and 20")
        return v

    @field_validator('confidence_distribution')
    @classmethod
    def validate_confidence_distribution(cls, v):
        required_keys = ['critical', 'high', 'medium', 'low']
        for key in required_keys:
            if key not in v:
                raise ValueError(f"confidence_distribution must contain '{key}'")
        return v

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典"""
        result = {
            "timestamp": self.timestamp.isoformat(),
            "nurse_id": self.nurse_id,
            "patient_id": self.patient_id,
            "news_score": self.news_score,
            "news_factors": self.news_factors,
            "confidence_distribution": self.confidence_distribution,
        }
        if self.sofa_score is not None:
            result["sofa_score"] = self.sofa_score
        if self.sofa_factors is not None:
            result["sofa_factors"] = self.sofa_factors
        if self.response_action is not None:
            result["response_action"] = self.response_action
        if self.response_time is not None:
            result["response_time"] = self.response_time.isoformat()
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ICUAlertRecord":
        """从字典反序列化"""
        if isinstance(data.get("timestamp"), str):
            data["timestamp"] = datetime.fromisoformat(data["timestamp"])
        if isinstance(data.get("response_time"), str):
            data["response_time"] = datetime.fromisoformat(data["response_time"])
        return cls(**data)


# 用于API请求的模型
class OverrideRequest(BaseModel):
    """Override请求模型（API输入）"""
    doctor_id: str
    patient_id: str
    order_id: str
    ai_suggestion: Dict[str, Any]
    override_reason_category: str
    override_reason_text: Optional[str] = None
    confidence_change: Optional[str] = None


class ICUAlertRequest(BaseModel):
    """ICU预警请求模型（API输入）"""
    nurse_id: str
    patient_id: str
    news_factors: Dict[str, Any]
    sofa_factors: Optional[Dict[str, Any]] = None
    response_action: Optional[str] = None


# 用于API响应的模型
class OverrideResponse(BaseModel):
    """Override响应模型"""
    record_id: str
    success: bool
    message: str


class ICUAlertResponse(BaseModel):
    """ICU预警响应模型"""
    patient_id: str
    news_score: int
    clinical_zone: str
    confidence_distribution: Dict[str, Any]
    success: bool