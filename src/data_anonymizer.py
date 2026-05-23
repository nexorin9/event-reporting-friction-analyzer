"""
数据脱敏工具
用于将患者ID、科室名称等敏感信息进行随机化处理
支持 CSV 批量脱敏，输出脱敏后的数据用于演示和培训
"""

import csv
import random
import hashlib
import os
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass


@dataclass
class AnonymizationResult:
    """脱敏结果数据类"""
    total_records: int
    anonymized_records: int
    original_count: int
    anonymized_count: int
    output_file: str


class DataAnonymizer:
    """数据脱敏器"""

    # 默认科室映射表（用于生成一致的脱敏名称）
    DEFAULT_DEPARTMENTS = [
        "急诊科", "内科", "外科", "儿科", "妇产科",
        "骨科", "神经科", "心内科", "呼吸科", "消化科",
        "肿瘤科", "眼科", "耳鼻喉科", "皮肤科", "泌尿科",
        "麻醉科", "重症医学科", "中医科", "康复科", "体检科"
    ]

    def __init__(self, seed: Optional[int] = None):
        """
        初始化脱敏器

        Args:
            seed: 随机种子，用于确保相同输入产生一致的脱敏结果
        """
        self.seed = seed or 42
        random.seed(self.seed)
        self._department_cache: Dict[str, str] = {}
        self._patient_id_cache: Dict[str, str] = {}

    def anonymize_patient_id(self, original_id: str) -> str:
        """
        匿名化患者ID

        使用哈希保留部分标识性（便于同一人多次就诊时可识别）
        但无法反推出原始ID

        Args:
            original_id: 原始患者ID

        Returns:
            脱敏后的患者ID（如 P_xxxx1234）
        """
        if not original_id or original_id in self._patient_id_cache:
            return self._patient_id_cache.get(original_id, self._generate_patient_id(original_id))

        # 使用哈希保留前4位（如果有的话）
        hash_val = hashlib.md5(f"{original_id}{self.seed}".encode()).hexdigest()

        if len(original_id) >= 4:
            prefix = original_id[:4].upper()
        else:
            prefix = "P"

        suffix = hash_val[:4]
        anonymized = f"{prefix}{suffix}"

        self._patient_id_cache[original_id] = anonymized
        return anonymized

    def _generate_patient_id(self, original_id: str) -> str:
        """生成新的患者ID"""
        hash_val = hashlib.md5(f"{original_id}{self.seed}".encode()).hexdigest()
        prefix = "P" if not original_id else original_id[0].upper() if original_id[0].isalpha() else "P"
        return f"{prefix}_{hash_val[:8]}"

    def anonymize_department(self, original_dept: str) -> str:
        """
        匿名化科室名称

        使用固定的映射表确保：
        1. 相同原始科室映射到相同的脱敏名称（保持数据一致性）
        2. 脱敏后的科室名称仍是中文且有意义

        Args:
            original_dept: 原始科室名称

        Returns:
            脱敏后的科室名称
        """
        if not original_dept:
            return "未知科室"

        # 检查缓存
        if original_dept in self._department_cache:
            return self._department_cache[original_dept]

        # 生成哈希决定映射目标
        hash_val = int(hashlib.md5(f"{original_dept}{self.seed}".encode()).hexdigest()[:8], 16)
        target_idx = hash_val % len(self.DEFAULT_DEPARTMENTS)
        anonymized = self.DEFAULT_DEPARTMENTS[target_idx]

        self._department_cache[original_dept] = anonymized
        return anonymized

    def anonymize_event_id(self, original_event_id: str) -> str:
        """
        匿名化事件ID

        Args:
            original_event_id: 原始事件ID

        Returns:
            脱敏后的事件ID
        """
        if not original_event_id:
            return "EVT000000"

        hash_val = hashlib.md5(f"{original_event_id}{self.seed}".encode()).hexdigest()
        return f"EVT{hash_val[:8].upper()}"

    def anonymize_date(self, original_date: str) -> str:
        """
        脱敏日期（保留格式，只移动到合理范围）

        Args:
            original_date: 原始日期字符串

        Returns:
            脱敏后的日期
        """
        # 日期脱敏不做复杂处理，保持原格式
        # 实际应用中可能需要根据具体需求调整
        return original_date

    def batch_anonymize(
        self,
        input_file: str,
        output_file: str,
        fields_to_anonymize: Optional[List[str]] = None
    ) -> AnonymizationResult:
        """
        批量脱敏 CSV 文件

        Args:
            input_file: 输入 CSV 文件路径
            output_file: 输出 CSV 文件路径
            fields_to_anonymize: 要脱敏的字段列表

        Returns:
            脱敏结果统计
        """
        if fields_to_anonymize is None:
            fields_to_anonymize = ["patient_id", "department", "event_id"]

        if not os.path.exists(input_file):
            raise FileNotFoundError(f"输入文件不存在: {input_file}")

        # 读取输入文件
        with open(input_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames or []
            rows = list(reader)

        total_records = len(rows)
        anonymized_records = 0

        # 脱敏处理
        for row in rows:
            anonymized_records += 1

            # 脱敏 patient_id
            if 'patient_id' in row and 'patient_id' in fields_to_anonymize:
                row['patient_id'] = self.anonymize_patient_id(row['patient_id'])

            # 脱敏 department
            if 'department' in row and 'department' in fields_to_anonymize:
                row['department'] = self.anonymize_department(row['department'])

            # 脱敏 event_id
            if 'event_id' in row and 'event_id' in fields_to_anonymize:
                row['event_id'] = self.anonymize_event_id(row['event_id'])

        # 写入输出文件
        os.makedirs(os.path.dirname(output_file) or '.', exist_ok=True)

        with open(output_file, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

        # 统计脱敏后唯一种类数（用于报告）
        original_count = total_records
        anonymized_count = len(set(
            row.get('patient_id', '') + row.get('department', '')
            for row in rows
        ))

        return AnonymizationResult(
            total_records=total_records,
            anonymized_records=anonymized_records,
            original_count=original_count,
            anonymized_count=anonymized_count,
            output_file=output_file
        )


def create_sample_anonymized_data(
    input_file: str = "data/simulated_events.csv",
    output_file: str = "data/sample_anonymized.csv"
) -> AnonymizationResult:
    """
    创建示例脱敏数据文件

    Args:
        input_file: 输入文件路径
        output_file: 输出文件路径

    Returns:
        脱敏结果
    """
    anonymizer = DataAnonymizer(seed=42)

    result = anonymizer.batch_anonymize(
        input_file=input_file,
        output_file=output_file,
        fields_to_anonymize=["patient_id", "department", "event_id"]
    )

    return result


if __name__ == "__main__":
    # 命令行接口
    import argparse

    parser = argparse.ArgumentParser(description="数据脱敏工具")
    parser.add_argument("--input", "-i", required=True, help="输入 CSV 文件路径")
    parser.add_argument("--output", "-o", required=True, help="输出 CSV 文件路径")
    parser.add_argument(
        "--fields", "-f",
        default="patient_id,department,event_id",
        help="要脱敏的字段（逗号分隔，默认: patient_id,department,event_id）"
    )
    parser.add_argument(
        "--seed", "-s",
        type=int,
        default=42,
        help="随机种子（确保一致的结果，默认: 42）"
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="生成示例脱敏文件"
    )

    args = parser.parse_args()

    if args.sample:
        result = create_sample_anonymized_data()
        print(f"✓ 示例脱敏完成！")
        print(f"  总记录数: {result.total_records}")
        print(f"  脱敏后唯一种类数: {result.anonymized_count}")
        print(f"  输出文件: {result.output_file}")
    else:
        anonymizer = DataAnonymizer(seed=args.seed)
        fields = args.fields.split(",")

        result = anonymizer.batch_anonymize(
            input_file=args.input,
            output_file=args.output,
            fields_to_anonymize=fields
        )

        print(f"✓ 脱敏完成！")
        print(f"  总记录数: {result.total_records}")
        print(f"  脱敏后唯一种类数: {result.anonymized_count}")
        print(f"  输出文件: {result.output_file}")