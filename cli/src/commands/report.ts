import chalk from 'chalk';
import puppeteer from 'puppeteer';
import { runFrictionAnalysis, runNearMissDetection, runRecommendations } from '../python_runner';

export interface ReportCommandOptions {
  dept?: string;
  output?: string;
  format?: string;
  pdf?: string;
}

export async function htmlToPdf(html: string, outputPath: string): Promise<void> {
  const browser = await puppeteer.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage']
  });
  try {
    const page = await browser.newPage();
    await page.setContent(html, { waitUntil: 'networkidle0' });
    await page.pdf({
      path: outputPath,
      format: 'A4',
      margin: { top: '20mm', right: '15mm', bottom: '20mm', left: '15mm' },
      printBackground: true
    });
  } finally {
    await browser.close();
  }
}

export async function executeReportCommand(options: ReportCommandOptions): Promise<void> {
  console.log(chalk.bold('\n=== 综合分析报告 ===\n'));

  // 获取摩擦系数数据
  const frictionResult = await runFrictionAnalysis({ department: options.dept });
  const nearmissResult = await runNearMissDetection({ department: options.dept });
  const recommendationsResult = await runRecommendations({ department: options.dept });

  // 生成报告数据
  const reportData = {
    summary: {
      total_events: frictionResult.total_events || 0,
      avg_duration: frictionResult.overall_avg_duration || 0,
      interruption_rate: frictionResult.overall_interruption_rate || 0,
      nearmiss_count: nearmissResult.total || 0
    },
    friction: frictionResult,
    nearmiss: nearmissResult,
    recommendations: recommendationsResult.recommendations || [],
    generated_at: new Date().toISOString()
  };

  // PDF 导出
  if (options.pdf) {
    const html = generateReportHtml(reportData);
    await htmlToPdf(html, options.pdf);
    console.log(chalk.green(`PDF 报告已保存到 ${options.pdf}`));
    return;
  }

  if (options.format === 'json') {
    if (options.output) {
      const fs = await import('fs-extra');
      await fs.writeJson(options.output, reportData, { spaces: 2 });
      console.log(chalk.green(`报告已保存到 ${options.output}`));
    } else {
      console.log(JSON.stringify(reportData, null, 2));
    }
    return;
  }

  // Console 格式输出
  console.log(chalk.bold('【执行摘要】'));
  console.log(`  总事件数: ${chalk.white(frictionResult.total_events || 0)}`);
  console.log(`  平均上报耗时: ${chalk.white(frictionResult.overall_avg_duration ? frictionResult.overall_avg_duration.toFixed(2) + 'h' : 'N/A')}`);
  console.log(`  平均中断率: ${chalk.white(frictionResult.overall_interruption_rate ? (frictionResult.overall_interruption_rate * 100).toFixed(1) + '%' : 'N/A')}`);
  console.log(`  近 miss 风险事件: ${chalk.white(nearmissResult.total || 0)}`);

  console.log(chalk.bold('\n【摩擦系数分析 - 科室排名】'));
  if (frictionResult.by_department && frictionResult.by_department.length > 0) {
    frictionResult.by_department.slice(0, 5).forEach((dept: any) => {
      const duration = dept.avg_duration ? dept.avg_duration.toFixed(2) : '0.00';
      const rate = dept.interruption_rate ? (dept.interruption_rate * 100).toFixed(1) : '0.0';
      console.log(`  * ${dept.department}: 平均耗时 ${duration}h | 中断率 ${rate}%`);
    });
  }

  console.log(chalk.bold('\n【近 miss 分析 - 风险分布】'));
  if (nearmissResult.by_department && nearmissResult.by_department.length > 0) {
    nearmissResult.by_department.slice(0, 5).forEach((dept: any) => {
      const count = dept.count || 0;
      let color = chalk.green;
      if (count >= 5) color = chalk.red;
      else if (count >= 3) color = chalk.yellow;
      console.log(`  * ${dept.department}: ${color(count + ' 个风险事件')}`);
    });
  }

  // 改进建议板块 - 来自 Python recommendation_engine
  console.log(chalk.bold('\n【改进建议】'));
  const recSummary = recommendationsResult.summary || {};
  const recs = recommendationsResult.recommendations || [];

  if (recs.length > 0) {
    console.log(`  ${chalk.gray('建议统计:')} 高优先级 ${chalk.red(recSummary.by_priority?.['高'] || 0)} 条 | 中优先级 ${chalk.yellow(recSummary.by_priority?.['中'] || 0)} 条 | 低优先级 ${chalk.green(recSummary.by_priority?.['低'] || 0)} 条`);
    console.log('');
    recs.slice(0, 10).forEach((rec: any, idx: number) => {
      let color = chalk.green;
      if (rec.priority === '高') color = chalk.red;
      else if (rec.priority === '中') color = chalk.yellow;
      console.log(`  [${color(rec.priority)}] ${rec.category}: ${rec.target}`);
      console.log(`     ${chalk.gray('问题:')} ${rec.problem}`);
      console.log(`     ${chalk.gray('建议:')} ${rec.recommendation}`);
      console.log(`     ${chalk.gray('预期改善:')} ${rec.expected_improvement}`);
      console.log('');
    });
  } else {
    console.log(`  ${chalk.green('OK 各项指标正常，维持现有流程即可')}`);
  }
}

