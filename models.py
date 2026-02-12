"""
Data models for Multi-Agent Incident Response System
"""
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum
import json


class MessageType(Enum):
    """Types of messages exchanged between agents"""
    INCIDENT_DETECTED = "incident_detected"
    DIAGNOSIS_REQUEST = "diagnosis_request"
    DIAGNOSIS_RESPONSE = "diagnosis_response"
    PLAN_REQUEST = "plan_request"
    PLAN_RESPONSE = "plan_response"
    EXECUTE_REQUEST = "execute_request"
    EXECUTE_RESPONSE = "execute_response"
    AUDIT_REQUEST = "audit_request"
    AUDIT_RESPONSE = "audit_response"


class IncidentStatus(Enum):
    """Incident lifecycle status"""
    DETECTED = "detected"
    DIAGNOSING = "diagnosing"
    PLANNING = "planning"
    EXECUTING = "executing"
    RESOLVED = "resolved"
    FAILED = "failed"


@dataclass
class ConfidenceScore:
    """Confidence score with justification"""
    score: float  # 0.0 to 1.0
    justification: str
    factors: Dict[str, float] = field(default_factory=dict)
    
    def __post_init__(self):
        if not 0.0 <= self.score <= 1.0:
            raise ValueError(f"Confidence score must be between 0 and 1, got {self.score}")
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Incident:
    """Represents a production incident"""
    incident_id: str
    timestamp: datetime
    severity: str
    title: str
    description: str
    signals: Dict[str, Any]  # logs, metrics, alerts
    status: IncidentStatus = IncidentStatus.DETECTED
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        data['status'] = self.status.value
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Incident':
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        data['status'] = IncidentStatus(data['status'])
        return cls(**data)


@dataclass
class Hypothesis:
    """Root cause hypothesis"""
    hypothesis_id: str
    description: str
    probability: float  # 0.0 to 1.0
    evidence: List[str]
    suggested_actions: List[str]
    confidence: ConfidenceScore
    
    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['confidence'] = self.confidence.to_dict()
        return data


@dataclass
class Action:
    """Executable action"""
    action_id: str
    action_type: str
    parameters: Dict[str, Any]
    description: str
    risk_level: str  # LOW, MEDIUM, HIGH, CRITICAL
    rollback_steps: List[str]
    estimated_duration_seconds: int
    requires_approval: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ExecutionPlan:
    """Plan for incident resolution"""
    plan_id: str
    incident_id: str
    actions: List[Action]
    confidence: ConfidenceScore
    total_estimated_duration: int
    safety_checks: List[str]
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        data['confidence'] = self.confidence.to_dict()
        data['actions'] = [action.to_dict() for action in self.actions]
        return data


@dataclass
class ExecutionResult:
    """Result of action execution"""
    action_id: str
    success: bool
    timestamp: datetime
    evidence: Dict[str, Any]
    error_message: Optional[str] = None
    simulation_mode: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        return data


@dataclass
class AuditReport:
    """Post-incident audit report"""
    report_id: str
    incident_id: str
    incident_summary: str
    diagnosis_summary: str
    actions_taken: List[ExecutionResult]
    resolution_time_seconds: float
    success: bool
    lessons_learned: List[str]
    recommendations: List[str]
    safety_score: float  # 0.0 to 1.0
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        data['actions_taken'] = [result.to_dict() for result in self.actions_taken]
        return data
    
    def to_human_readable(self) -> str:
        """Generate human-readable report"""
        report = f"""
╔══════════════════════════════════════════════════════════════╗
║           INCIDENT RESOLUTION AUDIT REPORT                   ║
╚══════════════════════════════════════════════════════════════╝

Report ID: {self.report_id}
Incident ID: {self.incident_id}
Timestamp: {self.created_at.strftime('%Y-%m-%d %H:%M:%S')}
Resolution Time: {self.resolution_time_seconds:.2f} seconds
Status: {'✓ RESOLVED' if self.success else '✗ FAILED'}
Safety Score: {self.safety_score:.2f}/1.0

INCIDENT SUMMARY
{self.incident_summary}

DIAGNOSIS
{self.diagnosis_summary}

ACTIONS TAKEN ({len(self.actions_taken)})
"""
        for i, action in enumerate(self.actions_taken, 1):
            status = "✓ SUCCESS" if action.success else "✗ FAILED"
            mode = " [SIMULATION]" if action.simulation_mode else ""
            report += f"\n{i}. {action.action_id} - {status}{mode}"
            if action.error_message:
                report += f"\n   Error: {action.error_message}"
        
        report += f"\n\nLESSONS LEARNED\n"
        for lesson in self.lessons_learned:
            report += f"• {lesson}\n"
        
        report += f"\nRECOMMENDATIONS\n"
        for rec in self.recommendations:
            report += f"• {rec}\n"
        
        report += "\n" + "═" * 64 + "\n"
        return report


@dataclass
class AgentMessage:
    """Message exchanged between agents"""
    message_id: str
    message_type: MessageType
    sender: str
    recipient: str
    payload: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    correlation_id: Optional[str] = None  # For tracking related messages
    
    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['message_type'] = self.message_type.value
        data['timestamp'] = self.timestamp.isoformat()
        return data
    
    def to_json(self) -> str:
        """Serialize to JSON string"""
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AgentMessage':
        data['message_type'] = MessageType(data['message_type'])
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)
