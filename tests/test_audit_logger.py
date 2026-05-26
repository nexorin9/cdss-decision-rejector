"""
审计日志模块单元测试
"""

import json
import tempfile
import os
from pathlib import Path
from datetime import datetime
import threading
import time

import pytest

from src.engine.audit_logger import AuditLogger, get_audit_logger


class TestAuditLogger:
    """审计日志写入器测试"""

    @pytest.fixture
    def temp_log_file(self):
        """创建临时日志文件"""
        fd, path = tempfile.mkstemp(suffix='.jsonl')
        os.close(fd)
        yield path
        # 清理
        try:
            os.unlink(path)
            lock_file = path + '.lock'
            if os.path.exists(lock_file):
                os.unlink(lock_file)
        except:
            pass

    @pytest.fixture
    def audit_logger(self, temp_log_file):
        """创建审计日志器实例"""
        return AuditLogger(log_file=temp_log_file)

    def test_write_override(self, audit_logger, temp_log_file):
        """测试写入Override记录"""
        record = {
            "doctor_id": "DOC001",
            "patient_id": "PAT001",
            "order_id": "ORD001",
            "ai_suggestion": {
                "review_level": "warning",
                "reason": "剂量超出推荐范围"
            },
            "override_reason_category": "patient_individual_diff"
        }

        record_id = audit_logger.write_override(record)

        assert record_id is not None
        assert os.path.exists(temp_log_file)

        # 验证文件内容
        with open(temp_log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            assert len(lines) == 1
            saved_record = json.loads(lines[0])
            assert saved_record["record_type"] == "override"
            assert saved_record["doctor_id"] == "DOC001"

    def test_write_icu_alert(self, audit_logger, temp_log_file):
        """测试写入ICU预警记录"""
        record = {
            "nurse_id": "NUR001",
            "patient_id": "ICU001",
            "news_score": 8,
            "news_factors": {
                "respiration_rate": 22,
                "spo2": 94
            },
            "confidence_distribution": {
                "critical": 0.3,
                "high": 0.4,
                "medium": 0.2,
                "low": 0.1
            }
        }

        record_id = audit_logger.write_icu_alert(record)

        assert record_id is not None

        with open(temp_log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            assert len(lines) == 1
            saved_record = json.loads(lines[0])
            assert saved_record["record_type"] == "icu_alert"
            assert saved_record["nurse_id"] == "NUR001"

    def test_query_by_time_range(self, audit_logger, temp_log_file):
        """测试按时间范围查询"""
        # 写入两条记录
        record1 = {
            "doctor_id": "DOC001",
            "patient_id": "PAT001",
            "order_id": "ORD001",
            "ai_suggestion": {"review_level": "warning", "reason": "test"},
            "override_reason_category": "patient_individual_diff"
        }
        record2 = {
            "doctor_id": "DOC002",
            "patient_id": "PAT002",
            "order_id": "ORD002",
            "ai_suggestion": {"review_level": "warning", "reason": "test"},
            "override_reason_category": "emergency"
        }

        audit_logger.write_override(record1)
        time.sleep(0.01)  # 确保时间戳不同
        audit_logger.write_override(record2)

        # 查询所有
        results = audit_logger.query()
        assert len(results) == 2

        # 按时间范围查询
        start_time = results[0]["written_at"]
        end_time = results[1]["written_at"]
        results = audit_logger.query_by_time_range(start_time, end_time)
        assert len(results) == 2

    def test_query_by_doctor(self, audit_logger, temp_log_file):
        """测试按医生ID查询"""
        record1 = {
            "doctor_id": "DOC001",
            "patient_id": "PAT001",
            "order_id": "ORD001",
            "ai_suggestion": {"review_level": "warning", "reason": "test"},
            "override_reason_category": "patient_individual_diff"
        }
        record2 = {
            "doctor_id": "DOC002",
            "patient_id": "PAT002",
            "order_id": "ORD002",
            "ai_suggestion": {"review_level": "warning", "reason": "test"},
            "override_reason_category": "emergency"
        }

        audit_logger.write_override(record1)
        audit_logger.write_override(record2)

        results = audit_logger.query_by_doctor("DOC001")
        assert len(results) == 1
        assert results[0]["doctor_id"] == "DOC001"

    def test_query_by_nurse(self, audit_logger, temp_log_file):
        """测试按护士ID查询"""
        record1 = {
            "nurse_id": "NUR001",
            "patient_id": "ICU001",
            "news_score": 8,
            "news_factors": {"respiration_rate": 22, "spo2": 94},
            "confidence_distribution": {"critical": 0.3, "high": 0.4, "medium": 0.2, "low": 0.1}
        }
        record2 = {
            "nurse_id": "NUR002",
            "patient_id": "ICU002",
            "news_score": 5,
            "news_factors": {"respiration_rate": 18, "spo2": 97},
            "confidence_distribution": {"critical": 0.1, "high": 0.2, "medium": 0.4, "low": 0.3}
        }

        audit_logger.write_icu_alert(record1)
        audit_logger.write_icu_alert(record2)

        results = audit_logger.query_by_nurse("NUR001")
        assert len(results) == 1
        assert results[0]["nurse_id"] == "NUR001"

    def test_concurrent_write(self, temp_log_file):
        """测试并发写入"""
        logger1 = AuditLogger(log_file=temp_log_file)
        logger2 = AuditLogger(log_file=temp_log_file)

        record = {
            "doctor_id": "DOC001",
            "patient_id": "PAT001",
            "order_id": "ORD001",
            "ai_suggestion": {"review_level": "warning", "reason": "test"},
            "override_reason_category": "patient_individual_diff"
        }

        def write_records(logger, count):
            for i in range(count):
                r = record.copy()
                r["order_id"] = f"ORD{i:03d}"
                logger.write_override(r)

        # 并发写入
        t1 = threading.Thread(target=write_records, args=(logger1, 5))
        t2 = threading.Thread(target=write_records, args=(logger2, 5))

        t1.start()
        t2.start()
        t1.join()
        t2.join()

        # 验证总记录数
        logger_check = AuditLogger(log_file=temp_log_file)
        count = logger_check.get_record_count()
        assert count == 10

    def test_jsonl_format(self, audit_logger, temp_log_file):
        """测试JSONL格式正确性"""
        record = {
            "doctor_id": "DOC001",
            "patient_id": "PAT001",
            "order_id": "ORD001",
            "ai_suggestion": {"review_level": "warning", "reason": "测试中文"},
            "override_reason_category": "patient_individual_diff"
        }

        audit_logger.write_override(record)

        with open(temp_log_file, 'r', encoding='utf-8') as f:
            for line in f:
                # 每行应该是合法的JSON
                obj = json.loads(line)
                assert isinstance(obj, dict)
                assert "record_id" in obj
                assert "written_at" in obj

    def test_get_audit_logger_singleton(self):
        """测试全局审计日志器单例模式"""
        logger1 = get_audit_logger()
        logger2 = get_audit_logger()
        assert logger1 is logger2