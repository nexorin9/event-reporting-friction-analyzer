import { spawn, ChildProcess } from 'child_process';
import * as path from 'path';
import * as fs from 'fs';
import chalk from 'chalk';

export interface FrictionOptions {
  department?: string;
  shift?: string;
  eventType?: string;
  top?: number;
  verbose?: boolean;
  trend?: number;
  trendDept?: string;
}

export interface NearMissOptions {
  department?: string;
  riskLevel?: string;
  top?: number;
  verbose?: boolean;
}

export interface RecommendationOptions {
  department?: string;
  shift?: string;
  top?: number;
  verbose?: boolean;
}

export class PythonEngineCaller {
  private pythonPath: string | null = null;

  constructor() {
    this.pythonPath = this.getPythonPath();
  }

  private getPythonPath(): string {
    // 尝试多种 Python 路径
    const candidates = ['python', 'python3', 'py'];
    for (const candidate of candidates) {
      try {
        const result = spawn(candidate, ['--version']);
        if (result.pid) {
          return candidate;
        }
      } catch {
        // 继续尝试下一个
      }
    }
    return 'python';
  }

  private async runPython(script: string, args: string[]): Promise<any> {
    return new Promise((resolve, reject) => {
      const pythonScript = path.join(process.cwd(), '..', 'src', script);
      if (!fs.existsSync(pythonScript)) {
        reject(new Error(`Python script not found: ${pythonScript}`));
        return;
      }

      const child: ChildProcess = spawn(this.pythonPath!, [pythonScript, ...args], {
        cwd: path.join(process.cwd(), '..')
      });

      let stdout = '';
      let stderr = '';

      child.stdout?.on('data', (data: Buffer) => {
        stdout += data.toString();
      });

      child.stderr?.on('data', (data: Buffer) => {
        stderr += data.toString();
      });

      child.on('close', (code: number | null) => {
        if (code !== 0) {
          reject(new Error(`Python script failed: ${stderr}`));
        } else {
          try {
            resolve(JSON.parse(stdout));
          } catch {
            resolve(stdout);
          }
        }
      });
    });
  }

  public async runFrictionAnalysis(options: FrictionOptions): Promise<any> {
    const args: string[] = ['--report-type', 'duration'];

    if (options.department) args.push('--department', options.department);
    if (options.shift) args.push('--shift', options.shift);
    if (options.verbose) args.push('--verbose');
    if (options.trend) {
      args.push('--trend', options.trend.toString());
      if (options.trendDept) args.push('--trend-dept', options.trendDept);
    }

    args.push('--format', 'json');
    args.push('--output', 'json');

    try {
      const result = await this.runPython('main.py', args);
      return result;
    } catch (error) {
      console.warn('Python engine not available, using mock data');
      return this.fallback_to_mock_friction_data(options);
    }
  }

  public async runNearMissDetection(options: NearMissOptions): Promise<any> {
    const args: string[] = ['--report-type', 'nearmiss'];

    if (options.department) args.push('--department', options.department);
    if (options.verbose) args.push('--verbose');

    args.push('--format', 'json');
    args.push('--output', 'json');

    try {
      const result = await this.runPython('main.py', args);
      return result;
    } catch (error) {
      console.warn('Python engine not available, using mock data');
      return this.fallback_to_mock_nearmiss_data(options);
    }
  }

  public async runRecommendations(options: RecommendationOptions): Promise<any> {
    const args: string[] = ['--recommendations'];

    if (options.department) args.push('--department', options.department);
    if (options.shift) args.push('--shift', options.shift);
    if (options.verbose) args.push('--verbose');

    args.push('--format', 'json');
    args.push('--output', 'json');

    try {
      const result = await this.runPython('main.py', args);
      return result;
    } catch (error) {
      console.warn('Python engine not available, using mock data');
      return this.fallback_to_mock_recommendations_data(options);
    }
  }

  private fallback_to_mock_recommendations_data(options: RecommendationOptions): any {
    const departments = ['急诊科', '内科', '外科', '儿科', '妇产科', 'ICU', '手术室', '门诊', '检验科'];
    const mockRecs = departments.slice(0, 5).map((dept, idx) => ({
      priority: idx === 0 ? '高' : (idx === 1 ? '中' : '低'),
      category: '科室',
      target: dept,
      problem: `平均上报耗时 ${(Math.random() * 10 + 5).toFixed(1)}h，耗时较长`,
      recommendation: '建议简化上报流程，提供移动端填报入口',
      expected_improvement: '预计可将上报耗时降低 20-30%',
      current_value: Math.random() * 10 + 5,
      target_value: 12.0
    }));

    return {
      report_type: 'recommendations',
      recommendations: mockRecs,
      summary: {
        total_recommendations: mockRecs.length,
        by_priority: { '高': 1, '中': 1, '低': 3 },
        by_category: { '科室': 5, '班次': 0, '事件类型': 0 }
      }
    };
  }

  private fallback_to_mock_friction_data(options: FrictionOptions): any {
    const departments = ['急诊科', '内科', '外科', '儿科', '妇产科', 'ICU', '手术室', '门诊', '检验科'];
    const mockData = departments.map(dept => ({
      department: dept,
      avg_duration: Math.random() * 10 + 1,
      max_duration: Math.random() * 20 + 5,
      min_duration: Math.random() * 2,
      interruption_rate: Math.random() * 0.3,
      total_events: Math.floor(Math.random() * 50) + 10
    }));

    if (options.department) {
      return { by_department: mockData.filter(d => d.department === options.department) };
    }

    return {
      total_events: 210,
      overall_avg_duration: 5.2,
      by_department: mockData.sort((a, b) => b.avg_duration - a.avg_duration)
    };
  }

  private fallback_to_mock_nearmiss_data(options: NearMissOptions): any {
    const signalTypes = ['检验危急值', '药房退药', '挂号异常', '生命体征异常', '术前检查异常'];
    const departments = ['急诊科', '内科', '外科', 'ICU'];
    const mockEvents: Array<{
      event_id: string;
      department: string;
      signal_type: string;
      anomaly_score: number;
      risk_level: string;
    }> = [];

    for (let i = 0; i < 15; i++) {
      const riskScore = Math.random();
      let riskLevel = 'low';
      if (riskScore > 0.7) riskLevel = 'high';
      else if (riskScore > 0.4) riskLevel = 'medium';

      if (options.riskLevel && options.riskLevel !== riskLevel) continue;

      mockEvents.push({
        event_id: `NM${String(i + 1).padStart(4, '0')}`,
        department: departments[Math.floor(Math.random() * departments.length)],
        signal_type: signalTypes[Math.floor(Math.random() * signalTypes.length)],
        anomaly_score: riskScore,
        risk_level: riskLevel
      });
    }

    const byDepartment = departments.map(dept => ({
      department: dept,
      count: mockEvents.filter(e => e.department === dept).length
    }));

    return {
      total: mockEvents.length,
      events: mockEvents,
      by_department: byDepartment
    };
  }

  public handle_python_error(error: Error): void {
    console.error(chalk.red('Python engine error:'), error.message);
  }

  public async graceful_shutdown(): Promise<void> {
    console.log(chalk.gray('Shutting down Python engine...'));
  }
}

// 导出单例
export const pythonCaller = new PythonEngineCaller();
export const runFrictionAnalysis = (options: FrictionOptions) => pythonCaller.runFrictionAnalysis(options);
export const runNearMissDetection = (options: NearMissOptions) => pythonCaller.runNearMissDetection(options);
export const runRecommendations = (options: RecommendationOptions) => pythonCaller.runRecommendations(options);