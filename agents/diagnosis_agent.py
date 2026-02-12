"""
Diagnosis Agent - Analyzes incidents and determines root causes
"""
import json
import uuid
from typing import List, Dict, Any

from agents.base_agent import BaseAgent
from models import (
    MessageType, Incident, Hypothesis, ConfidenceScore
)
from config import Config


class DiagnosisAgent(BaseAgent):
    """
    Analyzes symptoms and infers root causes using Amazon Nova 2 Lite
    """
    
    def __init__(self):
        super().__init__("DiagnosisAgent")
        
        # Subscribe to incident detection messages
        self.subscribe([MessageType.INCIDENT_DETECTED])
        
        # Known patterns database (simplified)
        self.known_patterns = {
            "high_memory": {
                "symptoms": ["memory_usage > 85%"],
                "causes": ["Memory leak", "Insufficient resources", "Memory-intensive workload"],
                "probability": 0.75
            },
            "high_cpu": {
                "symptoms": ["cpu_usage > 80%"],
                "causes": ["Infinite loop", "CPU-intensive task", "Insufficient resources"],
                "probability": 0.70
            },
            "high_error_rate": {
                "symptoms": ["error_rate > 2%"],
                "causes": ["Application bug", "Database issues", "External dependency failure"],
                "probability": 0.80
            },
            "slow_response": {
                "symptoms": ["response_time > 1000ms"],
                "causes": ["Database slow query", "Network latency", "Resource contention"],
                "probability": 0.65
            }
        }
    
    def analyze_incident(self, incident: Incident) -> List[Hypothesis]:
        """
        Analyze incident and generate hypotheses using Nova
        """
        self.logger.info(f"Analyzing incident: {incident.incident_id}")
        
        # Prepare prompt for Nova
        prompt = self._build_diagnosis_prompt(incident)
        
        # Invoke Nova for reasoning
        nova_response = self.invoke_nova(
            prompt=prompt,
            system_prompt="You are an expert SRE analyzing production incidents. Provide root cause hypotheses ranked by probability."
        )
        
        # Parse Nova response and create hypotheses
        hypotheses = self._parse_diagnosis_response(nova_response, incident)
        
        self.logger.info(f"Generated {len(hypotheses)} hypotheses for {incident.incident_id}")
        return hypotheses
    
    def _build_diagnosis_prompt(self, incident: Incident) -> str:
        """Build prompt for Nova diagnosis"""
        metrics = incident.signals.get("metrics", {})
        
        prompt = f"""
Analyze this production incident and provide the top {Config.MAX_DIAGNOSIS_HYPOTHESES} root cause hypotheses.

INCIDENT DETAILS:
- ID: {incident.incident_id}
- Severity: {incident.severity}
- Description: {incident.description}
- Timestamp: {incident.timestamp}

OBSERVED METRICS:
- CPU Usage: {metrics.get('cpu_usage', 'N/A')}%
- Memory Usage: {metrics.get('memory_usage', 'N/A')}%
- Error Rate: {metrics.get('error_rate', 'N/A')}%
- Response Time: {metrics.get('response_time_ms', 'N/A')}ms
- Active Connections: {metrics.get('active_connections', 'N/A')}

Based on these signals, what are the most likely root causes?
Rank them by probability and provide evidence and suggested actions for each.
"""
        return prompt
    
    def _parse_diagnosis_response(self, 
                                  nova_response: Dict[str, Any],
                                  incident: Incident) -> List[Hypothesis]:
        """Parse Nova response into Hypothesis objects"""
        try:
            # Parse JSON response from Nova
            hypotheses_data = json.loads(nova_response["response"])
            
            hypotheses = []
            for i, hyp_data in enumerate(hypotheses_data[:Config.MAX_DIAGNOSIS_HYPOTHESES]):
                hypothesis = Hypothesis(
                    hypothesis_id=f"{incident.incident_id}-H{i+1}",
                    description=hyp_data["description"],
                    probability=hyp_data["probability"],
                    evidence=hyp_data["evidence"],
                    suggested_actions=hyp_data["suggested_actions"],
                    confidence=self.create_confidence_score(
                        score=nova_response.get("confidence", 0.75),
                        justification=nova_response.get("reasoning", "Nova analysis"),
                        factors={
                            "pattern_match": 0.8,
                            "signal_quality": 0.85,
                            "historical_data": 0.7
                        }
                    )
                )
                hypotheses.append(hypothesis)
            
            return hypotheses
            
        except Exception as e:
            self.logger.error(f"Failed to parse diagnosis response: {e}")
            # Return fallback hypothesis
            return [self._create_fallback_hypothesis(incident)]
    
    def _create_fallback_hypothesis(self, incident: Incident) -> Hypothesis:
        """Create a fallback hypothesis if Nova parsing fails"""
        return Hypothesis(
            hypothesis_id=f"{incident.incident_id}-H1",
            description="System resource exhaustion or application error",
            probability=0.60,
            evidence=["Anomalous metrics detected", "Pattern analysis inconclusive"],
            suggested_actions=["restart_service", "notify_team"],
            confidence=self.create_confidence_score(
                score=0.60,
                justification="Fallback diagnosis due to analysis error",
                factors={"fallback": 1.0}
            )
        )
    
    def process_message(self, message):
        """Process incoming messages"""
        if message.message_type == MessageType.INCIDENT_DETECTED:
            # Reconstruct incident from payload
            incident = Incident.from_dict(message.payload)
            
            # Analyze and generate hypotheses
            hypotheses = self.analyze_incident(incident)
            
            # Log the diagnosis
            self.log_action("diagnosis_completed", {
                "incident_id": incident.incident_id,
                "hypotheses_count": len(hypotheses),
                "top_hypothesis": hypotheses[0].description if hypotheses else "None"
            })
            
            # Send diagnosis to planner
            self.send_message(
                message_type=MessageType.DIAGNOSIS_RESPONSE,
                recipient="PlannerAgent",
                payload={
                    "incident": incident.to_dict(),
                    "hypotheses": [h.to_dict() for h in hypotheses]
                },
                correlation_id=message.message_id
            )
            
            self.logger.info(f"Diagnosis sent to PlannerAgent for {incident.incident_id}")
    
    def run(self):
        """Main agent loop"""
        self.logger.info("DiagnosisAgent ready and waiting for incidents...")
        
        while self.running:
            try:
                # Wait for messages
                message = self.receive_message(timeout=2.0)
                
                if message:
                    self.process_message(message)
                    
            except Exception as e:
                self.logger.error(f"Error processing message: {e}", exc_info=True)
