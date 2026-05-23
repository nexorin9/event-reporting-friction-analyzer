#!/usr/bin/env node

import { Command } from 'commander';
import figlet from 'figlet';
import chalk from 'chalk';
import inquirer from 'inquirer';
import { runFrictionAnalysis } from './python_runner';
import { runNearMissDetection } from './python_runner';
import { setLanguage, getLanguage, t } from './i18n';

const program = new Command();

program
  .name('friction-analyzer')
  .description('不良事件上报摩擦系数分析器 CLI')
  .version('1.0.0')
  .option('--lang <lang>', '设置语言 (zh/en)', 'zh')
  .action((options) => {
    if (options.lang === 'en' || options.lang === 'zh') {
      setLanguage(options.lang as 'zh' | 'en');
    }
  });

// 全局 --lang 选项

// friction 命令
program
  .command('friction')
  .description('摩擦系数分析')
  .option('--dept <dept>', '按科室筛选')
  .option('--shift <shift>', '按班次筛选')
  .option('--type <type>', '按事件类型筛选')
  .option('--top <number>', '显示前N名', '10')
  .option('--json', '输出JSON格式')
  .option('--csv', '输出CSV格式')
  .option('--export <path>', '导出到指定路径')
  .option('--verbose', '显示详细日志')
  .option('--trend <days>', '显示历史趋势（天数）')
  .option('--trend-dept <dept>', '趋势分析科室')
  .action(async (options) => {
    console.log(chalk.cyan(figlet.textSync('Friction Analyzer', { horizontalLayout: 'fitted' })));
    console.log(chalk.gray('不良事件上报摩擦系数分析器 v1.0.0\n'));

    try {
      const result = await runFrictionAnalysis({
        department: options.dept,
        shift: options.shift,
        eventType: options.type,
        top: parseInt(options.top) || 10,
        verbose: options.verbose || false,
        trend: options.trend ? parseInt(options.trend) : undefined,
        trendDept: options.trendDept || undefined
      });

      if (options.json) {
        console.log(JSON.stringify(result, null, 2));
      } else {
        console.log(chalk.green('✓ 摩擦系数分析完成'));
        console.log(chalk.blue('科室排名:'));
        if (result.by_department && result.by_department.length > 0) {
          result.by_department.slice(0, parseInt(options.top) || 10).forEach((dept: any, idx: number) => {
            const rank = idx + 1;
            const name = dept.department || '未知科室';
            const avgDuration = dept.avg_duration ? dept.avg_duration.toFixed(2) : '0.00';
            const interruptionRate = dept.interruption_rate ? (dept.interruption_rate * 100).toFixed(1) : '0.0';
            let color = chalk.green;
            if (rank <= 3) color = chalk.red;
            else if (rank <= 6) color = chalk.yellow;
            console.log(`  ${color(`${rank}. ${name}`)} | 平均耗时: ${chalk.white(avgDuration + 'h')} | 中断率: ${chalk.white(interruptionRate + '%')}`);
          });
        }
      }
    } catch (error) {
      console.error(chalk.red('✗ 摩擦系数分析失败:'), error);
      process.exit(1);
    }
  });

// nearmiss 命令
program
  .command('nearmiss')
  .description('近 miss 事件检测')
  .option('--dept <dept>', '按科室筛选')
  .option('--risk-level <level>', '风险等级筛选 (high/medium/low)')
  .option('--top <number>', '显示前N名', '10')
  .option('--json', '输出JSON格式')
  .option('--verbose', '显示详细日志')
  .action(async (options) => {
    console.log(chalk.cyan(figlet.textSync('Near-Miss Detector', { horizontalLayout: 'fitted' })));
    console.log(chalk.gray('近 miss 异常信号检测 v1.0.0\n'));

    try {
      const result = await runNearMissDetection({
        department: options.dept,
        riskLevel: options.riskLevel,
        top: parseInt(options.top) || 10,
        verbose: options.verbose || false
      });

      if (options.json) {
        console.log(JSON.stringify(result, null, 2));
      } else {
        console.log(chalk.green('✓ 近 miss 检测完成'));
        if (result.events && result.events.length > 0) {
          result.events.slice(0, parseInt(options.top) || 10).forEach((event: any) => {
            const riskLevel = event.risk_level || 'low';
            let color = chalk.green;
            let label = '低风险';
            if (riskLevel === 'high') { color = chalk.red; label = '高风险'; }
            else if (riskLevel === 'medium') { color = chalk.yellow; label = '中风险'; }
            console.log(`  [${color(label)}] ${chalk.white(event.event_id)} | ${event.signal_type || '未知信号'} | 评分: ${event.anomaly_score ? event.anomaly_score.toFixed(3) : '0.000'}`);
          });
        } else {
          console.log(chalk.gray('  未检测到近 miss 事件'));
        }
      }
    } catch (error) {
      console.error(chalk.red('✗ 近 miss 检测失败:'), error);
      process.exit(1);
    }
  });

