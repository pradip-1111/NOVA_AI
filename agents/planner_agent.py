"""
Planner Agent - Creates execution plans for incident resolution
"""
import json
import uuid
from typing import List, Dict, Any
from datetime import datetime

from agents.base_agent import BaseAgent
from models import (
    MessageType, Incident, Hypothesis, Action, ExecutionPlan, ConfidenceScore
)
from config import Config


class PlannerAgent(BaseAgent):
    """
    Decides next best action based on risk, impact, and confidence
    """
    
    def __init__(self):
        super().__init__("PlannerAgent")
        
        # Subscribe to diagnosis responses
        self.subscribe([MessageType.DIAGNOSIS_RESPONSE])
        
        # Action risk profiles
        self.action_risks = {
            "restart_service": "MEDIUM",
            "scale_resources": "LOW",
            "run_script": "HIGH",
            "create_ticket": "LOW",
            "notify_team": "LOW",
            "rollback_deployment": "HIGH",
            "clear_cache": "LOW",
            "restart_container": "MEDIUM"
        }
    
    def create_plan(self, 
                   incident: Incident,
                   hypotheses: List[Hypothesis]) -> ExecutionPlan:
        """
        Create an execution plan based on diagnosis
        """
        self.logger.info(f"Creating execution plan for {incident.incident_id}")
        
        # Get top hypothesis
        top_hypothesis = hypotheses[0] if hypotheses else None
        
        if not top_hypothesis:
            return self._create_minimal_plan(incident)
        
        # Build prompt for Nova
        prompt = self._build_planning_prompt(incident, hypotheses)
        
        # Invoke Nova for planning
        nova_response = self.invoke_nova(
            prompt=prompt,
            system_prompt="You are an expert SRE creating safe, effective incident resolution plans."
        )
        
        # Parse response into execution plan
        plan = self._parse_planning_response(nova_response, incident, top_hypothesis)
        
        self.logger.info(f"Created plan {plan.plan_id} with {len(plan.actions)} actions")
        return plan
    
    def _build_planning_prompt(self, 
                               incident: Incident,
                               hypotheses: List[Hypothesis]) -> str:
        """Build prompt for Nova planning"""
        hyp_summary = "\n".join([
            f"{i+1}. {h.description} (probability: {h.probability:.2f})"
            for i, h in enumerate(hypotheses)
        ])
        
        prompt = f"""
Create an execution plan to resolve this incident safely and effectively.

INCIDENT: {incident.incident_id}
Severity: {incident.severity}
Description: {incident.description}

TOP HYPOTHESES:
{hyp_summary}

AVAILABLE ACTIONS:
{', '.join(Config.ALLOWED_ACTIONS)}

Create a plan that:
1. Addresses the most likely root cause
2. Minimizes risk to production
3. Includes rollback steps
4. Has appropriate safety checks

Consider that actions with confidence < {Config.MIN_CONFIDENCE_FOR_EXECUTION} will run in simulation mode.
"""
        return prompt
    
    def _parse_planning_response(self,
                                 nova_response: Dict[str, Any],
                                 incident: Incident,
                                 hypothesis: Hypothesis) -> ExecutionPlan:
        """Parse Nova response into ExecutionPlan"""
        try:
            plan_data = json.loads(nova_response["response"])
            
            actions = []
            total_duration = 0
            
            for i, action_data in enumerate(plan_data["actions"]):
                action = Action(
                    action_id=f"{incident.incident_id}-A{i+1}",
                    action_type=action_data["action_type"],
                    parameters=action_data.get("parameters", {}),
                    description=action_data["description"],
                    risk_level=action_data.get("risk_level", "MEDIUM"),
                    rollback_steps=plan_data.get("rollback_steps", []),
                    estimated_duration_seconds=action_data.get("estimated_duration_seconds", 30),
                    requires_approval=(action_data.get("risk_level") == "HIGH")
                )
                actions.append(action)
                total_duration += action.estimated_duration_seconds
            
            # Calculate plan confidence
            plan_confidence = self.create_confidence_score(
                score=min(nova_response.get("confidence", 0.75), hypothesis.confidence.score),
                justification=f"Plan based on {hypothesis.description} (prob: {hypothesis.probability:.2f})",
                factors={
                    "hypothesis_confidence": hypothesis.confidence.score,
                    "nova_confidence": nova_response.get("confidence", 0.75),
                    "action_safety": self._calculate_safety_score(actions)
                }
            )
            
            plan = ExecutionPlan(
                plan_id=f"{incident.incident_id}-PLAN",
                incident_id=incident.incident_id,
                actions=actions,
                confidence=plan_confidence,
                total_estimated_duration=total_duration,
                safety_checks=plan_data.get("safety_checks", [])
            )
            
            return plan
            
        except Exception as e:
            self.logger.error(f"Failed to parse planning response: {e}")
            return self._create_minimal_plan(incident)
    
    def _calculate_safety_score(self, actions: List[Action]) -> float:
        """Calculate overall safety score for actions"""
        if not actions:
            return 1.0
        
        risk_scores = {"LOW": 1.0, "MEDIUM": 0.7, "HIGH": 0.4, "CRITICAL": 0.2}
        scores = [risk_scores.get(action.risk_level, 0.5) for action in actions]
        return sum(scores) / len(scores)
    
    def _create_minimal_plan(self, incident: Incident) -> ExecutionPlan:
        """Create a minimal safe plan"""
        actions = [
            Action(
                action_id=f"{incident.incident_id}-A1",
                action_type="create_ticket",
                parameters={"title": f"Investigate {incident.incident_id}", "priority": incident.severity},
                description="Create ticket for manual investigation",
                risk_level="LOW",
                rollback_steps=[],
                estimated_duration_seconds=5,
                requires_approval=False
            ),
            Action(
                action_id=f"{incident.incident_id}-A2",
                action_type="notify_team",
                parameters={"severity": incident.severity, "incident_id": incident.incident_id},
                description="Notify on-call team",
                risk_level="LOW",
                rollback_steps=[],
                estimated_duration_seconds=5,
                requires_approval=False
            )
        ]
        
        return ExecutionPlan(
            plan_id=f"{incident.incident_id}-PLAN",
            incident_id=incident.incident_id,
            actions=actions,
            confidence=self.create_confidence_score(
                score=0.50,
                justification="Minimal safe plan due to low diagnosis confidence",
                factors={"fallback": 1.0}
            ),
            total_estimated_duration=10,
            safety_checks=["No destructive actions", "Manual review required"]
        )
    
    def process_message(self, message):
        """Process incoming messages"""
        if message.message_type == MessageType.DIAGNOSIS_RESPONSE:
            # Extract incident and hypotheses
            incident = Incident.from_dict(message.payload["incident"])
            hypotheses = [
                Hypothesis(
                    hypothesis_id=h["hypothesis_id"],
                    description=h["description"],
                    probability=h["probability"],
                    evidence=h["evidence"],
                    suggested_actions=h["suggested_actions"],
                    confidence=ConfidenceScore(**h["confidence"])
                )
                for h in message.payload["hypotheses"]
            ]
            
            # Create execution plan
            plan = self.create_plan(incident, hypotheses)
            
            # Log the planning
            self.log_action("plan_created", {
                "incident_id": incident.incident_id,
                "plan_id": plan.plan_id,
                "actions_count": len(plan.actions),
                "confidence": plan.confidence.score
            })
            
            # Send plan to executor
            self.send_message(
                message_type=MessageType.PLAN_RESPONSE,
                recipient="ExecutorAgent",
                payload={
                    "incident": incident.to_dict(),
                    "plan": plan.to_dict()
                },
                correlation_id=message.correlation_id
            )
            
            self.logger.info(f"Plan sent to ExecutorAgent for {incident.incident_id}")
    
    def run(self):
        """Main agent loop"""
        self.logger.info("PlannerAgent ready and waiting for diagnosis...")
        
        while self.running:
            try:
                message = self.receive_message(timeout=2.0)
                
                if message:
                    self.process_message(message)
                    
            except Exception as e:
                self.logger.error(f"Error processing message: {e}", exc_info=True)
