"""
Message Queue for Agent Communication
"""
import threading
import queue
import logging
from typing import Dict, List, Callable, Optional
from datetime import datetime, timedelta
from collections import defaultdict

from models import AgentMessage, MessageType
from config import Config

logger = logging.getLogger(__name__)


class MessageQueue:
    """Thread-safe message queue with pub/sub pattern"""
    
    def __init__(self):
        self._queues: Dict[str, queue.Queue] = defaultdict(lambda: queue.Queue(maxsize=Config.MESSAGE_QUEUE_MAX_SIZE))
        self._subscribers: Dict[MessageType, List[str]] = defaultdict(list)
        self._message_history: List[AgentMessage] = []
        self._lock = threading.Lock()
        self._running = True
        
    def subscribe(self, agent_name: str, message_types: List[MessageType]):
        """Subscribe an agent to specific message types"""
        with self._lock:
            for msg_type in message_types:
                if agent_name not in self._subscribers[msg_type]:
                    self._subscribers[msg_type].append(agent_name)
                    logger.info(f"Agent '{agent_name}' subscribed to {msg_type.value}")
    
    def unsubscribe(self, agent_name: str, message_types: List[MessageType]):
        """Unsubscribe an agent from message types"""
        with self._lock:
            for msg_type in message_types:
                if agent_name in self._subscribers[msg_type]:
                    self._subscribers[msg_type].remove(agent_name)
                    logger.info(f"Agent '{agent_name}' unsubscribed from {msg_type.value}")
    
    def publish(self, message: AgentMessage):
        """Publish a message to all subscribers"""
        with self._lock:
            # Store in history
            self._message_history.append(message)
            
            # Route to specific recipient if specified
            if message.recipient and message.recipient != "broadcast":
                try:
                    self._queues[message.recipient].put(message, block=False)
                    logger.debug(f"Message {message.message_id} sent to {message.recipient}")
                except queue.Full:
                    logger.error(f"Queue full for {message.recipient}, dropping message {message.message_id}")
            else:
                # Broadcast to all subscribers of this message type
                subscribers = self._subscribers.get(message.message_type, [])
                for subscriber in subscribers:
                    if subscriber != message.sender:  # Don't send to self
                        try:
                            self._queues[subscriber].put(message, block=False)
                            logger.debug(f"Message {message.message_id} broadcast to {subscriber}")
                        except queue.Full:
                            logger.error(f"Queue full for {subscriber}, dropping message {message.message_id}")
    
    def receive(self, agent_name: str, timeout: Optional[float] = None) -> Optional[AgentMessage]:
        """Receive a message for a specific agent"""
        try:
            message = self._queues[agent_name].get(timeout=timeout)
            logger.debug(f"Agent '{agent_name}' received message {message.message_id}")
            return message
        except queue.Empty:
            return None
    
    def get_queue_size(self, agent_name: str) -> int:
        """Get the number of pending messages for an agent"""
        return self._queues[agent_name].qsize()
    
    def get_message_history(self, 
                           since: Optional[datetime] = None,
                           message_type: Optional[MessageType] = None,
                           limit: int = 100) -> List[AgentMessage]:
        """Retrieve message history with filters"""
        with self._lock:
            filtered = self._message_history
            
            if since:
                filtered = [msg for msg in filtered if msg.timestamp >= since]
            
            if message_type:
                filtered = [msg for msg in filtered if msg.message_type == message_type]
            
            return filtered[-limit:]
    
    def clear_old_messages(self, max_age_seconds: int = None):
        """Clear messages older than specified age"""
        if max_age_seconds is None:
            max_age_seconds = Config.MESSAGE_TTL_SECONDS
        
        cutoff_time = datetime.now() - timedelta(seconds=max_age_seconds)
        
        with self._lock:
            original_count = len(self._message_history)
            self._message_history = [
                msg for msg in self._message_history 
                if msg.timestamp >= cutoff_time
            ]
            removed_count = original_count - len(self._message_history)
            
            if removed_count > 0:
                logger.info(f"Cleared {removed_count} old messages from history")
    
    def get_stats(self) -> Dict[str, any]:
        """Get queue statistics"""
        with self._lock:
            return {
                "total_messages": len(self._message_history),
                "active_agents": len(self._queues),
                "subscribers": {
                    msg_type.value: len(subscribers)
                    for msg_type, subscribers in self._subscribers.items()
                },
                "queue_sizes": {
                    agent: q.qsize()
                    for agent, q in self._queues.items()
                }
            }
    
    def shutdown(self):
        """Shutdown the message queue"""
        self._running = False
        logger.info("Message queue shutdown")


# Global message queue instance
message_queue = MessageQueue()
