"""
Monitor Agent - Detects incidents from logs, metrics, and alerts
"""
import time
import uuid
from typing import Dict, Any, List
from datetime import datetime
import random

from agents.base_agent import BaseAgent
from models import (
    MessageType, Incident, IncidentStatus, ConfidenceScore
)
from config import Config


class MonitorAgent(BaseAgent):
    """
    Monitors operational signals and detects anomalies
    """
    
    def __init__(self):
        super().__init__("MonitorAgent")
        self.baseline_metrics: Dict[str, float] = {}
        self.incident_count = 0
        
        # Subscribe to relevant message types (none for monitor - it initiates)
        self.subscribe([])
    
    def collect_metrics(self) -> Dict[str, Any]:
        """
        Collect current system metrics
        In production, this would query CloudWatch, Prometheus, etc.
        """
        # Simulate metrics with occasional anomalies
        anomaly_chance = 0.5  # 50% chance of anomaly (increased for demo)
        
        metrics = {
            "cpu_usage": random.uniform(20, 40) if random.random() > anomaly_chance else random.uniform(85, 95),
            "memory_usage": random.uniform(50, 60) if random.random() > anomaly_chance else random.uniform(90, 98),
            "error_rate": random.uniform(0.1, 0.5) if random.random() > anomaly_chance else random.uniform(5, 15),
            "response_time_ms": random.uniform(100, 200) if random.random() > anomaly_chance else random.uniform(2000, 5000),
            "active_connections": random.randint(100, 200) if random.random() > anomaly_chance else random.randint(450, 500),
            "timestamp": datetime.now().isoformat()
        }
        
        return metrics
    
    def detect_anomaly(self, metrics: Dict[str, Any]) -> tuple[bool, str, str]:
        """
        Detect if metrics indicate an anomaly
        Returns: (is_anomaly, severity, description)
        """
        anomalies = []
        severity = "INFO"
        
        # Check CPU
        if metrics["cpu_usage"] > 80:
            anomalies.append(f"High CPU usage: {metrics['cpu_usage']:.1f}%")
            severity = "HIGH" if metrics["cpu_usage"] > 90 else "MEDIUM"
        
        # Check Memory
        if metrics["memory_usage"] > 85:
            anomalies.append(f"High memory usage: {metrics['memory_usage']:.1f}%")
            severity = "CRITICAL" if metrics["memory_usage"] > 95 else "HIGH"
        
        # Check Error Rate
        if metrics["error_rate"] > 2.0:
            anomalies.append(f"Elevated error rate: {metrics['error_rate']:.2f}%")
            severity = "HIGH"
        
        # Check Response Time
        if metrics["response_time_ms"] > 1000:
            anomalies.append(f"Slow response time: {metrics['response_time_ms']:.0f}ms")
            if severity not in ["CRITICAL", "HIGH"]:
                severity = "MEDIUM"
        
        # Check Connections
        if metrics["active_connections"] > 400:
            anomalies.append(f"Connection pool near limit: {metrics['active_connections']}")
            if severity == "INFO":
                severity = "MEDIUM"
        
        if anomalies:
            description = "; ".join(anomalies)
            return True, severity, description
        
        return False, "INFO", "All metrics normal"
    
    def create_incident(self, 
                       severity: str, 
                       description: str,
                       metrics: Dict[str, Any]) -> Incident:
        """Create an incident object"""
        self.incident_count += 1
        incident_id = f"INC-{datetime.now().strftime('%Y%m%d')}-{self.incident_count:04d}"
        
        incident = Incident(
            incident_id=incident_id,
            timestamp=datetime.now(),
            severity=severity,
            title=f"{severity} severity incident detected",
            description=description,
            signals={
                "metrics": metrics,
                "detection_method": "threshold_based",
                "confidence": 0.85
            },
            status=IncidentStatus.DETECTED
        )
        
        self.logger.warning(f"🚨 INCIDENT DETECTED: {incident_id} - {description}")
        return incident
    
    def process_message(self, message):
        """Monitor agent doesn't process incoming messages"""
        pass
    
    def run(self):
        """Main monitoring loop"""
        self.logger.info("Starting monitoring loop...")
        
        while self.running:
            try:
                # Collect metrics
                metrics = self.collect_metrics()
                
                # Detect anomalies
                is_anomaly, severity, description = self.detect_anomaly(metrics)
                
                if is_anomaly:
                    # Create incident
                    incident = self.create_incident(severity, description, metrics)
                    
                    # Log the action
                    self.log_action("incident_detected", {
                        "incident_id": incident.incident_id,
                        "severity": severity,
                        "description": description
                    })
                    
                    # Send incident to diagnosis agent
                    self.send_message(
                        message_type=MessageType.INCIDENT_DETECTED,
                        recipient="DiagnosisAgent",
                        payload=incident.to_dict()
                    )
                    
                    self.logger.info(f"Incident {incident.incident_id} sent to DiagnosisAgent")
                
                # Sleep before next check
                time.sleep(Config.MONITOR_INTERVAL_SECONDS)
                
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}", exc_info=True)
                time.sleep(5)  # Brief pause before retry
