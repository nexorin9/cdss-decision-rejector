"""
JSONL格式审计日志写入模块
审计日志是医疗AI合规刚需，须可靠、可追溯
"""

import json
import threading
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

from filelock import FileLock


class AuditLogger:
    """审计日志写入器"""

    def __init__(self, log_file: str = None):
        """
        初始化审计日志写入器

        Args:
            log_file: 审计日志文件路径，默认为 data/audit_logs.jsonl
        """
        if log_file is None:
            base_dir = Path(__file__).parent.parent.parent / "data"
            base_dir.mkdir(exist_ok=True)
            log_file = base_dir / "audit_logs.jsonl"
        else:
            log_file = Path(log_file)

        self.log_file = log_file
        self.lock_file = Path(str(log_file) + ".lock")
        self._lock = threading.Lock()
        self._file_lock = FileLock(str(self.lock_file), timeout=10)

    def write(self, record: Dict[str, Any]) -> str:
        """
        写入单条审计记录

        Args:
            record: 审计记录字典

        Returns:
            record_id: 记录ID（格式：timestamp_recordtype_hash）
        """
        # 生成记录ID
        timestamp = datetime.now().isoformat()
        record_type = record.get("record_type", "override")
        record_id = f"{timestamp}_{record_type}"

        # 添加记录ID和时间戳
        record["record_id"] = record_id
        record["written_at"] = timestamp

        # 使用文件锁进行写入
        with self._file_lock:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

        return record_id

    def write_override(self, override_record: Dict[str, Any]) -> str:
        """
        写入Override记录

        Args:
            override_record: OverrideRecord.to_dict() 序列化的字典

        Returns:
            record_id: 记录ID
        """
        override_record["record_type"] = "override"
        return self.write(override_record)

    def write_icu_alert(self, icu_record: Dict[str, Any]) -> str:
        """
        写入ICU预警记录

        Args:
            icu_record: ICUAlertRecord.to_dict() 序列化的字典

        Returns:
            record_id: 记录ID
        """
        icu_record["record_type"] = "icu_alert"
        return self.write(icu_record)

    def query(
        self,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        doctor_id: Optional[str] = None,
        nurse_id: Optional[str] = None,
        department: Optional[str] = None,
        record_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        查询审计记录

        Args:
            start_time: 开始时间（ISO格式字符串）
            end_time: 结束时间（ISO格式字符串）
            doctor_id: 医生ID过滤
            nurse_id: 护士ID过滤
            department: 科室过滤
            record_type: 记录类型过滤（override/icu_alert）

        Returns:
            符合条件的记录列表
        """
        results = []

        if not self.log_file.exists():
            return results

        with self._file_lock:
            with open(self.log_file, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    try:
                        record = json.loads(line)
                    except json.JSONDecodeError:
                        continue

                    # 时间范围过滤
                    if start_time or end_time:
                        record_time = record.get("written_at", "")
                        if start_time and record_time < start_time:
                            continue
                        if end_time and record_time > end_time:
                            continue

                    # 医生ID过滤
                    if doctor_id and record.get("doctor_id") != doctor_id:
                        continue

                    # 护士ID过滤
                    if nurse_id and record.get("nurse_id") != nurse_id:
                        continue

                    # 科室过滤
                    if department and record.get("department") != department:
                        continue

                    # 记录类型过滤
                    if record_type and record.get("record_type") != record_type:
                        continue

                    results.append(record)

        return results

    def query_by_time_range(
        self, start_time: str, end_time: str
    ) -> List[Dict[str, Any]]:
        """按时间范围查询（便捷方法）"""
        return self.query(start_time=start_time, end_time=end_time)

    def query_by_doctor(self, doctor_id: str) -> List[Dict[str, Any]]:
        """按医生ID查询（便捷方法）"""
        return self.query(doctor_id=doctor_id)

    def query_by_nurse(self, nurse_id: str) -> List[Dict[str, Any]]:
        """按护士ID查询（便捷方法）"""
        return self.query(nurse_id=nurse_id)

    def flush(self):
        """刷新缓冲区（此实现无缓冲区，直接忽略）"""
        pass

    def close(self):
        """关闭日志器（此实现无资源需关闭，直接忽略）"""
        pass

    def get_record_count(self) -> int:
        """获取日志文件中的记录总数"""
        if not self.log_file.exists():
            return 0

        count = 0
        with self._file_lock:
            with open(self.log_file, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        count += 1
        return count


# 全局审计日志器实例
_global_logger: Optional[AuditLogger] = None
_global_lock = threading.Lock()


def get_audit_logger() -> AuditLogger:
    """获取全局审计日志器实例（单例模式）"""
    global _global_logger
    with _global_lock:
        if _global_logger is None:
            _global_logger = AuditLogger()
        return _global_logger