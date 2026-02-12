# 🤖 Autonomous Multi-Agent Incident Response System

An intelligent, self-healing production monitoring system powered by **Amazon Nova 2 Lite** that detects, diagnoses, and resolves incidents with minimal human intervention.

## 🎯 Overview

This system implements a multi-agent architecture where specialized AI agents collaborate to handle production incidents autonomously. Each agent has a specific role in the incident response workflow, communicating via structured JSON messages and using Amazon Nova 2 Lite for intelligent decision-making.

## 🏗️ Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   Monitor   │────▶│  Diagnosis   │────▶│   Planner   │
│    Agent    │     │    Agent     │     │    Agent    │
└─────────────┘     └──────────────┘     └─────────────┘
                                                │
                                                ▼
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   Auditor   │◀────│   Executor   │◀────│  Message    │
│    Agent    │     │    Agent     │     │    Queue    │
└─────────────┘     └──────────────┘     └─────────────┘
```

### Agent Responsibilities

1. **Monitor Agent** 🔍
   - Continuously ingests logs, metrics, and alerts
   - Detects anomalies using statistical thresholds
   - Triggers incident workflow when issues detected

2. **Diagnosis Agent** 🧠
   - Analyzes incident symptoms using Amazon Nova 2 Lite
   - Cross-references against historical patterns
   - Outputs top 3 root cause hypotheses with probability scores

3. **Planner Agent** 📋
   - Creates safe, effective execution plans
   - Assesses risk and impact of proposed actions
   - Generates rollback steps and safety checks

4. **Executor Agent** ⚡
   - Executes actions (restart service, scale resources, etc.)
   - Enforces safety constraints (simulation mode for low confidence)
   - Reports success/failure with evidence

5. **Auditor Agent** 📊
   - Reviews all actions taken
   - Validates correctness and safety
   - Generates comprehensive post-incident reports

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- AWS account with Amazon Bedrock access (for production)
- AWS credentials configured (for production)

### Installation

```bash
# Clone the repository
cd NOVA_AI

# Install dependencies
pip install -r requirements.txt

# Create logs directory
mkdir logs
```

### Running the System

**Demo Mode** (Recommended for testing):
```bash
python main.py --demo-mode --duration 120
```

**Production Mode**:
```bash
python main.py
```

The system will:
1. Start all 5 agents in separate threads
2. Begin monitoring for anomalies
3. Automatically detect, diagnose, and resolve incidents
4. Generate audit reports for each incident

## 📊 Key Features

### ✅ Autonomous Operation
- Minimal human intervention required
- Self-healing capabilities
- Continuous learning from past incidents

### ✅ Safety-First Design
- Confidence scoring for all decisions
- Simulation mode for actions with confidence < 0.7
- Comprehensive audit trail for compliance

### ✅ Intelligent Reasoning
- Powered by Amazon Nova 2 Lite for root cause analysis
- Pattern matching against historical incidents
- Risk-aware action planning

### ✅ Structured Communication
- All inter-agent messages use JSON format
- Correlation IDs for tracking related messages
- Topic-based pub/sub message queue

## 🔧 Configuration

Edit `config.py` to customize:

```python
# Safety Thresholds
MIN_CONFIDENCE_FOR_EXECUTION = 0.7  # Actions below this run in simulation
MIN_CONFIDENCE_FOR_AUTO_APPROVAL = 0.9  # Auto-approve threshold

# Monitoring
MONITOR_INTERVAL_SECONDS = 30  # How often to check metrics
ANOMALY_THRESHOLD_STDDEV = 2.5  # Anomaly detection sensitivity

