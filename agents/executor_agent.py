"""
Executor Agent - Executes actions safely
"""
import time
from typing import List, Dict, Any
from datetime import datetime

from agents.base_agent import BaseAgent
from models import (
    MessageType, Incident, ExecutionPlan, Action, ExecutionResult, ConfidenceScore
)
from config import Config
from tools.executors import ActionExecutor


class ExecutorAgent(BaseAgent):
    """
    Executes actions with safety constraints
    """
    
    def __init__(self):
        super().__init__("ExecutorAgent")
        
        # Subscribe to plan responses
        self.subscribe([MessageType.PLAN_RESPONSE])
        
        # Initialize action executor
        self.executor = ActionExecutor()
    
    def execute_plan(self, 
                    incident: Incident,
                    plan: ExecutionPlan) -> List[ExecutionResult]:
        """
        Execute the plan with safety checks
        """
        self.logger.info(f"Executing plan {plan.plan_id} for {incident.incident_id}")
        
        results = []
        
        # Check if plan confidence is sufficient
        simulation_mode = plan.confidence.score < Config.MIN_CONFIDENCE_FOR_EXECUTION
        
        if simulation_mode:
            self.logger.warning(
                f"Plan confidence {plan.confidence.score:.2f} < {Config.MIN_CONFIDENCE_FOR_EXECUTION}, "
                "running in SIMULATION mode"
            )
        
        # Execute each action
        for action in plan.actions:
            result = self._execute_action(action, simulation_mode)
            results.append(result)
            
            # Stop if action failed and not in simulation
            if not result.success and not simulation_mode:
                self.logger.error(f"Action {action.action_id} failed, stopping execution")
                break
        
        return results
    
    def _execute_action(self, action: Action, simulation_mode: bool) -> ExecutionResult:
        """Execute a single action"""
        self.logger.info(f"Executing action: {action.action_id} - {action.action_type}")
        
        # Log the execution attempt
        self.log_action("action_execution", {
            "action_id": action.action_id,
            "action_type": action.action_type,
            "simulation_mode": simulation_mode,
            "risk_level": action.risk_level
        })
        
        try:
            # Execute using the action executor
            success, evidence, error = self.executor.execute(
                action_type=action.action_type,
                parameters=action.parameters,
                simulation_mode=simulation_mode
            )
            
            result = ExecutionResult(
                action_id=action.action_id,
                success=success,
                timestamp=datetime.now(),
                evidence=evidence,
                error_message=error,
                simulation_mode=simulation_mode
            )
            
            if success:
                self.logger.info(f"✓ Action {action.action_id} completed successfully")
            else:
                self.logger.error(f"✗ Action {action.action_id} failed: {error}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Exception executing action {action.action_id}: {e}", exc_info=True)
            
            return ExecutionResult(
                action_id=action.action_id,
                success=False,
                timestamp=datetime.now(),
                evidence={},
                error_message=str(e),
                simulation_mode=simulation_mode
            )
    
    def process_message(self, message):
        """Process incoming messages"""
        if message.message_type == MessageType.PLAN_RESPONSE:
            # Extract incident and plan
            incident = Incident.from_dict(message.payload["incident"])
            plan_data = message.payload["plan"]
            
            # Reconstruct plan
            plan = ExecutionPlan(
                plan_id=plan_data["plan_id"],
                incident_id=plan_data["incident_id"],
                actions=[
                    Action(
                        action_id=a["action_id"],
                        action_type=a["action_type"],
                        parameters=a["parameters"],
                        description=a["description"],
                        risk_level=a["risk_level"],
                        rollback_steps=a["rollback_steps"],
                        estimated_duration_seconds=a["estimated_duration_seconds"],
                        requires_approval=a.get("requires_approval", False)
                    )
                    for a in plan_data["actions"]
                ],
                confidence=ConfidenceScore(**plan_data["confidence"]),
                total_estimated_duration=plan_data["total_estimated_duration"],
                safety_checks=plan_data["safety_checks"]
            )
            
            # Execute the plan
            results = self.execute_plan(incident, plan)
            
            # Log execution summary
            success_count = sum(1 for r in results if r.success)
            self.log_action("plan_execution_completed", {
                "incident_id": incident.incident_id,
                "plan_id": plan.plan_id,
                "total_actions": len(results),
                "successful_actions": success_count,
                "simulation_mode": any(r.simulation_mode for r in results)
            })
            
            # Send results to auditor
            self.send_message(
                message_type=MessageType.EXECUTE_RESPONSE,
                recipient="AuditorAgent",
                payload={
                    "incident": incident.to_dict(),
                    "plan": plan.to_dict(),
                    "results": [r.to_dict() for r in results]
                },
                correlation_id=message.correlation_id
            )
            
            self.logger.info(f"Execution results sent to AuditorAgent for {incident.incident_id}")
    
    def run(self):
        """Main agent loop"""
        self.logger.info("ExecutorAgent ready and waiting for plans...")
        
        while self.running:
            try:
                message = self.receive_message(timeout=2.0)
                
                if message:
                    self.process_message(message)
                    
            except Exception as e:
                self.logger.error(f"Error processing message: {e}", exc_info=True)
