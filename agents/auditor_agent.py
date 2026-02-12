"""
Auditor Agent - Reviews actions and generates reports
"""
import json
import uuid
from typing import List, Dict, Any
from datetime import datetime

from agents.base_agent import BaseAgent
from models import (
    MessageType, Incident, ExecutionPlan, ExecutionResult, AuditReport, ConfidenceScore
)
from config import Config


class AuditorAgent(BaseAgent):
    """
    Reviews actions taken and produces post-incident reports
    """
    
    def __init__(self):
        super().__init__("AuditorAgent")
        
        # Subscribe to execution responses
        self.subscribe([MessageType.EXECUTE_RESPONSE])
        
        # Store completed audits
        self.audit_reports: List[AuditReport] = []
    
    def create_audit_report(self,
                           incident: Incident,
                           plan: ExecutionPlan,
                           results: List[ExecutionResult]) -> AuditReport:
        """
        Create comprehensive audit report
        """
        self.logger.info(f"Creating audit report for {incident.incident_id}")
        
        # Calculate resolution time
        if results:
            resolution_time = (results[-1].timestamp - incident.timestamp).total_seconds()
        else:
            resolution_time = 0
        
        # Determine success
        success = all(r.success for r in results) and len(results) > 0
        
        # Build prompt for Nova audit
        prompt = self._build_audit_prompt(incident, plan, results, resolution_time, success)
        
        # Invoke Nova for audit analysis
        nova_response = self.invoke_nova(
            prompt=prompt,
            system_prompt="You are an expert SRE auditor reviewing incident response actions for safety and effectiveness."
        )
        
        # Parse audit response
        audit_data = self._parse_audit_response(nova_response)
        
        # Create audit report
        report = AuditReport(
            report_id=f"{incident.incident_id}-AUDIT",
            incident_id=incident.incident_id,
            incident_summary=f"{incident.severity} incident: {incident.description}",
            diagnosis_summary=f"Plan confidence: {plan.confidence.score:.2f} - {plan.confidence.justification}",
            actions_taken=results,
            resolution_time_seconds=resolution_time,
            success=success,
            lessons_learned=audit_data["lessons_learned"],
            recommendations=audit_data["recommendations"],
            safety_score=audit_data["safety_score"]
        )
        
        self.audit_reports.append(report)
        self.logger.info(f"Audit report {report.report_id} created (safety score: {report.safety_score:.2f})")
        
        return report
    
    def _build_audit_prompt(self,
                           incident: Incident,
                           plan: ExecutionPlan,
                           results: List[ExecutionResult],
                           resolution_time: float,
                           success: bool) -> str:
        """Build prompt for Nova audit"""
        
        actions_summary = "\n".join([
            f"- {r.action_id}: {'SUCCESS' if r.success else 'FAILED'}"
            f"{' [SIMULATION]' if r.simulation_mode else ''}"
            for r in results
        ])
        
        prompt = f"""
Review this incident response and provide an audit assessment.

INCIDENT: {incident.incident_id}
Severity: {incident.severity}
Description: {incident.description}

ACTIONS TAKEN:
{actions_summary}

OUTCOME:
- Resolution Time: {resolution_time:.1f} seconds
- Overall Success: {success}
- Plan Confidence: {plan.confidence.score:.2f}

Provide:
1. Safety score (0-1) for the actions taken
2. Key lessons learned
3. Recommendations for improvement
"""
        return prompt
    
    def _parse_audit_response(self, nova_response: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Nova audit response"""
        try:
            audit_data = json.loads(nova_response["response"])
            return {
                "safety_score": audit_data.get("safety_score", 0.85),
                "lessons_learned": audit_data.get("lessons_learned", []),
                "recommendations": audit_data.get("recommendations", [])
            }
        except Exception as e:
            self.logger.error(f"Failed to parse audit response: {e}")
            return {
                "safety_score": 0.75,
                "lessons_learned": ["Audit analysis incomplete"],
                "recommendations": ["Review incident response process"]
            }
    
    def save_report(self, report: AuditReport):
        """Save audit report to file"""
        try:
            filename = f"logs/audit_report_{report.incident_id}.txt"
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(report.to_human_readable())
            
            self.logger.info(f"Audit report saved to {filename}")
        except Exception as e:
            self.logger.error(f"Failed to save audit report: {e}")
    
    def process_message(self, message):
        """Process incoming messages"""
        if message.message_type == MessageType.EXECUTE_RESPONSE:
            # Extract data
            incident = Incident.from_dict(message.payload["incident"])
            plan_data = message.payload["plan"]
            
            plan = ExecutionPlan(
                plan_id=plan_data["plan_id"],
                incident_id=plan_data["incident_id"],
                actions=[],  # Not needed for audit
                confidence=ConfidenceScore(**plan_data["confidence"]),
                total_estimated_duration=plan_data["total_estimated_duration"],
                safety_checks=plan_data["safety_checks"]
            )
            
            results = [
                ExecutionResult(
                    action_id=r["action_id"],
                    success=r["success"],
                    timestamp=datetime.fromisoformat(r["timestamp"]),
                    evidence=r["evidence"],
                    error_message=r.get("error_message"),
                    simulation_mode=r.get("simulation_mode", False)
                )
                for r in message.payload["results"]
            ]
            
            # Create audit report
            report = self.create_audit_report(incident, plan, results)
            
            # Save report
            self.save_report(report)
            
            # Log the audit
            self.log_action("audit_completed", {
                "incident_id": incident.incident_id,
                "report_id": report.report_id,
                "safety_score": report.safety_score,
                "success": report.success
            })
            
            # Print report to console
            print("\n" + "="*80)
            print(report.to_human_readable())
            print("="*80 + "\n")
            
            self.logger.info(f"Audit completed for {incident.incident_id}")
    
    def run(self):
        """Main agent loop"""
        self.logger.info("AuditorAgent ready and waiting for execution results...")
        
        while self.running:
            try:
                message = self.receive_message(timeout=2.0)
                
                if message:
                    self.process_message(message)
                    
            except Exception as e:
                self.logger.error(f"Error processing message: {e}", exc_info=True)
    
    def get_reports(self, limit: int = 10) -> List[AuditReport]:
        """Get recent audit reports"""
        return self.audit_reports[-limit:]