// report 命令
program
  .command('report')
  .description('生成综合分析报告')
  .option('--dept <dept>', '按科室筛选')
  .option('--output <path>', '输出到指定路径')
  .option('--format <format>', '输出格式 (console/json)', 'console')
  .option('--pdf <path>', '导出为 PDF 文件')
  .action(async (options) => {
    console.log(chalk.cyan(figlet.textSync('Comprehensive Report', { horizontalLayout: 'fitted' })));
    console.log(chalk.gray('综合分析报告 v1.0.0\n'));

    try {
      const { executeReportCommand } = await import('./commands/report');
      await executeReportCommand({
        dept: options.dept,
        output: options.output,
        format: options.format,
        pdf: options.pdf
      });
    } catch (error) {
      console.error(chalk.red('报告生成失败:'), error);
      process.exit(1);
    }
  });

// serve 命令
program
  .command('serve')
  .description('启动本地 Web 可视化服务')
  .option('--port <port>', '端口号', '3000')
  .action(async (options) => {
    console.log(chalk.cyan(figlet.textSync('Web Dashboard', { horizontalLayout: 'fitted' })));
    console.log(chalk.gray(`Web 可视化服务正在启动 on port ${options.port}...\n`));

    try {
      const { startServer } = await import('./server');
      await startServer(parseInt(options.port) || 3000);
    } catch (error) {
      console.error(chalk.red('✗ 服务启动失败:'), error);
      process.exit(1);
    }
  });

