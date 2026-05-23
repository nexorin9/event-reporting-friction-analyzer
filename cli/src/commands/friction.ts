import chalk from 'chalk';
import { runFrictionAnalysis } from '../python_runner';

export interface FrictionCommandOptions {
  dept?: string;
  shift?: string;
  type?: string;
  top?: string;
  json?: boolean;
  csv?: boolean;
  export?: string;
  verbose?: boolean;
  trend?: number;
  trendDept?: string;
}

export async function executeFrictionCommand(options: FrictionCommandOptions): Promise<void> {
  if (options.verbose) {
    console.log(chalk.gray('Executing friction analysis with options:'), options);
  }

  const result = await runFrictionAnalysis({
    department: options.dept,
    shift: options.shift,
    eventType: options.type,
    top: parseInt(options.top || '10'),
    trend: options.trend,
    trendDept: options.trendDept
  });

  if (options.json) {
    console.log(JSON.stringify(result, null, 2));
    return;
  }

  // 表格输出
  console.log(chalk.bold('\n=== 科室摩擦系数排名 ===\n'));

  if (result.by_department && result.by_department.length > 0) {
    const sorted = result.by_department.sort((a: any, b: any) => b.avg_duration - a.avg_duration);
    const top = sorted.slice(0, parseInt(options.top || '10'));

    top.forEach((dept: any, idx: number) => {
      const rank = idx + 1;
      const name = dept.department || '未知';
      const avgDuration = dept.avg_duration ? dept.avg_duration.toFixed(2) : '0.00';
      const maxDuration = dept.max_duration ? dept.max_duration.toFixed(2) : '0.00';
      const interruptionRate = dept.interruption_rate ? (dept.interruption_rate * 100).toFixed(1) : '0.0';
      const modificationCount = dept.avg_modifications ? dept.avg_modifications.toFixed(1) : '0.0';

      // 颜色编码：红色前3名，黄色 4-6名，绿色其他
      let rankColor = chalk.green;
      let label = '正常';
      if (rank <= 3) { rankColor = chalk.red; label = '高风险'; }
      else if (rank <= 6) { rankColor = chalk.yellow; label = '注意'; }

      console.log(`  ${rankColor(`${rank}. ${name}`)} ${chalk.gray(`[${label}]`)}`);
      console.log(`     平均耗时: ${chalk.white(avgDuration + 'h')} | 最大: ${maxDuration + 'h'} | 中断率: ${interruptionRate + '%'} | 平均修改: ${modificationCount}次`);
    });
  }

  // 导出 CSV
  if (options.export && options.csv) {
    const fs = await import('fs-extra');
    const csvContent = generateCSV(result.by_department || []);
    await fs.writeFile(options.export, csvContent);
    console.log(chalk.green(`\n✓ CSV 已导出到 ${options.export}`));
  }

  // 趋势展示
  if (result.trend_analysis && !result.trend_analysis.error) {
    const trend = result.trend_analysis;
    console.log(chalk.bold('\n=== 摩擦系数历史趋势 ===\n'));
    console.log(`  统计周期: ${chalk.cyan(trend.days + '天')}`);
    console.log(`  当前平均耗时: ${chalk.yellow(trend.current_avg.toFixed(2) + 'h')}`);
    console.log(`  前段平均耗时: ${chalk.gray(trend.previous_avg.toFixed(2) + 'h')}`);
    console.log(`  变化率: ${trend.change_rate >= 0 ? chalk.red(trend.change_rate.toFixed(1) + '%') : chalk.green(trend.change_rate.toFixed(1) + '%')}`);

    const trendSymbol = trend.trend === 'increasing' ? '↑' : trend.trend === 'decreasing' ? '↓' : '→';
    const trendColor = trend.trend === 'increasing' ? chalk.red : trend.trend === 'decreasing' ? chalk.green : chalk.gray;
    console.log(`  趋势: ${trendColor(trendSymbol + ' ' + trend.trend)}`);

    if (result.trend_ascii_chart) {
      console.log(chalk.gray('\n' + result.trend_ascii_chart));
    }
  }
}

function generateCSV(data: any[]): string {
  const headers = ['科室', '平均耗时(h)', '最大耗时(h)', '中断率(%)', '平均修改次数', '事件总数'];
  const rows = data.map((d: any) => [
    d.department,
    d.avg_duration ? d.avg_duration.toFixed(2) : '0.00',
    d.max_duration ? d.max_duration.toFixed(2) : '0.00',
    d.interruption_rate ? (d.interruption_rate * 100).toFixed(1) : '0.0',
    d.avg_modifications ? d.avg_modifications.toFixed(1) : '0.0',
    d.total_events || 0
  ]);
  return [headers.join(','), ...rows.map((r: string[]) => r.join(','))].join('\n');
}