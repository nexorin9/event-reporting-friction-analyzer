"""数据导入工具 - 从标准 CSV 格式导入真实医院数据"""
import pandas as pd
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime


@dataclass
class ImportReport:
    """导入报告"""
    total_records: int
    success_count: int
    failed_count: int
    skipped_count: int
    failed_records: List[Dict[str, Any]]
    skipped_records: List[Dict[str, Any]]
    warnings: List[str]
    start_time: datetime
    end_time: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_records": self.total_records,
            "success_count": self.success_count,
            "failed_count": self.failed_count,
            "skipped_count": self.skipped_count,
            "failed_records": self.failed_records,
            "skipped_records": self.skipped_records,
            "warnings": self.warnings,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_seconds": (self.end_time - self.start_time).total_seconds() if self.end_time else None,
        }


class ColumnMapping:
    """字段映射配置"""

    # 标准字段名（系统期望的字段名）
    STANDARD_FIELDS = {
        "event_id": ["event_id", "事件ID", "事件编号", "编号"],
        "patient_id": ["patient_id", "patientid", "患者ID", "患者编号", "patientno"],
        "department": ["department", "dept", "科室", "科室名称", "科室名"],
        "shift": ["shift", "班次", "班别", "shift_type"],
        "event_type": ["event_type", "eventtype", "事件类型", "类型"],
        "occurred_at": ["occurred_at", "occurredtime", "发生时间", "事件发生时间"],
        "reported_at": ["reported_at", "reportedtime", "上报时间", "报告时间"],
        "category": ["category", "分类", "事件分类", "category_name"],
        "modified_count": ["modified_count", "modifiedcount", "修改次数", "修改数"],
        "reopened": ["reopened", "reopen", "重新打开", "是否重开"],
    }

    # 日期格式列表（按优先级排序）
    DATE_FORMATS = [
        "%Y-%m-%d %H:%M:%S",
        "%Y/%m/%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y/%m/%d %H:%M",
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y%m%d %H:%M:%S",
        "%Y%m%d%H%M%S",
        "%d/%m/%Y %H:%M:%S",
        "%m/%d/%Y %H:%M:%S",
    ]

    def __init__(self, mapping_config: Optional[Dict[str, str]] = None):
        """初始化字段映射

        Args:
            mapping_config: 自定义映射配置，格式 {标准字段名: 实际字段名}
        """
        self.mapping_config = mapping_config or {}
        self.reverse_mapping: Dict[str, str] = {}
        self._build_reverse_mapping()

    def _build_reverse_mapping(self) -> None:
        """从自定义配置构建反向映射"""
        for standard_field, actual_field in self.mapping_config.items():
            self.reverse_mapping[actual_field.lower()] = standard_field

    def detect_column_mapping(self, df_columns: List[str]) -> Dict[str, str]:
        """自动检测列映射

        Args:
            df_columns: DataFrame 的列名列表

        Returns:
            映射字典 {标准字段名: 实际字段名}
        """
        detected_mapping = {}

        for standard_field, aliases in self.STANDARD_FIELDS.items():
            # 先检查自定义映射
            if standard_field in self.mapping_config:
                detected_mapping[standard_field] = self.mapping_config[standard_field]
                continue

            # 在 DataFrame 列中查找匹配的别名
            for col in df_columns:
                col_lower = col.lower().strip()
                if col_lower in [a.lower() for a in aliases]:
                    detected_mapping[standard_field] = col
                    break
                # 模糊匹配：检查列名是否包含标准字段名
                if standard_field.lower().replace('_', '') in col_lower.replace('_', '').replace(' ', ''):
                    detected_mapping[standard_field] = col
                    break

        return detected_mapping

    def apply_mapping(self, df: pd.DataFrame, mapping: Dict[str, str]) -> pd.DataFrame:
        """应用映射重命名列

        Args:
            df: 原始 DataFrame
            mapping: 映射字典

        Returns:
            重命名后的 DataFrame
        """
        # 只重命名存在的列
        rename_dict = {v: k for k, v in mapping.items() if k in df.columns and v in df.columns}
        return df.rename(columns=rename_dict)


