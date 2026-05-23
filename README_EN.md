# Adverse Event Reporting Friction Analyzer

## Project Overview

Quantify the reporting friction coefficient (reporting duration, interruption rate, modification count) across departments/shifts/event types, and use IsolationForest to detect near-miss abnormal signals. Help the nursing department identify real obstacles and make targeted improvements, transforming reporting rates from qualitative discussion to quantitative metrics.

## Core Modules

- **Data Adapter Layer**: CSV data reading, supporting real hospital data import
- **Friction Coefficient Calculation Engine**: Reporting duration, interruption rate, modification count statistical analysis
- **Near-Miss Detection Engine**: IsolationForest-based abnormal signal detection
- **CLI Color Report**: TypeScript/Node.js CLI with chalk color output
- **HTML Visualization Dashboard**: Chart.js interactive charts

## Tech Stack

- **Python**: Core engine (pandas, numpy, scikit-learn)
- **TypeScript/Node.js**: CLI + Web visualization

## Directory Structure

```
event-reporting-friction-analyzer/
├── cli/                    # TypeScript/Node.js CLI
│   ├── src/
│   │   ├── commands/      # CLI commands (friction, nearmiss, report)
│   │   ├── types/         # TypeScript type definitions
│   │   └── server.ts      # Local web service
│   └── public/            # Static resources (HTML visualization)
├── src/                   # Python core engine
│   ├── data_adapter.py   # Data adapter layer
│   ├── friction_engine.py # Friction coefficient calculation
│   ├── near_miss_engine.py # Near-miss detection
│   └── main.py           # CLI entry point
├── data/                  # Data directory
├── tests/                 # Python unit tests
└── docs/                  # Project documentation

```

## Quick Start

### Python Environment

```bash
# Install dependencies
pip install -r requirements.txt

# Run friction analysis
python src/main.py --input data/simulated_events.csv --report-type friction

# Run near-miss detection
python src/main.py --input data/simulated_events.csv --report-type nearmiss
```

### Node.js CLI

```bash
cd cli
npm install

# Friction analysis
npx ts-node src/index.ts friction --dept 急诊科

# Near-miss detection
npx ts-node src/index.ts nearmiss --risk-level high

# Comprehensive report
npx ts-node src/index.ts report --format console

# Start visualization dashboard
npx ts-node src/index.ts serve
```

### Docker

```bash
docker build -t friction-analyzer .
docker run friction-analyzer friction --input /data/simulated_events.csv
```

## Features

### Friction Coefficient Analysis

- **Reporting Duration**: Time difference from event occurrence to reporting completion, stratified by department/shift/event type
- **Interruption Rate**: Interruption count / total reporting count
- **Modification Count**: Modification count distribution heatmap
- **Box Plot**: Duration distribution visualization across dimensions

### Near-Miss Detection

- Uses IsolationForest to detect near-miss patterns from auxiliary signals (registration records, critical lab values, pharmacy returns)
- Outputs event ID, signal type, anomaly score, risk level

### Visualization Dashboard

- KPI cards: Total event count, average reporting duration, interruption rate, near-miss risk event count
- Friction coefficient专题页: Box plots, heatmaps, department rankings
- Near-miss专题页: Scatter plots, risk maps, event lists

## Data Format

### simulated_events.csv

| Field | Description |
|------|------|
| event_id | Event ID |
| patient_id | Patient ID (anonymized) |
| department | Department |
| shift | Shift (day/night) |
| event_type | Event type |
| occurred_at | Occurrence time |
| reported_at | Reporting time |
| category | Event category |
| modified_count | Modification count |
| reopened | Whether reopened |

## Recommendations

Automatically generate department priority rankings and improvement measures based on friction coefficient and near-miss analysis results.

---

## Support the Author

If you find this project helpful, your support is appreciated!
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Currency | Address |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |