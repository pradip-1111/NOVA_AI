"""
Configuration for Multi-Agent Incident Response System
"""
import os
from typing import Dict, Any

class Config:
    """System-wide configuration"""
    
    # AWS Configuration
    AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
    AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID", "")
    AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "")
    
    # Amazon Nova 2 Lite Configuration
    NOVA_MODEL_ID = "amazon.nova-lite-v1:0"
    NOVA_MAX_TOKENS = 2048
    NOVA_TEMPERATURE = 0.7
    
    # Safety Thresholds
    MIN_CONFIDENCE_FOR_EXECUTION = 0.7
    MIN_CONFIDENCE_FOR_AUTO_APPROVAL = 0.9
    SIMULATION_MODE_ENABLED = True
    
    # Agent Configuration
    MONITOR_INTERVAL_SECONDS = 30
    ANOMALY_THRESHOLD_STDDEV = 2.5
    MAX_DIAGNOSIS_HYPOTHESES = 3
    MAX_ROLLBACK_STEPS = 5
    
    # Incident Severity Levels
    SEVERITY_LEVELS = {
        "CRITICAL": 5,
        "HIGH": 4,
        "MEDIUM": 3,
        "LOW": 2,
        "INFO": 1
    }
    
    # Action Types
    ALLOWED_ACTIONS = [
        "restart_service",
        "scale_resources",
        "run_script",
        "create_ticket",
        "notify_team",
        "rollback_deployment",
        "clear_cache",
        "restart_container"
    ]
    
    # Logging Configuration
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    AUDIT_LOG_PATH = "logs/audit.log"
    
    # Message Queue Configuration
    MESSAGE_QUEUE_MAX_SIZE = 1000
    MESSAGE_TTL_SECONDS = 3600
    
    # Dashboard Configuration
    DASHBOARD_REFRESH_RATE = 2  # seconds
    MAX_INCIDENTS_DISPLAY = 10
    
    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        return {
            key: value for key, value in cls.__dict__.items()
            if not key.startswith('_') and not callable(value)
        }
    
    @classmethod
    def validate(cls) -> bool:
        """Validate configuration"""
        if cls.MIN_CONFIDENCE_FOR_EXECUTION < 0 or cls.MIN_CONFIDENCE_FOR_EXECUTION > 1:
            raise ValueError("MIN_CONFIDENCE_FOR_EXECUTION must be between 0 and 1")
        
        if cls.MIN_CONFIDENCE_FOR_AUTO_APPROVAL < cls.MIN_CONFIDENCE_FOR_EXECUTION:
            raise ValueError("MIN_CONFIDENCE_FOR_AUTO_APPROVAL must be >= MIN_CONFIDENCE_FOR_EXECUTION")
        
        return True


# Validate configuration on import
Config.validate()