class DataAnonymizer:
    """数据脱敏器（用于导入时可选的脱敏处理）"""

    def __init__(self, seed: Optional[int] = None):
        import random
        self.rng = random.Random(seed)

        # 科室名称替换映射
        self._dept_mapping: Dict[str, str] = {}
        self._patient_mapping: Dict[str, str] = {}
        self._next_dept_id = 1
        self._next_patient_id = 1

    def anonymize_department(self, dept_name: str) -> str:
        """脱敏科室名称"""
        if dept_name not in self._dept_mapping:
            self._dept_mapping[dept_name] = f"科室{self._next_dept_id:02d}"
            self._next_dept_id += 1
        return self._dept_mapping[dept_name]

    def anonymize_patient_id(self, patient_id: str) -> str:
        """脱敏患者ID"""
        if patient_id not in self._patient_mapping:
            self._patient_mapping[patient_id] = f"P{self._next_patient_id:04d}"
            self._next_patient_id += 1
        return self._patient_mapping[patient_id]

    def anonymize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """批量脱敏 DataFrame"""
        result = df.copy()

        if 'department' in result.columns:
            result['department'] = result['department'].apply(self.anonymize_department)

        if 'patient_id' in result.columns:
            result['patient_id'] = result['patient_id'].apply(self.anonymize_patient_id)

        return result


