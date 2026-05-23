# API 端点详细文档

## REST API

本地服务启动后访问 `http://localhost:3000`

基础 URL: `http://localhost:3000/api`

---

## GET /api/summary

获取汇总数据（KPI 卡片数据）。

### 请求

```
GET /api/summary
```

### 响应

```json
{
  "total_events": 210,
  "avg_reporting_duration": 12.5,
  "interruption_rate": 0.23,
  "near_miss_count": 15,
  "departments": 9,
  "shifts": 2
}
```

---

## GET /api/friction

获取摩擦系数分析数据。

### 请求参数

| 参数 | 类型 | 说明 |
|------|------|------|
| department | string | 可选，按科室筛选 |
| shift | string | 可选，按班次筛选（白班/夜班） |
| event_type | string | 可选，按事件类型筛选 |

### 示例

```
GET /api/friction?department=急诊科&shift=白班
```

### 响应

```json
{
  "summary": {
    "total_events": 210,
    "avg_duration_hours": 12.5,
    "median_duration_hours": 10.2,
    "max_duration_hours": 37.0,
    "min_duration_hours": 0.5
  },
  "by_department": [
    {
      "department": "急诊科",
      "avg_duration": 15.2,
      "median_duration": 12.0,
      "interruption_rate": 0.31,
      "modified_count_avg": 2.8
    }
  ],
  "by_shift": [
    {
      "shift": "白班",
      "avg_duration": 10.5,
      "interruption_rate": 0.18
    },
    {
      "shift": "夜班",
      "avg_duration": 14.8,
      "interruption_rate": 0.28
    }
  ],
  "boxplot_data": {
    "min": 0.5,
    "q1": 6.0,
    "median": 10.2,
    "q3": 15.0,
    "max": 37.0,
    "outliers": [28.5, 32.0, 37.0]
  }
}
```

---

## GET /api/nearmiss

获取近 miss 检测结果。

### 请求参数

| 参数 | 类型 | 说明 |
|------|------|------|
| department | string | 可选，按科室筛选 |
| risk_level | string | 可选，按风险等级筛选（high/medium/low） |
| top | number | 可选，返回前 N 条记录 |

### 示例

```
GET /api/nearmiss?risk_level=high&top=10
```

### 响应

```json
{
  "total": 15,
  "high_risk": 5,
  "medium_risk": 6,
  "low_risk": 4,
  "events": [
    {
      "event_id": "AE-001",
      "signal_type": "检验危急值",
      "anomaly_score": 0.85,
      "risk_level": "high",
      "department": "急诊科",
      "reporting_duration_hours": 22.5
    }
  ],
  "by_department": [
    {
      "department": "急诊科",
      "count": 4,
      "high_risk": 2
    }
  ]
}
```

---

## GET /api/recommendations

获取改进建议。

### 请求参数

| 参数 | 类型 | 说明 |
|------|------|------|
| department | string | 可选，按科室筛选 |
| limit | number | 可选，返回前 N 条建议 |

### 示例

```
GET /api/recommendations?department=急诊科&limit=5
```

### 响应

```json
{
  "total": 117,
  "recommendations": [
    {
      "id": "REC-001",
      "priority": "high",
      "target": "科室",
      "target_name": "急诊科",
      "problem": "急诊科平均上报耗时 15.2 小时，高于全院平均值 21%",
      "recommendation": "建议优化急诊科上报流程，设置专门的上报时间窗口",
      "expected_improvement": "预计可将上报耗时降低 30%"
    },
    {
      "id": "REC-002",
      "priority": "medium",
      "target": "班次",
      "target_name": "夜班",
      "problem": "夜班中断率 28%，高于白班 10 个百分点",
      "recommendation": "建议增加夜班人手或延长白班覆盖时间",
      "expected_improvement": "预计可将夜班中断率降低 15%"
    }
  ]
}
```

---

## GET /api/history/trend

获取历史趋势数据。

### 请求参数

| 参数 | 类型 | 说明 |
|------|------|------|
| department | string | 可选，按科室筛选 |
| period | string | 可选，时间周期（7d/30d），默认 30d |

### 示例

```
GET /api/history/trend?department=急诊科&period=7d
```

### 响应

```json
{
  "department": "急诊科",
  "period": "7d",
  "trend": [
    {"date": "2026-05-17", "avg_duration": 14.5, "event_count": 28},
    {"date": "2026-05-18", "avg_duration": 15.2, "event_count": 31},
    {"date": "2026-05-19", "avg_duration": 13.8, "event_count": 25}
  ],
  "change_rate": 0.05,
  "change_direction": "decrease"
}
```

---

## 错误响应

所有端点错误响应格式：

```json
{
  "error": true,
  "code": "ERROR_CODE",
  "message": "错误描述信息"
}
```

### 错误码

| 错误码 | 说明 |
|--------|------|
| DATA_NOT_FOUND | 数据文件未找到 |
| INVALID_PARAMETER | 参数无效 |
| PYTHON_ENGINE_ERROR | Python 引擎执行失败 |
| CACHE_LOAD_ERROR | 缓存加载失败 |

---

## cURL 示例

### 获取汇总数据

```bash
curl http://localhost:3000/api/summary
```

### 获取急诊科摩擦系数

```bash
curl "http://localhost:3000/api/friction?department=急诊科"
```

### 获取高风险近 miss 事件

```bash
curl "http://localhost:3000/api/nearmiss?risk_level=high&top=10"
```

### 获取改进建议

```bash
curl "http://localhost:3000/api/recommendations?limit=5"
```