// 英文提示文本
export const en = {
  app: {
    title: 'Adverse Event Reporting Friction Analyzer',
    version: 'v1.0.0',
    tagline: 'Quantifying reporting friction coefficients from qualitative discussions to quantitative metrics'
  },
  commands: {
    friction: {
      name: 'friction',
      description: 'Friction coefficient analysis',
      options: {
        dept: 'Filter by department',
        shift: 'Filter by shift',
        type: 'Filter by event type',
        top: 'Display top N',
        json: 'Output JSON format',
        csv: 'Output CSV format',
        export: 'Export to path',
        verbose: 'Show verbose logs'
      }
    },
    nearmiss: {
      name: 'nearmiss',
      description: 'Near-miss event detection',
      options: {
        dept: 'Filter by department',
        riskLevel: 'Risk level filter (high/medium/low)',
        top: 'Display top N',
        json: 'Output JSON format',
        verbose: 'Show verbose logs'
      }
    },
    report: {
      name: 'report',
      description: 'Generate comprehensive analysis report',
      options: {
        dept: 'Filter by department',
        output: 'Output to path',
        format: 'Output format (console/json)'
      }
    },
    serve: {
      name: 'serve',
      description: 'Start local web visualization service',
      options: {
        port: 'Port number'
      }
    }
  },
  output: {
    loading: 'Loading data...',
    success: '✓ Success',
    error: '✗ Failed',
    warning: '⚠ Warning',
    info: 'ℹ Info'
  },
  table: {
    rank: 'Rank',
    department: 'Department',
    avgDuration: 'Avg Duration(h)',
    maxDuration: 'Max Duration(h)',
    interruptionRate: 'Interruption Rate(%)',
    modificationCount: 'Avg Modifications',
    eventCount: 'Events',
    duration: 'Duration(h)',
    score: 'Anomaly Score',
    signalType: 'Signal Type',
    riskLevel: 'Risk Level',
    eventId: 'Event ID'
  },
  risk: {
    high: 'High Risk',
    medium: 'Medium Risk',
    low: 'Low Risk'
  },
  sections: {
    summary: 'Executive Summary',
    frictionAnalysis: 'Friction Analysis',
    nearmissAnalysis: 'Near-Miss Analysis',
    recommendations: 'Recommendations'
  },
  recommendations: {
    highFrictionDept: 'Focus on {department}, average reporting duration {duration}h, recommend process optimization or additional training',
    highInterruptionRate: 'Overall interruption rate is high, recommend checking system stability and usability',
    manyNearmiss: 'Many near-miss events, recommend strengthening double-check mechanism at key points',
    normal: 'All indicators are normal, maintain current process'
  },
  errors: {
    pythonNotAvailable: 'Python engine not available, using mock data',
    dataLoadFailed: 'Data loading failed',
    analysisFailed: 'Analysis failed',
    serverStartFailed: 'Server start failed',
    exportFailed: 'Export failed'
  }
};

export type I18nKey = typeof en;