class DataImporter:
    """数据导入器"""

    # 必填字段
    REQUIRED_FIELDS = ["department", "occurred_at", "reported_at"]

    # 数值字段及其默认值
    NUMERIC_FIELDS = {
        "modified_count": 0,
        "duration_hours": 0.0,
    }

    # 布尔/枚举字段
    ENUM_FIELDS = {
        "reopened": ["是", "否", "true", "false", "1", "0", "Yes", "No", "TRUE", "FALSE"],
    }

    def __init__(
        self,
        column_mapping: Optional[Dict[str, str]] = None,
        date_formats: Optional[List[str]] = None,
        anonymize: bool = False,
        fill_missing: bool = True,
    ):
        """初始化导入器

        Args:
            column_mapping: 字段映射配置
            date_formats: 日期格式列表（默认为 ColumnMapping.DATE_FORMATS）
            anonymize: 是否脱敏
            fill_missing: 是否填充缺失值
        """
        self.column_mapper = ColumnMapping(column_mapping)
        self.date_formats = date_formats or ColumnMapping.DATE_FORMATS
        self.anonymizer = DataAnonymizer() if anonymize else None
        self.fill_missing = fill_missing
        self.warnings: List[str] = []

    def validate_csv_format(self, file_path: str) -> Tuple[bool, str]:
        """验证 CSV 文件格式

        Args:
            file_path: CSV 文件路径

        Returns:
            (是否有效, 错误信息)
        """
        path = Path(file_path)

        if not path.exists():
            return False, f"文件不存在: {file_path}"

        if not path.is_file():
            return False, f"不是文件: {file_path}"

        if path.suffix.lower() not in ['.csv', '.txt']:
            return False, f"不是 CSV 文件: {file_path}"

        try:
            # 尝试读取少量数据验证格式
            df = pd.read_csv(file_path, nrows=5)
            if df.empty:
                return False, "CSV 文件为空"
            return True, ""
        except Exception as e:
            return False, f"CSV 格式错误: {str(e)}"

    def validate_required_fields(self, df: pd.DataFrame) -> Tuple[bool, List[str]]:
        """验证必填字段

        Args:
            df: DataFrame

        Returns:
            (是否通过, 缺失的字段列表)
        """
        missing = []
        for field in self.REQUIRED_FIELDS:
            if field not in df.columns:
                missing.append(field)
        return len(missing) == 0, missing

    def parse_date(self, date_str: Any) -> Optional[pd.Timestamp]:
        """尝试解析日期

        Args:
            date_str: 日期字符串

        Returns:
            解析后的 Timestamp 或 None
        """
        if pd.isna(date_str):
            return None

        if isinstance(date_str, (pd.Timestamp, datetime)):
            return pd.Timestamp(date_str)

        if isinstance(date_str, (int, float)):
            # 可能是 Unix 时间戳
            try:
                return pd.Timestamp.fromtimestamp(date_str)
            except:
                return None

        # 尝试各种日期格式
        date_str = str(date_str).strip()
        for fmt in self.date_formats:
            try:
                return pd.to_datetime(date_str, format=fmt)
            except:
                continue

        # 最后尝试 pandas 自动解析
        try:
            return pd.to_datetime(date_str)
        except:
            return None

    def validate_date_format(self, df: pd.DataFrame) -> Tuple[bool, Dict[str, int]]:
        """验证日期字段格式

        Args:
            df: DataFrame

        Returns:
            (是否通过, {字段名: 无效记录数})
        """
        invalid_counts = {}

        for date_field in ["occurred_at", "reported_at"]:
            if date_field not in df.columns:
                continue

            invalid_count = 0
            for idx, val in enumerate(df[date_field]):
                if self.parse_date(val) is None:
                    invalid_count += 1

            if invalid_count > 0:
                invalid_counts[date_field] = invalid_count

        return len(invalid_counts) == 0, invalid_counts

    def validate_value_ranges(self, df: pd.DataFrame) -> Tuple[bool, List[str]]:
        """验证数值范围

        Args:
            df: DataFrame

        Returns:
            (是否通过, 警告信息列表)
        """
        warnings = []

        # 检查 modified_count 非负
        if "modified_count" in df.columns:
            negative_count = (df["modified_count"] < 0).sum()
            if negative_count > 0:
                warnings.append(f"modified_count 有 {negative_count} 条负值记录")

        # 检查 duration_hours 非负
        if "duration_hours" in df.columns:
            negative_duration = (df["duration_hours"] < 0).sum()
            if negative_duration > 0:
                warnings.append(f"duration_hours 有 {negative_duration} 条负值记录")

        # 检查 occurred_at < reported_at
        if "occurred_at" in df.columns and "reported_at" in df.columns:
            invalid_order = (df["occurred_at"] > df["reported_at"]).sum()
            if invalid_order > 0:
                warnings.append(f"发生时间 > 上报时间的有 {invalid_order} 条记录")

        return len(warnings) == 0, warnings

    def preprocess_dataframe(
        self,
        df: pd.DataFrame,
        mapping: Dict[str, str],
    ) -> pd.DataFrame:
        """预处理 DataFrame

        Args:
            df: 原始 DataFrame
            mapping: 字段映射

        Returns:
            处理后的 DataFrame
        """
        # 应用字段映射
        df = self.column_mapper.apply_mapping(df, mapping)

        # 确保必需的列存在
        for field in self.REQUIRED_FIELDS:
            if field not in df.columns:
                self.warnings.append(f"缺少必填字段: {field}")

        # 解析日期字段
        for date_field in ["occurred_at", "reported_at"]:
            if date_field in df.columns:
                df[date_field] = df[date_field].apply(self.parse_date)
                # 将 NaT 转换为 None
                df[date_field] = df[date_field].where(df[date_field].notna(), pd.NaT)

        # 处理数值字段
        for field, default_value in self.NUMERIC_FIELDS.items():
            if field in df.columns:
                df[field] = pd.to_numeric(df[field], errors='coerce').fillna(default_value)

        # 处理枚举字段
        for field, valid_values in self.ENUM_FIELDS.items():
            if field in df.columns:
                def normalize_enum(x, valid_vals=valid_values):
                    x_str = str(x).strip()
                    return x_str if x_str in valid_vals else "否"
                df[field] = df[field].apply(normalize_enum)

        # 填充缺失值
        if self.fill_missing:
            df = df.fillna({
                "modified_count": 0,
                "reopened": "否",
            })

        # 脱敏处理
        if self.anonymizer:
            df = self.anonymizer.anonymize_dataframe(df)

        return df

    def import_csv(
        self,
        file_path: str,
        column_mapping: Optional[Dict[str, str]] = None,
    ) -> Tuple[pd.DataFrame, ImportReport]:
        """导入 CSV 文件

        Args:
            file_path: CSV 文件路径
            column_mapping: 可选的字段映射配置

        Returns:
            (导入的 DataFrame, 导入报告)
        """
        report = ImportReport(
            total_records=0,
            success_count=0,
            failed_count=0,
            skipped_count=0,
            failed_records=[],
            skipped_records=[],
            warnings=[],
            start_time=datetime.now(),
        )

        # 验证文件格式
        is_valid, error_msg = self.validate_csv_format(file_path)
        if not is_valid:
            report.end_time = datetime.now()
            report.warnings.append(f"文件格式验证失败: {error_msg}")
            return pd.DataFrame(), report

        # 读取 CSV
        try:
            df_raw = pd.read_csv(file_path)
            report.total_records = len(df_raw)
        except Exception as e:
            report.end_time = datetime.now()
            report.warnings.append(f"读取 CSV 失败: {str(e)}")
            return pd.DataFrame(), report

        # 自动检测字段映射
        detected_mapping = self.column_mapper.detect_column_mapping(df_raw.columns.tolist())

        # 合并传入的映射配置
        if column_mapping:
            detected_mapping.update(column_mapping)

        if not detected_mapping:
            report.end_time = datetime.now()
            report.warnings.append("未能检测到任何字段映射")
            return pd.DataFrame(), report

        # 验证必填字段
        has_required, missing_fields = self.validate_required_fields(
            self.column_mapper.apply_mapping(df_raw, detected_mapping)
        )
        if not has_required:
            report.end_time = datetime.now()
            report.warnings.append(f"缺少必填字段: {missing_fields}")

        # 预处理数据
        df_processed = self.preprocess_dataframe(df_raw, detected_mapping)

        # 验证日期格式
        is_valid_dates, invalid_date_counts = self.validate_date_format(df_processed)
        if not is_valid_dates:
            for field, count in invalid_date_counts.items():
                report.warnings.append(f"字段 {field} 有 {count} 条无效日期")

        # 验证数值范围
        is_valid_ranges, range_warnings = self.validate_value_ranges(df_processed)
        report.warnings.extend(range_warnings)

        # 过滤有效记录
        valid_mask = pd.Series([True] * len(df_processed))
        for field in ["occurred_at", "reported_at"]:
            if field in df_processed.columns:
                valid_mask &= df_processed[field].notna()

        # 如果缺少必填字段，过滤掉
        for field in self.REQUIRED_FIELDS:
            if field not in df_processed.columns:
                valid_mask = pd.Series([False] * len(df_processed))
                break

        df_valid = df_processed[valid_mask].copy()
        df_invalid = df_processed[~valid_mask].copy()

        report.success_count = len(df_valid)
        report.failed_count = len(df_invalid)

        # 记录失败的记录
        if not df_invalid.empty:
            report.failed_records = df_invalid.head(100).to_dict(orient="records")

        report.end_time = datetime.now()
        return df_valid, report