function generateReportHtml(reportData: any): string {
  const { summary, friction, nearmiss, recommendations } = reportData;
  const recs = recommendations || [];

  return `<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>不良事件上报摩擦系数分析报告</title>
  <style>
    body { font-family: "Microsoft YaHei", "SimHei", Arial, sans-serif; margin: 40px; color: #333; }
    h1 { color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }
    h2 { color: #34495e; margin-top: 30px; border-left: 4px solid #3498db; padding-left: 10px; }
    .summary-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 15px; margin: 20px 0; }
    .summary-card { background: #f8f9fa; border-radius: 8px; padding: 20px; text-align: center; }
    .summary-card .value { font-size: 2em; font-weight: bold; color: #2c3e50; }
    .summary-card .label { color: #7f8c8d; margin-top: 5px; }
    table { width: 100%; border-collapse: collapse; margin: 15px 0; }
    th, td { border: 1px solid #ddd; padding: 10px; text-align: left; }
    th { background: #3498db; color: white; }
    tr:nth-child(even) { background: #f8f9fa; }
    .high { color: #e74c3c; font-weight: bold; }
    .medium { color: #f39c12; font-weight: bold; }
    .low { color: #27ae60; }
    .recommendation { background: #f8f9fa; border-left: 4px solid #3498db; padding: 15px; margin: 10px 0; border-radius: 4px; }
    .priority-high { border-left-color: #e74c3c; }
    .priority-medium { border-left-color: #f39c12; }
    .priority-low { border-left-color: #27ae60; }
    .footer { margin-top: 40px; text-align: center; color: #7f8c8d; font-size: 0.9em; }
  </style>
</head>
<body>
  <h1>[Hospital] 不良事件上报摩擦系数分析报告</h1>
  <p>生成时间: ${new Date().toLocaleString('zh-CN')}</p>

  <h2>Summary</h2>
  <div class="summary-grid">
    <div class="summary-card">
      <div class="value">${summary.total_events}</div>
      <div class="label">总事件数</div>
    </div>
    <div class="summary-card">
      <div class="value">${(summary.avg_duration || 0).toFixed(2)}h</div>
      <div class="label">平均上报耗时</div>
    </div>
    <div class="summary-card">
      <div class="value">${((summary.interruption_rate || 0) * 100).toFixed(1)}%</div>
      <div class="label">平均中断率</div>
    </div>
    <div class="summary-card">
      <div class="value">${summary.nearmiss_count}</div>
      <div class="label">近 miss 风险事件</div>
    </div>
  </div>

  <h2>Friction Analysis - Department Ranking</h2>
  <table>
    <tr><th>科室</th><th>平均耗时 (h)</th><th>中断率</th><th>修改次数</th></tr>
    ${(friction.by_department || []).slice(0, 10).map((d: any) => `
    <tr>
      <td>${d.department}</td>
      <td>${(d.avg_duration || 0).toFixed(2)}</td>
      <td>${((d.interruption_rate || 0) * 100).toFixed(1)}%</td>
      <td>${(d.avg_modifications || 0).toFixed(1)}</td>
    </tr>
    `).join('')}
  </table>

  <h2>Near-Miss Risk Distribution</h2>
  <table>
    <tr><th>科室</th><th>风险事件数</th><th>风险等级</th></tr>
    ${(nearmiss.by_department || []).slice(0, 10).map((d: any) => {
      const count = d.count || 0;
      const levelClass = count >= 5 ? 'high' : (count >= 3 ? 'medium' : 'low');
      const levelLabel = count >= 5 ? '高' : (count >= 3 ? '中' : '低');
      return `<tr><td>${d.department}</td><td class="${levelClass}">${count}</td><td class="${levelClass}">${levelLabel}</td></tr>`;
    }).join('')}
  </table>

  <h2>Improvement Recommendations</h2>
  ${recs.length > 0 ? recs.slice(0, 10).map((rec: any) => {
    const priorityClass = rec.priority === '高' ? 'priority-high' : (rec.priority === '中' ? 'priority-medium' : 'priority-low');
    return `<div class="recommendation ${priorityClass}">
      <strong>[${rec.priority}] ${rec.category}: ${rec.target}</strong>
      <p><strong>问题:</strong> ${rec.problem}</p>
      <p><strong>建议:</strong> ${rec.recommendation}</p>
      <p><strong>预期改善:</strong> ${rec.expected_improvement}</p>
    </div>`;
  }).join('') : '<p>OK 各项指标正常，维持现有流程即可</p>'}

  <div class="footer">
    <p>本报告由不良事件上报摩擦系数分析器自动生成</p>
  </div>
</body>
</html>`;
}