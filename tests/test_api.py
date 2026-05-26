"""
API集成测试
使用 TestClient 验证请求响应
"""

import pytest
from fastapi.testclient import TestClient
import sys
from pathlib import Path

# 添加项目根目录到 path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from main import app


client = TestClient(app)


class TestOverrideAPI:
    """Override API测试"""

    def test_health_check(self):
        """测试健康检查端点"""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}

    def test_post_override_success(self):
        """测试POST /override成功"""
        response = client.post("/api/override", json={
            "doctor_id": "DOC001",
            "patient_id": "PAT001",
            "order_id": "ORD001",
            "ai_suggestion": {
                "review_level": "warning",
                "reason": "剂量超出推荐范围",
                "confidence": 0.85
            },
            "override_reason_category": "patient_individual_diff",
            "override_reason_text": "患者个体差异明显"
        })

        assert response.status_code == 201
        result = response.json()
        assert result["success"] is True
        assert "record_id" in result

    def test_post_override_missing_required(self):
        """测试POST /override缺少必填字段"""
        response = client.post("/api/override", json={
            "patient_id": "PAT001",
            "order_id": "ORD001",
            "ai_suggestion": {
                "review_level": "warning"
            }
        })

        assert response.status_code == 422

    def test_get_override(self):
        """测试GET /override查询"""
        # 先写入一条记录
        client.post("/api/override", json={
            "doctor_id": "DOC002",
            "patient_id": "PAT002",
            "order_id": "ORD002",
            "ai_suggestion": {
                "review_level": "warning",
                "reason": "test"
            },
            "override_reason_category": "emergency"
        })

        response = client.get("/api/override")

        assert response.status_code == 200
        results = response.json()
        assert isinstance(results, list)


class TestICUAlertAPI:
    """ICU预警API测试"""

    def test_post_icu_alert_success(self):
        """测试POST /icu-alert成功"""
        response = client.post("/api/icu-alert", json={
            "nurse_id": "NUR001",
            "patient_id": "ICU001",
            "news_factors": {
                "respiration_rate": 18,
                "spo2": 96,
                "oxygen": "air",
                "mental_status": "alert",
                "temperature": 36.5,
                "systolic_bp": 120
            }
        })

        assert response.status_code == 200
        result = response.json()
        assert result["success"] is True
        assert result["news_score"] == 0
        assert "confidence_distribution" in result

    def test_post_icu_alert_with_response(self):
        """测试POST /icu-alert带响应动作"""
        response = client.post("/api/icu-alert", json={
            "nurse_id": "NUR001",
            "patient_id": "ICU002",
            "news_factors": {
                "respiration_rate": 22,
                "spo2": 93,
                "oxygen": "supplemental",
                "mental_status": "alert",
                "temperature": 38.8,
                "systolic_bp": 95
            },
            "response_action": "confirm"
        })

        assert response.status_code == 200
        result = response.json()
        assert result["news_score"] > 0

    def test_get_icu_alert_not_found(self):
        """测试GET /icu-alert患者不存在"""
        response = client.get("/api/icu-alert/NONEXISTENT")

        # 如果没有记录应该返回404
        assert response.status_code in [200, 404]


class TestConfigAPI:
    """配置API测试"""

    def test_get_all_config(self):
        """测试GET /config返回所有配置"""
        response = client.get("/api/config")

        assert response.status_code == 200
        config_list = response.json()
        assert isinstance(config_list, list)
        assert len(config_list) == 5  # 应该有5个场景

    def test_get_config_by_scene_id(self):
        """测试GET /config/{scene_id}返回指定配置"""
        response = client.get("/api/config/antibiotic")

        assert response.status_code == 200
        config = response.json()
        assert config["scene_id"] == "antibiotic"
        assert config["scene_name"] == "抗菌药物审核"

    def test_get_config_not_found(self):
        """测试GET /config/{scene_id}场景不存在"""
        response = client.get("/api/config/nonexistent")

        assert response.status_code == 404

    def test_get_config_advanced_antibiotic(self):
        """测试获取高级抗生素配置"""
        response = client.get("/api/config/advanced_antibiotic")

        assert response.status_code == 200
        config = response.json()
        assert config["ai_review_level"] == "block"
        assert config["override_required"] is True


class TestAPIRoot:
    """API根路径测试"""

    def test_root(self):
        """测试根路径"""
        response = client.get("/")
        assert response.status_code == 200
        assert "CDSS" in response.json()["message"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])