def load_column_mapping_from_yaml(yaml_path: str) -> Dict[str, str]:
    """从 YAML 文件加载字段映射配置

    Args:
        yaml_path: YAML 配置文件路径

    Returns:
        映射字典
    """
    with open(yaml_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    return config.get('column_mapping', {})


def main():
    """命令行入口"""
    import argparse
    import json

    parser = argparse.ArgumentParser(description="数据导入工具")
    parser.add_argument("--input", "-i", required=True, help="输入 CSV 文件路径")
    parser.add_argument("--output", "-o", help="输出 JSON 文件路径")
    parser.add_argument("--mapping", "-m", help="YAML 映射配置文件路径")
    parser.add_argument("--anonymize", action="store_true", help="脱敏处理")
    parser.add_argument("--no-fill-missing", action="store_true", help="不填充缺失值")

    args = parser.parse_args()

    # 加载映射配置
    column_mapping = {}
    if args.mapping:
        column_mapping = load_column_mapping_from_yaml(args.mapping)

    # 创建导入器
    importer = DataImporter(
        column_mapping=column_mapping,
        anonymize=args.anonymize,
        fill_missing=not args.no_fill_missing,
    )

    # 执行导入
    df, report = importer.import_csv(args.input, column_mapping)

    # 输出报告
    report_dict = report.to_dict()

    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(report_dict, f, ensure_ascii=False, indent=2)
        print(f"导入报告已保存到: {args.output}")
    else:
        print(json.dumps(report_dict, ensure_ascii=False, indent=2))

    # 输出导入的数据概览
    if not df.empty:
        print(f"\n导入成功: {len(df)} 条记录")
        print(f"数据列: {df.columns.tolist()}")

        # 保存导入的数据
        output_csv = args.output.replace('.json', '_imported.csv') if args.output else 'imported_data.csv'
        df.to_csv(output_csv, index=False, encoding='utf-8')
        print(f"数据已保存到: {output_csv}")


if __name__ == "__main__":
    main()