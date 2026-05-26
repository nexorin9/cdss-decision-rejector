"""
CDSS API路由
实现Override、ICU预警、配置查询等API
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

from .models import (
    OverrideRequest, OverrideResponse,
    ICUAlertRequest, ICUAlertResponse,
    OverrideRecord, ICUAlertRecord
)
from ..data.mock_config import get_cdss_config, get_config_by_scene_id
from ..engine.audit_logger import get_audit_logger
from ..engine.icu_scorer import calculate_news_score, get_news_clinical_zone
from ..engine.confidence import get_confidence_distribution

# 创建路由
router = APIRouter(prefix="/api", tags=["CDSS"])

# 数据文件路径
BASE_DIR = Path(__file__).parent.parent.parent


# ============ Override API ============

@router.post("/override", response_model=OverrideResponse, status_code=201)
async def submit_override(request: OverrideRequest):
    """
    提交Override记录

    Args:
        request: Override请求数据

    Returns:
        OverrideResponse: 包含记录ID和成功标识
    """
    # 验证医生ID和医嘱ID必填
    if not request.doctor_id:
        raise HTTPException(status_code=422, detail="doctor_id is required")
    if not request.order_id:
        raise HTTPException(status_code=422, detail="order_id is required")
    if not request.override_reason_category:
        raise HTTPException(status_code=422, detail="override_reason_category is required")

    # 创建OverrideRecord
    override_record = OverrideRecord(
        timestamp=datetime.now(),
        doctor_id=request.doctor_id,
        patient_id=request.patient_id,
        order_id=request.order_id,
        ai_suggestion=request.ai_suggestion,
        override_reason_category=request.override_reason_category,
        override_reason_text=request.override_reason_text,
        confidence_change=request.confidence_change
    )

    # 写入审计日志
    try:
        audit_logger = get_audit_logger()
        record_id = audit_logger.write_override(override_record.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to write audit log: {str(e)}")

    return OverrideResponse(
        record_id=record_id,
        success=True,
        message="Override record saved successfully"
    )


@router.get("/override", response_model=List[Dict[str, Any]])
async def query_override(
    start_time: Optional[str] = Query(None, description="开始时间（ISO格式）"),
    end_time: Optional[str] = Query(None, description="结束时间（ISO格式）"),
    doctor_id: Optional[str] = Query(None, description="医生ID"),
    department: Optional[str] = Query(None, description="科室")
):
    """
    查询Override记录

    Args:
        start_time: 开始时间
        end_time: 结束时间
        doctor_id: 医生ID
        department: 科室

    Returns:
        符合条件的Override记录列表
    """
    try:
        audit_logger = get_audit_logger()
        records = audit_logger.query(
            start_time=start_time,
            end_time=end_time,
            doctor_id=doctor_id,
            department=department,
            record_type="override"
        )
        return records
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to query records: {str(e)}")


# ============ ICU Alert API ============

@router.post("/icu-alert", response_model=ICUAlertResponse)
async def submit_icu_alert(request: ICUAlertRequest):
    """
    提交ICU预警评分，计算置信度分布

    Args:
        request: ICU预警请求数据

    Returns:
        ICUAlertResponse: 包含NEWS评分和置信度分布
    """
    if not request.nurse_id:
        raise HTTPException(status_code=422, detail="nurse_id is required")
    if not request.patient_id:
        raise HTTPException(status_code=422, detail="patient_id is required")
    if not request.news_factors:
        raise HTTPException(status_code=422, detail="news_factors is required")

    # 计算NEWS评分
    try:
        news_score = calculate_news_score(request.news_factors)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Invalid news_factors: {str(e)}")

    clinical_zone = get_news_clinical_zone(news_score)

    # 计算置信度分布
    confidence_dist = get_confidence_distribution(news_factors=request.news_factors)

    # 如果有响应动作，记录到审计日志
    if request.response_action:
        icu_record = ICUAlertRecord(
            timestamp=datetime.now(),
            nurse_id=request.nurse_id,
            patient_id=request.patient_id,
            news_score=news_score,
            news_factors=request.news_factors,
            sofa_score=request.sofa_factors.get("sofa_score") if request.sofa_factors else None,
            sofa_factors=request.sofa_factors,
            confidence_distribution=confidence_dist,
            response_action=request.response_action,
            response_time=datetime.now()
        )
        try:
            audit_logger = get_audit_logger()
            audit_logger.write_icu_alert(icu_record.to_dict())
        except Exception:
            pass  # 不因为写入失败而影响主流程

    return ICUAlertResponse(
        patient_id=request.patient_id,
        news_score=news_score,
        clinical_zone=clinical_zone,
        confidence_distribution=confidence_dist,
        success=True
    )


@router.get("/icu-alert/{patient_id}", response_model=ICUAlertResponse)
async def get_icu_alert(patient_id: str):
    """
    获取指定患者的最新ICU预警信息

    Args:
        patient_id: 患者ID

    Returns:
        最新置信度分布信息
    """
    try:
        audit_logger = get_audit_logger()
        records = audit_logger.query(
            nurse_id=None,
            record_type="icu_alert"
        )

        # 过滤该患者的记录并按时间倒序
        patient_records = [r for r in records if r.get("patient_id") == patient_id]
        patient_records.sort(key=lambda x: x.get("written_at", ""), reverse=True)

        if not patient_records:
            raise HTTPException(status_code=404, detail=f"No ICU alert records for patient {patient_id}")

        latest = patient_records[0]
        return ICUAlertResponse(
            patient_id=latest.get("patient_id"),
            news_score=latest.get("news_score", 0),
            clinical_zone=get_news_clinical_zone(latest.get("news_score", 0)),
            confidence_distribution=latest.get("confidence_distribution", {}),
            success=True
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ Config API ============

@router.get("/config", response_model=List[Dict[str, Any]])
async def get_all_config():
    """
    获取所有CDSS场景配置

    Returns:
        配置列表
    """
    return get_cdss_config()


@router.get("/config/{scene_id}", response_model=Dict[str, Any])
async def get_config(scene_id: str):
    """
    获取指定场景配置

    Args:
        scene_id: 场景ID

    Returns:
        该场景的配置
    """
    config = get_config_by_scene_id(scene_id)
    if config is None:
        raise HTTPException(status_code=404, detail=f"Scene {scene_id} not found")
    return config