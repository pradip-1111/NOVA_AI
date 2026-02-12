# Quick Start Guide

## Installation

```bash
cd d:\NOVA_AI
pip install -r requirements.txt
```

## Running the System

### Demo Mode (Recommended for First Run)
```bash
python main.py --demo-mode --duration 60
```

This will:
- Start all 5 agents
- Run for 60 seconds
- Automatically detect and resolve simulated incidents
- Generate audit reports

### Production Mode
```bash
python main.py
```

Runs indefinitely until Ctrl+C.

## What to Expect

1. **System Startup**
   ```
   🤖 MULTI-AGENT INCIDENT RESPONSE SYSTEM - ONLINE
   
   Active Agents:
     • MonitorAgent    - Detecting anomalies
     • DiagnosisAgent  - Analyzing root causes
     • PlannerAgent    - Creating action plans
     • ExecutorAgent   - Executing actions
     • AuditorAgent    - Generating reports
   ```

2. **Incident Detection**
   ```
   🚨 INCIDENT DETECTED: INC-20260212-0001 - High memory usage: 92.3%
   ```

3. **Automatic Resolution**
   - Diagnosis completes in ~5 seconds
   - Plan created in ~3 seconds
   - Actions executed in ~10 seconds
   - Audit report generated

4. **Audit Report**
   - Saved to `logs/audit_report_INC-*.txt`
   - Displayed in console
   - Includes lessons learned and recommendations

## Configuration

Edit `config.py` to customize:

```python
# Safety thresholds
MIN_CONFIDENCE_FOR_EXECUTION = 0.7  # Lower = more simulations

# Monitoring frequency
MONITOR_INTERVAL_SECONDS = 30  # How often to check metrics

# Anomaly sensitivity
ANOMALY_THRESHOLD_STDDEV = 2.5  # Higher = fewer alerts
```

## Viewing Logs

- **System log**: `logs/system.log`
- **Audit log**: `logs/audit.log`
- **Audit reports**: `logs/audit_report_*.txt`

## Troubleshooting

**No incidents detected?**
- Increase monitoring frequency: `MONITOR_INTERVAL_SECONDS = 10`
- The system uses random anomaly injection (10% chance per check)

**Too many simulations?**
- Lower confidence threshold: `MIN_CONFIDENCE_FOR_EXECUTION = 0.5`

**Want to see more details?**
- Change log level: `LOG_LEVEL = "DEBUG"` in config.py

## Next Steps

1. **Test with sample incidents**: `python examples/sample_incidents.py`
2. **Review audit reports**: Check `logs/` directory
3. **Customize actions**: Edit `tools/executors.py`
4. **Add new agents**: Extend `agents/base_agent.py`

## For Production

See [README.md](file:///d:/NOVA_AI/README.md) for AWS integration guide.
