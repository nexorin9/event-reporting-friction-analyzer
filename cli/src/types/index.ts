// TypeScript 类型定义

export interface FrictionResult {
  total_events: number;
  overall_avg_duration: number;
  overall_interruption_rate: number;
  overall_modification_rate?: number;
  by_department: DepartmentFriction[];
  by_shift?: ShiftFriction[];
  by_event_type?: EventTypeFriction[];
}

export interface DepartmentFriction {
  department: string;
  avg_duration: number;
  max_duration: number;
  min_duration: number;
  q1_duration?: number;
  q3_duration?: number;
  median_duration?: number;
  interruption_rate: number;
  avg_modifications?: number;
  total_events: number;
  outlier_count?: number;
}

export interface ShiftFriction {
  shift: string;
  avg_duration: number;
  interruption_rate: number;
  total_events: number;
}

export interface EventTypeFriction {
  event_type: string;
  avg_duration: number;
  interruption_rate: number;
  total_events: number;
}

export interface NearMissEvent {
  event_id: string;
  patient_id?: string;
  department: string;
  shift?: string;
  event_type: string;
  occurred_at?: string;
  reported_at?: string;
  signal_type: string;
  signal_value?: string;
  anomaly_score: number;
  risk_level: 'high' | 'medium' | 'low';
  duration?: number;
  modifications?: number;
}

export interface NearMissResult {
  total: number;
  events: NearMissEvent[];
  by_department: DepartmentNearMiss[];
  by_signal_type?: SignalTypeNearMiss[];
  model_info?: {
    algorithm: string;
    contamination: number;
    trained_at: string;
  };
}

export interface DepartmentNearMiss {
  department: string;
  count: number;
  high_risk_count?: number;
  avg_anomaly_score?: number;
}

export interface SignalTypeNearMiss {
  signal_type: string;
  count: number;
}

export interface Recommendation {
  id: string;
  priority: 'high' | 'medium' | 'low';
  category: 'friction' | 'interruption' | 'nearmiss' | 'general';
  content: string;
  target?: string;
  expected_improvement?: string;
  created_at: string;
}

export interface TrendData {
  dates: string[];
  friction_values: number[];
  nearmiss_counts: number[];
}

export interface BoxPlotData {
  min: number;
  q1: number;
  median: number;
  q3: number;
  max: number;
  outliers: number[];
}

export interface HeatmapData {
  x_labels: string[];
  y_labels: string[];
  values: number[][];
}

export interface SummaryKPIs {
  total_events: number;
  avg_duration: number;
  interruption_rate: number;
  nearmiss_count: number;
  top_friction_dept?: string;
  top_nearmiss_dept?: string;
}

// Python engine output validation schema
export interface FrictionResultSchema {
  total_events: number;
  overall_avg_duration: number;
  overall_interruption_rate: number;
  by_department: any[];
  [key: string]: any;
}

export interface NearMissResultSchema {
  total: number;
  events: any[];
  by_department: any[];
  [key: string]: any;
}

// CLI command options
export interface FrictionCLIOptions {
  dept?: string;
  shift?: string;
  type?: string;
  top?: string;
  json?: boolean;
  csv?: boolean;
  export?: string;
  verbose?: boolean;
}

export interface NearMissCLIOptions {
  dept?: string;
  riskLevel?: string;
  top?: string;
  json?: boolean;
  verbose?: boolean;
}

export interface ReportCLIOptions {
  dept?: string;
  output?: string;
  format?: 'console' | 'json';
}

// API response types
export interface APIResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
  timestamp: string;
}