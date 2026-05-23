// 中文提示文本
export const zh = {
  app: {
    title: '不良事件上报摩擦系数分析器',
    version: 'v1.0.0',
    tagline: '让上报摩擦系数从定性讨论变为定量指标'
  },
  commands: {
    friction: {
      name: 'friction',
      description: '摩擦系数分析',
      options: {
        dept: '按科室筛选',
        shift: '按班次筛选',
        type: '按事件类型筛选',
        top: '显示前N名',
        json: '输出JSON格式',
        csv: '输出CSV格式',
        export: '导出到指定路径',
        verbose: '显示详细日志'
      }
    },
    nearmiss: {
      name: 'nearmiss',
      description: '近 miss 事件检测',
      options: {
        dept: '按科室筛选',
        riskLevel: '风险等级筛选 (high/medium/low)',
        top: '显示前N名',
        json: '输出JSON格式',
        verbose: '显示详细日志'
      }
    },
    report: {
      name: 'report',
      description: '生成综合分析报告',
      options: {
        dept: '按科室筛选',
        output: '输出到指定路径',
        format: '输出格式 (console/json)'
      }
    },
    serve: {
      name: 'serve',
      description: '启动本地 Web 可视化服务',
      options: {
        port: '端口号'
      }
    }
  },
  output: {
    loading: '正在加载数据...',
    success: '✓ 操作成功',
    error: '✗ 操作失败',
    warning: '⚠ 警告',
    info: 'ℹ 信息'
  },
  table: {
    rank: '排名',
    department: '科室',
    avgDuration: '平均耗时(h)',
    maxDuration: '最大耗时(h)',
    interruptionRate: '中断率(%)',
    modificationCount: '平均修改次数',
    eventCount: '事件数',
    duration: '耗时(h)',
    score: '异常评分',
    signalType: '信号类型',
    riskLevel: '风险等级',
    eventId: '事件ID'
  },
  risk: {
    high: '高风险',
    medium: '中风险',
    low: '低风险'
  },
  sections: {
    summary: '执行摘要',
    frictionAnalysis: '摩擦系数分析',
    nearmissAnalysis: '近 miss 分析',
    recommendations: '改进建议'
  },
  recommendations: {
    highFrictionDept: '重点关注 {department}，平均上报耗时 {duration}h，建议优化流程或增加培训',
    highInterruptionRate: '整体中断率偏高，建议检查系统稳定性和操作便捷性',
    manyNearmiss: '近 miss 事件较多，建议加强关键环节的二次确认机制',
    normal: '各项指标正常，维持现有流程即可'
  },
  errors: {
    pythonNotAvailable: 'Python 引擎不可用，使用模拟数据',
    dataLoadFailed: '数据加载失败',
    analysisFailed: '分析失败',
    serverStartFailed: '服务启动失败',
    exportFailed: '导出失败'
  }
};

export type I18nKey = typeof zh;