import chalk from 'chalk';
import { runNearMissDetection } from '../python_runner';

export interface NearMissCommandOptions {
  dept?: string;
  riskLevel?: string;
  top?: string;
  json?: boolean;
  verbose?: boolean;
}

export async function executeNearMissCommand(options: NearMissCommandOptions): Promise<void> {
  if (options.verbose) {
    console.log(chalk.gray('Executing near-miss detection with options:'), options);
  }

  const result = await runNearMissDetection({
    department: options.dept,
    riskLevel: options.riskLevel,
    top: parseInt(options.top || '10')
  });

  if (options.json) {
    console.log(JSON.stringify(result, null, 2));
    return;
  }

  console.log(chalk.bold('\n=== 近 miss 风险事件列表 ===\n'));

  if (result.events && result.events.length > 0) {
    result.events.forEach((event: any) => {
      const riskLevel = event.risk_level || 'low';
      let color = chalk.green;
      let label = '低风险';

      if (riskLevel === 'high') { color = chalk.red; label = '高风险'; }
      else if (riskLevel === 'medium') { color = chalk.yellow; label = '中风险'; }

      console.log(`  [${color(label)}] ${chalk.white(event.event_id)}`);
      console.log(`     科室: ${event.department} | 信号: ${event.signal_type || '未知'}`);
      console.log(`     异常评分: ${color(event.anomaly_score ? event.anomaly_score.toFixed(3) : '0.000')}`);
      console.log();
    });
  } else {
    console.log(chalk.gray('  未检测到近 miss 事件'));
  }

  // 按科室汇总
  if (result.by_department && result.by_department.length > 0) {
    console.log(chalk.bold('\n=== 科室风险分布 ===\n'));
    result.by_department.forEach((dept: any) => {
      const count = dept.count || 0;
      let color = chalk.green;
      if (count >= 5) color = chalk.red;
      else if (count >= 3) color = chalk.yellow;

      console.log(`  ${dept.department}: ${color(count + ' 个风险事件')}`);
    });
  }
}