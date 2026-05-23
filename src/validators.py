"""
数据验证工具
用于验证输入数据的完整性、格式和合法性
"""

import csv
import re
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ValidationResult:
    """验证结果数据类"""
    total_records: int
    valid_records: int
    invalid_records: int
    warning_records: int
    errors: List[Dict[str, str]] = field(default_factory=list)
    warnings: List[Dict[str, str]] = field(default_factory=list)


class DataValidator:
    """数据验证器"""

    REQUIRED_FIELDS = [
        'event_id', 'patient_id', 'department', 'shift',
        'event_type', 'occurred_at', 'reported_at'
    ]

    VALID_SHIFTS = ['白班', '夜班', '中班']
    VALID_CATEGORIES = ['药品不良事件', '器械不良事件', '跌倒事件', '压疮事件', '导管事件', '其他']
    VALID_EVENT_TYPES = ['用药错误', '医嘱问题', '设备故障', '患者跌倒', '院内感染', '其他']

    DATE_FORMATS = [
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%d %H:%M',
        '%Y-%m-%d',
        '%Y/%m/%d %H:%M:%S',
        '%Y/%m/%d',
    ]

    def __init__(self):
        self.errors: List[Dict[str, str]] = []
        self.warnings: List[Dict[str, str]] = []

    def validate_csv_format(self, file_path: str) -> Tuple[bool, str]:
        """
        验证 CSV 文件格式

        Args:
            file_path: CSV 文件路径

        Returns:
            (是否有效, 错误信息)
        """
        path = Path(file_path)

        if not path.exists():
            return False, f"文件不存在: {file_path}"

        if not path.suffix.lower() == '.csv':
            return False, "文件格式必须是 CSV"

        try:
            with open(path, 'r', encoding='utf-8') as f:
                # 尝试读取第一行作为 header
                header = f.readline()
                if not header.strip():
                    return False, "CSV 文件为空或格式错误"
        except Exception as e:
            return False, f"无法读取文件: {str(e)}"

        return True, ""

    def validate_required_fields(self, fieldnames: List[str]) -> Tuple[bool, str]:
        """
        验证必填字段

        Args:
            fieldnames: CSV 文件的字段名列表

        Returns:
            (是否有效, 错误信息)
        """
        missing_fields = [f for f in self.REQUIRED_FIELDS if f not in fieldnames]

        if missing_fields:
            return False, f"缺少必填字段: {', '.join(missing_fields)}"

        return True, ""

    def validate_date_format(self, date_str: str) -> bool:
        """
        验证日期格式

        Args:
            date_str: 日期字符串

        Returns:
            是否有效
        """
        if not date_str:
            return False

        for fmt in self.DATE_FORMATS:
            try:
                datetime.strptime(date_str, fmt)
                return True
            except ValueError:
                continue

        return False

    def validate_value_ranges(
        self,
        modified_count: Optional[int],
        reopened: Optional[str]
    ) -> Tuple[bool, str]:
        """
        验证数值范围

        Args:
            modified_count: 修改次数
            reopened: 是否重新打开

        Returns:
            (是否有效, 错误信息)
        """
        if modified_count is not None:
            if not isinstance(modified_count, (int, float)):
                try:
                    modified_count = int(modified_count)
                except (ValueError, TypeError):
                    return False, "modified_count 必须是数字"

            if modified_count < 0:
                return False, "modified_count 不能为负数"

            if modified_count > 100:
                return False, "modified_count 异常大，请检查数据"

        if reopened is not None:
            if reopened not in ['是', '否', 'true', 'false', '1', '0', 'yes', 'no']:
                return False, f"reopened 值无效: {reopened}"

        return True, ""

    def validate_shift(self, shift: str) -> bool:
        """验证班次"""
        return shift in self.VALID_SHIFTS

    def validate_category(self, category: str) -> bool:
        """验证事件类别"""
        return category in self.VALID_CATEGORIES

    def validate_row(self, row: Dict[str, str], row_num: int) -> Tuple[bool, str]:
        """
        验证单行数据

        Args:
            row: 行数据字典
            row_num: 行号

        Returns:
            (是否有效, 错误信息)
        """
        # 检查必填字段
        for field in self.REQUIRED_FIELDS:
            if field not in row or not row[field]:
                return False, f"行 {row_num}: 缺少必填字段 {field}"

        # 检查日期格式
        if not self.validate_date_format(row.get('occurred_at', '')):
            return False, f"行 {row_num}: occurred_at 日期格式无效"

        if not self.validate_date_format(row.get('reported_at', '')):
            return False, f"行 {row_num}: reported_at 日期格式无效"

        # 检查日期逻辑（reported_at 应在 occurred_at 之后）
        try:
            occurred = datetime.strptime(row['occurred_at'][:19] if len(row['occurred_at']) > 19 else row['occurred_at'], '%Y-%m-%d %H:%M:%S')
            reported = datetime.strptime(row['reported_at'][:19] if len(row['reported_at']) > 19 else row['reported_at'], '%Y-%m-%d %H:%M:%S')
            if reported < occurred:
                return False, f"行 {row_num}: reported_at 早于 occurred_at"
        except ValueError:
            pass  # 日期解析失败时不阻止（已在上面检查格式）

        # 检查数值范围
        modified_str = row.get('modified_count', '')
        if modified_str:
            try:
                modified_count = int(modified_str)
                is_valid, msg = self.validate_value_ranges(modified_count, row.get('reopened'))
                if not is_valid:
                    return False, f"行 {row_num}: {msg}"
            except ValueError:
                return False, f"行 {row_num}: modified_count 必须是数字"

        # 检查班次
        shift = row.get('shift', '')
        if shift and not self.validate_shift(shift):
            self.warnings.append({
                'row': row_num,
                'field': 'shift',
                'message': f"班次值不在标准列表中: {shift}"
            })

        return True, ""

    def generate_validation_report(
        self,
        input_file: str,
        output_file: Optional[str] = None
    ) -> ValidationResult:
        """
        生成验证报告

        Args:
            input_file: 输入 CSV 文件路径
            output_file: 可选的输出报告文件路径

        Returns:
            验证结果
        """
        result = ValidationResult(
            total_records=0,
            valid_records=0,
            invalid_records=0,
            warning_records=0
        )

        if not self.validate_csv_format(input_file)[0]:
            result.errors.append({
                'row': 0,
                'field': 'file',
                'message': self.validate_csv_format(input_file)[1]
            })
            return result

        with open(input_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames or []

            # 检查必填字段
            is_valid, msg = self.validate_required_fields(fieldnames)
            if not is_valid:
                result.errors.append({'row': 0, 'field': 'header', 'message': msg})
                return result

            # 验证每一行
            for row_num, row in enumerate(reader, start=2):  # 从2开始（第1行是header）
                result.total_records += 1

                is_valid, msg = self.validate_row(row, row_num)

                if is_valid:
                    result.valid_records += 1
                else:
                    result.invalid_records += 1
                    result.errors.append({'row': row_num, 'field': 'data', 'message': msg})

            result.warning_records = len(self.warnings)

        # 写入报告文件
        if output_file:
            self._write_report(result, output_file)

        return result

    def _write_report(self, result: ValidationResult, output_file: str) -> None:
        """写入验证报告到文件"""
        import json

        report = {
            'total_records': result.total_records,
            'valid_records': result.valid_records,
            'invalid_records': result.invalid_records,
            'warning_records': result.warning_records,
            'errors': result.errors,
            'warnings': result.warnings,
            'summary': f"验证完成：{result.valid_records}/{result.total_records} 条有效"
        }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="数据验证工具")
    parser.add_argument("--input", "-i", required=True, help="输入 CSV 文件路径")
    parser.add_argument("--output", "-o", help="输出验证报告文件路径（可选）")

    args = parser.parse_args()

    validator = DataValidator()
    result = validator.generate_validation_report(args.input, args.output)

    print(f"验证完成！")
    print(f"  总记录数: {result.total_records}")
    print(f"  有效记录: {result.valid_records}")
    print(f"  无效记录: {result.invalid_records}")
    print(f"  警告记录: {result.warning_records}")

    if result.errors:
        print(f"\n错误列表:")
        for err in result.errors[:10]:
            print(f"  - {err}")

    if result.warnings:
        print(f"\n警告列表:")
        for warn in result.warnings[:10]:
            print(f"  - {warn}")

    if args.output:
        print(f"\n验证报告已保存到: {args.output}")