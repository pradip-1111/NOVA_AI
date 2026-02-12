"""
Base Agent Class
"""
import logging
import uuid
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
from datetime import datetime

from models import AgentMessage, MessageType, ConfidenceScore
from message_queue import message_queue
from nova_client import nova_client
from config import Config

# Configure logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format=Config.LOG_FORMAT
)


class BaseAgent(ABC):
    """Abstract base class for all agents"""
    
    def __init__(self, name: str):
        self.name = name
        self.logger = logging.getLogger(f"Agent.{name}")
        self.running = False
        self.message_subscriptions: List[MessageType] = []
        self.logger.info(f"Initialized agent: {name}")
    
    def subscribe(self, message_types: List[MessageType]):
        """Subscribe to message types"""
        self.message_subscriptions.extend(message_types)
        message_queue.subscribe(self.name, message_types)
        self.logger.info(f"Subscribed to {len(message_types)} message types")
    
    def send_message(self, 
                    message_type: MessageType,
                    recipient: str,
                    payload: Dict[str, Any],
                    correlation_id: Optional[str] = None):
        """Send a message to another agent"""
        message = AgentMessage(
            message_id=str(uuid.uuid4()),
            message_type=message_type,
            sender=self.name,
            recipient=recipient,
            payload=payload,
            correlation_id=correlation_id
        )
        
        message_queue.publish(message)
        self.logger.debug(f"Sent {message_type.value} to {recipient}")
    
    def receive_message(self, timeout: Optional[float] = 1.0) -> Optional[AgentMessage]:
        """Receive a message from the queue"""
        return message_queue.receive(self.name, timeout=timeout)
    
    def invoke_nova(self, 
                   prompt: str, 
                   system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Invoke Amazon Nova 2 Lite for reasoning"""
        self.logger.debug(f"Invoking Nova with prompt length: {len(prompt)}")
        
        try:
            response = nova_client.invoke(
                prompt=prompt,
                system_prompt=system_prompt
            )
            self.logger.debug(f"Nova response received with confidence: {response.get('confidence', 'N/A')}")
            return response
        except Exception as e:
            self.logger.error(f"Nova invocation failed: {e}")
            raise
    
    def create_confidence_score(self, 
                               score: float,
                               justification: str,
                               factors: Optional[Dict[str, float]] = None) -> ConfidenceScore:
        """Create a confidence score with justification"""
        return ConfidenceScore(
            score=score,
            justification=justification,
            factors=factors or {}
        )
    
    def log_action(self, action: str, details: Dict[str, Any]):
        """Log an action to the audit trail"""
        audit_entry = {
            "timestamp": datetime.now().isoformat(),
            "agent": self.name,
            "action": action,
            "details": details
        }
        
        # In production, this would write to a persistent audit log
        self.logger.info(f"AUDIT: {action} - {details}")
        
        # Also write to file
        try:
            with open(Config.AUDIT_LOG_PATH, 'a') as f:
                import json
                f.write(json.dumps(audit_entry) + '\n')
        except Exception as e:
            self.logger.error(f"Failed to write audit log: {e}")
    
    @abstractmethod
    def process_message(self, message: AgentMessage):
        """Process a received message - must be implemented by subclasses"""
        pass
    
    @abstractmethod
    def run(self):
        """Main agent loop - must be implemented by subclasses"""
        pass
    
    def start(self):
        """Start the agent"""
        self.running = True
        self.logger.info(f"Agent {self.name} started")
        self.run()
    
    def stop(self):
        """Stop the agent"""
        self.running = False
        self.logger.info(f"Agent {self.name} stopped")