# Amazon Nova
NOVA_MODEL_ID = "amazon.nova-lite-v1:0"
NOVA_TEMPERATURE = 0.7
```

## 📈 Success Metrics

The system tracks:
- **Mean Time to Resolution (MTTR)** - Average time from detection to resolution
- **Diagnosis Accuracy** - Percentage of correct root cause identifications
- **Action Safety Score** - Safety rating of executed actions (0-1)
- **Automation Rate** - Percentage of incidents resolved without human intervention

## 🔒 Safety Rules

1. **Never perform destructive actions without confirmation**
2. **Prefer simulation mode if confidence < 0.7**
3. **Log every action for auditability**
4. **Require approval for HIGH-risk actions**
5. **Always include rollback steps in plans**

## 📝 Example Output

```
╔══════════════════════════════════════════════════════════════╗
║           INCIDENT RESOLUTION AUDIT REPORT                   ║
╚══════════════════════════════════════════════════════════════╝

Report ID: INC-20260212-0001-AUDIT
Incident ID: INC-20260212-0001
Resolution Time: 45.23 seconds
Status: ✓ RESOLVED
Safety Score: 0.95/1.0

INCIDENT SUMMARY
HIGH severity incident: High memory usage: 92.3%; Elevated error rate: 3.45%

DIAGNOSIS
Plan based on Memory leak in application causing OOM errors (prob: 0.75)

ACTIONS TAKEN (2)
1. INC-20260212-0001-A1 - ✓ SUCCESS
2. INC-20260212-0001-A2 - ✓ SUCCESS

LESSONS LEARNED
• Memory monitoring alerts should trigger earlier
• Automated heap dump collection would speed diagnosis
• Service restart resolved immediate issue effectively

RECOMMENDATIONS
• Implement automatic memory leak detection
• Add circuit breakers for external dependencies
• Increase monitoring granularity for memory metrics
```

## 🛠️ Project Structure

```
NOVA_AI/
├── agents/
│   ├── base_agent.py       # Base class for all agents
│   ├── monitor_agent.py    # Anomaly detection
│   ├── diagnosis_agent.py  # Root cause analysis
│   ├── planner_agent.py    # Action planning
│   ├── executor_agent.py   # Action execution
│   └── auditor_agent.py    # Post-incident review
├── tools/
│   └── executors.py        # Action implementations
├── config.py               # System configuration
├── models.py               # Data models
├── message_queue.py        # Agent communication
├── nova_client.py          # Amazon Nova 2 Lite client
├── orchestrator.py         # Multi-agent coordinator
├── main.py                 # Application entry point
└── requirements.txt        # Python dependencies
```

## 🌟 Amazon Nova 2 Lite Integration

This system leverages Amazon Nova 2 Lite for:

1. **Root Cause Analysis** - Analyzing incident symptoms and inferring likely causes
2. **Action Planning** - Creating safe, effective resolution plans
3. **Post-Incident Review** - Generating lessons learned and recommendations

### Why Nova 2 Lite?

- **Cost-effective** - Optimized for high-throughput reasoning tasks
- **Fast inference** - Low latency for real-time incident response
- **Structured outputs** - Reliable JSON responses for agent communication
- **AWS-native** - Seamless integration with CloudWatch, Lambda, etc.

## 🚧 Production Deployment

For production use:

1. **Configure AWS credentials**:
   ```bash
   export AWS_ACCESS_KEY_ID=your_key
   export AWS_SECRET_ACCESS_KEY=your_secret
   export AWS_REGION=us-east-1
   ```

2. **Update `nova_client.py`** to use real Bedrock API:
   ```python
   import boto3
   bedrock = boto3.client('bedrock-runtime', region_name=Config.AWS_REGION)
   ```

3. **Integrate with your monitoring stack**:
   - Connect to CloudWatch for metrics
   - Ingest logs from CloudWatch Logs
   - Subscribe to SNS topics for alerts

4. **Set up persistent storage**:
   - Store incidents in DynamoDB
   - Save audit reports to S3
   - Use RDS for historical pattern database

## 📄 License

MIT License - See LICENSE file for details

## 🤝 Contributing

Contributions welcome! Please open an issue or submit a pull request.

## 📧 Contact

For questions or support, please open an issue on GitHub.

---

**Built with ❤️ using Amazon Nova 2 Lite**
