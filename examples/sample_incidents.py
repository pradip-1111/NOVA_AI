"""
Sample Incidents for Testing
"""
from datetime import datetime
from models import Incident, IncidentStatus


# Sample incident scenarios for testing
SAMPLE_INCIDENTS = [
    {
        "incident_id": "INC-TEST-001",
        "timestamp": datetime.now(),
        "severity": "HIGH",
        "title": "High Memory Usage Detected",
        "description": "Memory usage exceeded 90% threshold",
        "signals": {
            "metrics": {
                "cpu_usage": 45.2,
                "memory_usage": 92.3,
                "error_rate": 0.8,
                "response_time_ms": 250,
                "active_connections": 180
            }
        },
        "status": IncidentStatus.DETECTED
    },
    {
        "incident_id": "INC-TEST-002",
        "timestamp": datetime.now(),
        "severity": "CRITICAL",
        "title": "Service Degradation",
        "description": "High error rate and slow response times",
        "signals": {
            "metrics": {
                "cpu_usage": 88.5,
                "memory_usage": 75.0,
                "error_rate": 8.5,
                "response_time_ms": 3500,
                "active_connections": 420
            }
        },
        "status": IncidentStatus.DETECTED
    },
    {
        "incident_id": "INC-TEST-003",
        "timestamp": datetime.now(),
        "severity": "MEDIUM",
        "title": "Connection Pool Near Limit",
        "description": "Active connections approaching maximum",
        "signals": {
            "metrics": {
                "cpu_usage": 35.0,
                "memory_usage": 60.0,
                "error_rate": 1.2,
                "response_time_ms": 450,
                "active_connections": 480
            }
        },
        "status": IncidentStatus.DETECTED
    }
]


def print_sample_incidents():
    """Print all sample incidents"""
    print("\n" + "="*80)
    print("SAMPLE INCIDENTS FOR TESTING")
    print("="*80 + "\n")
    
    for incident_data in SAMPLE_INCIDENTS:
        print(f"ID: {incident_data['incident_id']}")
        print(f"Severity: {incident_data['severity']}")
        print(f"Title: {incident_data['title']}")
        print(f"Description: {incident_data['description']}")
        print(f"Metrics: {incident_data['signals']['metrics']}")
        print("-" * 80)


if __name__ == "__main__":
    print_sample_incidents()