// interactive 命令
program
  .command('interactive')
  .description('启动交互式分析模式')
  .action(async () => {
    console.log(chalk.cyan(figlet.textSync('Interactive Mode', { horizontalLayout: 'fitted' })));
    console.log(chalk.gray('交互式摩擦系数分析 v1.0.0\n'));

    try {
      // 第一步：选择分析类型
      const { analysisType } = await inquirer.prompt([
        {
          type: 'list',
          name: 'analysisType',
          message: '请选择分析类型:',
          choices: [
            { name: '摩擦系数分析', value: 'friction' },
            { name: '近 miss 检测', value: 'nearmiss' },
            { name: '综合报告', value: 'report' },
            { name: '启动 Web 可视化', value: 'serve' }
          ]
        }
      ]);

      if (analysisType === 'serve') {
        const { port } = await inquirer.prompt([
          {
            type: 'input',
            name: 'port',
            message: '请输入端口号:',
            default: '3000'
          }
        ]);
        const { startServer } = await import('./server');
        await startServer(parseInt(port) || 3000);
        return;
      }

      // 第二步：选择科室（可选）
      const { department } = await inquirer.prompt([
        {
          type: 'list',
          name: 'department',
          message: '请选择科室（可选）:',
          choices: [
            { name: '全部科室', value: '' },
            { name: '急诊科', value: '急诊科' },
            { name: '内科', value: '内科' },
            { name: '外科', value: '外科' },
            { name: '儿科', value: '儿科' },
            { name: '妇产科', value: '妇产科' },
            { name: 'ICU', value: 'ICU' },
            { name: '手术室', value: '手术室' },
            { name: '门诊', value: '门诊' },
            { name: '检验科', value: '检验科' }
          ]
        }
      ]);

      // 第三步：选择班次（可选）
      const { shift } = await inquirer.prompt([
        {
          type: 'list',
          name: 'shift',
          message: '请选择班次（可选）:',
          choices: [
            { name: '全部班次', value: '' },
            { name: '白班', value: '白班' },
            { name: '夜班', value: '夜班' }
          ]
        }
      ]);

      // 第四步：确认执行
      const { confirm } = await inquirer.prompt([
        {
          type: 'confirm',
          name: 'confirm',
          message: '确认执行分析？',
          default: true
        }
      ]);

      if (!confirm) {
        console.log(chalk.yellow('已取消分析'));
        return;
      }

      // 执行分析
      console.log(chalk.gray('\n正在执行分析...\n'));

      if (analysisType === 'friction') {
        const result = await runFrictionAnalysis({
          department: department || undefined,
          shift: shift || undefined,
          verbose: true
        });

        console.log(chalk.green('\n✓ 摩擦系数分析完成\n'));
        console.log(chalk.bold('=== 科室排名 ==='));
        if (result.by_department && result.by_department.length > 0) {
          result.by_department.slice(0, 10).forEach((dept: any, idx: number) => {
            const rank = idx + 1;
            const name = dept.department || '未知科室';
            const avgDuration = dept.avg_duration ? dept.avg_duration.toFixed(2) : '0.00';
            const interruptionRate = dept.interruption_rate ? (dept.interruption_rate * 100).toFixed(1) : '0.0';
            let color = chalk.green;
            if (rank <= 3) color = chalk.red;
            else if (rank <= 6) color = chalk.yellow;
            console.log(`  ${color(`${rank}. ${name}`)} | 平均耗时: ${chalk.white(avgDuration + 'h')} | 中断率: ${chalk.white(interruptionRate + '%')}`);
          });
        }
      } else if (analysisType === 'nearmiss') {
        const result = await runNearMissDetection({
          department: department || undefined,
          verbose: true
        });

        console.log(chalk.green('\n✓ 近 miss 检测完成\n'));
        console.log(chalk.bold('=== 风险事件列表 ==='));
        if (result.events && result.events.length > 0) {
          result.events.slice(0, 10).forEach((event: any) => {
            const riskLevel = event.risk_level || 'low';
            let color = chalk.green;
            let label = '低风险';
            if (riskLevel === 'high') { color = chalk.red; label = '高风险'; }
            else if (riskLevel === 'medium') { color = chalk.yellow; label = '中风险'; }
            console.log(`  [${color(label)}] ${chalk.white(event.event_id)} | ${event.signal_type || '未知信号'} | 评分: ${event.anomaly_score ? event.anomaly_score.toFixed(3) : '0.000'}`);
          });
        } else {
          console.log(chalk.gray('  未检测到近 miss 事件'));
        }
      } else if (analysisType === 'report') {
        const frictionResult = await runFrictionAnalysis({
          department: department || undefined,
          shift: shift || undefined,
          verbose: false
        });

        const nearmissResult = await runNearMissDetection({
          department: department || undefined,
          verbose: false
        });

        console.log(chalk.green('\n✓ 综合报告生成完成\n'));
        console.log(chalk.bold('=== 执行摘要 ==='));
        console.log(`总事件数: ${chalk.white(frictionResult.total_events || 0)}`);
        console.log(`平均上报耗时: ${chalk.white(frictionResult.overall_avg_duration ? frictionResult.overall_avg_duration.toFixed(2) + 'h' : 'N/A')}`);
        console.log(`近 miss 风险事件: ${chalk.white(nearmissResult.total || 0)}`);

        console.log(chalk.bold('\n=== 摩擦系数分析 ==='));
        if (frictionResult.by_department && frictionResult.by_department.length > 0) {
          frictionResult.by_department.slice(0, 5).forEach((dept: any) => {
            console.log(`  • ${dept.department}: ${dept.avg_duration ? dept.avg_duration.toFixed(2) : '0.00'}h`);
          });
        }

        console.log(chalk.bold('\n=== 近 miss 分析 ==='));
        if (nearmissResult.by_department && nearmissResult.by_department.length > 0) {
          nearmissResult.by_department.slice(0, 5).forEach((dept: any) => {
            console.log(`  • ${dept.department}: ${dept.count} 个风险事件`);
          });
        }
      }

      console.log(chalk.gray('\n分析完成，按 Ctrl+C 退出\n'));
    } catch (error) {
      console.error(chalk.red('✗ 交互式分析失败:'), error);
      process.exit(1);
    }
  });

program.parse(process.argv);