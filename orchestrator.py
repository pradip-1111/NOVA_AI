"""
Orchestrator - Coordinates all agents
"""
import threading
import logging
import time
from typing import List

from agents.monitor_agent import MonitorAgent
from agents.diagnosis_agent import DiagnosisAgent
from agents.planner_agent import PlannerAgent
from agents.executor_agent import ExecutorAgent
from agents.auditor_agent import AuditorAgent
from message_queue import message_queue

logger = logging.getLogger(__name__)


class Orchestrator:
    """
    Coordinates the multi-agent system
    """
    
    def __init__(self):
        self.logger = logging.getLogger("Orchestrator")
        
        # Initialize all agents
        self.monitor = MonitorAgent()
        self.diagnosis = DiagnosisAgent()
        self.planner = PlannerAgent()
        self.executor = ExecutorAgent()
        self.auditor = AuditorAgent()
        
        # Agent threads
        self.agent_threads: List[threading.Thread] = []
        self.running = False
        
        self.logger.info("Orchestrator initialized with 5 agents")
    
    def start(self):
        """Start all agents"""
        self.logger.info("Starting multi-agent system...")
        self.running = True
        
        # Create and start threads for each agent
        agents = [
            self.monitor,
            self.diagnosis,
            self.planner,
            self.executor,
            self.auditor
        ]
        
        for agent in agents:
            thread = threading.Thread(
                target=agent.start,
                name=f"Thread-{agent.name}",
                daemon=True
            )
            thread.start()
            self.agent_threads.append(thread)
            self.logger.info(f"Started {agent.name}")
        
        self.logger.info("✓ All agents started successfully")
        print("\n" + "="*80)
        print("🤖 MULTI-AGENT INCIDENT RESPONSE SYSTEM - ONLINE")
        print("="*80)
        print("\nActive Agents:")
        print("  • MonitorAgent    - Detecting anomalies")
        print("  • DiagnosisAgent  - Analyzing root causes")
        print("  • PlannerAgent    - Creating action plans")
        print("  • ExecutorAgent   - Executing actions")
        print("  • AuditorAgent    - Generating reports")
        print("\nSystem is now monitoring for incidents...")
        print("="*80 + "\n")
    
    def stop(self):
        """Stop all agents"""
        self.logger.info("Stopping multi-agent system...")
        self.running = False
        
        # Stop all agents
        for agent in [self.monitor, self.diagnosis, self.planner, self.executor, self.auditor]:
            agent.stop()
        
        # Shutdown message queue
        message_queue.shutdown()
        
        # Wait for threads to finish
        for thread in self.agent_threads:
            thread.join(timeout=5)
        
        self.logger.info("✓ All agents stopped")
        print("\n" + "="*80)
        print("🛑 SYSTEM SHUTDOWN COMPLETE")
        print("="*80 + "\n")
    
    def get_status(self) -> dict:
        """Get system status"""
        return {
            "running": self.running,
            "agents": {
                "monitor": self.monitor.running,
                "diagnosis": self.diagnosis.running,
                "planner": self.planner.running,
                "executor": self.executor.running,
                "auditor": self.auditor.running
            },
            "message_queue": message_queue.get_stats(),
            "audit_reports": len(self.auditor.audit_reports)
        }
    
    def run_forever(self):
        """Run the system indefinitely"""
        self.start()
        
        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("Received shutdown signal")
        finally:
            self.stop()
