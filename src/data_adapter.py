"""不良事件上报数据适配层"""
import os
import pickle
import pandas as pd
from pathlib import Path
from typing import Optional


class EventDataLoader:
    """不良事件数据加载器"""

    DEFAULT_CACHE_SIZE_LIMIT = 10 * 1024 * 1024  # 10MB

    def __init__(self, data_path: Optional[str] = None, cache_size_limit: Optional[int] = None):
        """初始化数据加载器

        Args:
            data_path: CSV 文件路径，默认使用 data/simulated_events.csv
            cache_size_limit: 缓存大小限制（字节），默认 10MB
        """
        if data_path is None:
            base_dir = Path(__file__).parent.parent
            data_path = base_dir / "data" / "simulated_events.csv"
        self.data_path = Path(data_path)
        self.cache_size_limit = cache_size_limit or self.DEFAULT_CACHE_SIZE_LIMIT
        self._df: Optional[pd.DataFrame] = None
        self._cache_file = self.data_path.with_suffix('.pkl')

    def cache_data(self, df: pd.DataFrame) -> None:
        """将 DataFrame 缓存到 pickle 文件

        Args:
            df: 要缓存的 DataFrame
        """
        if df.memory_usage(deep=True).sum() > self.cache_size_limit:
            try:
                with open(self._cache_file, 'wb') as f:
                    pickle.dump(df, f)
            except Exception:
                pass  # 缓存失败不影响主流程

    def load_cached(self) -> Optional[pd.DataFrame]:
        """从 pickle 文件加载缓存

        Returns:
            缓存的 DataFrame 或 None（如果缓存不存在或无效）
        """
        if not self._cache_file.exists():
            return None

        try:
            # 检查缓存是否比源文件新
            if self._cache_file.stat().st_mtime < self.data_path.stat().st_mtime:
                return None

            with open(self._cache_file, 'rb') as f:
                return pickle.load(f)
        except Exception:
            return None

    def invalidate_cache(self) -> bool:
        """手动清除缓存

        Returns:
            是否成功清除缓存
        """
        try:
            if self._cache_file.exists():
                os.remove(self._cache_file)
            return True
        except Exception:
            return False

    def load_csv(self, use_cache: bool = True) -> pd.DataFrame:
        """加载 CSV 文件

        Args:
            use_cache: 是否使用缓存（默认 True）
        """
        # 尝试从缓存加载
        if use_cache and self._df is None:
            cached_df = self.load_cached()
            if cached_df is not None:
                self._df = cached_df
                return self._df

        # 加载 CSV
        if not self.data_path.exists():
            raise FileNotFoundError(f"数据文件不存在: {self.data_path}")

        self._df = pd.read_csv(
            self.data_path,
            parse_dates=["occurred_at", "reported_at"],
            dtype={
                "event_id": str,
                "patient_id": str,
                "department": str,
                "shift": str,
                "event_type": str,
                "category": str,
            },
        )

        # 如果文件大于缓存限制，保存缓存
        if use_cache and self._df.memory_usage(deep=True).sum() > self.cache_size_limit:
            self.cache_data(self._df)

        return self._df

    def get_events(self) -> pd.DataFrame:
        """返回完整事件 DataFrame"""
        if self._df is None:
            self.load_csv()
        return self._df

    def get_summary_stats(self) -> dict:
        """返回基本统计信息

        Returns:
            dict: 包含 total_events(总记录数), departments(科室列表),
                  shift_distribution(班次分布), event_types(事件类型列表)
        """
        df = self.get_events()

        return {
            "total_events": len(df),
            "departments": df["department"].unique().tolist(),
            "shift_distribution": df["shift"].value_counts().to_dict(),
            "event_types": df["event_type"].unique().tolist(),
            "categories": df["category"].unique().tolist(),
            "department_count": df["department"].nunique(),
        }