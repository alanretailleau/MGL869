"""
Data structures for tracking healing attempts and results.

Provides structured data classes for type safety and clear interfaces
between orchestrator components.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
import time


@dataclass
class AttemptState:
    """
    Captures the complete state of a single healing attempt.
    
    Tracks agent outputs, test results, and learned constraints
    for feedback loop refinement.
    """
    attempt_number: int
    observer_summary: str
    architect_hypothesis: str
    architect_plan: str
    surgeon_patch: str
    critic_verdict: Dict[str, Any]  # {approved: bool, reasoning: str, suggestions: List[str]}
    ci_outcome: Dict[str, Any]  # {passed: bool, logs: str, duration: float}
    constraints: List[str] = field(default_factory=list)
    timestamp: float = field(default_factory=time.time)
    
    def __str__(self) -> str:
        """Concise string representation for logging."""
        status = "✅ PASS" if self.ci_outcome.get("passed", False) else "❌ FAIL"
        approved = "✓ Approved" if self.critic_verdict.get("approved", False) else "✗ Rejected"
        return f"Attempt #{self.attempt_number} | {status} | {approved}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "attempt_number": self.attempt_number,
            "observer_summary": self.observer_summary,
            "architect_hypothesis": self.architect_hypothesis,
            "architect_plan": self.architect_plan,
            "surgeon_patch": self.surgeon_patch,
            "critic_verdict": self.critic_verdict,
            "ci_outcome": self.ci_outcome,
            "constraints": self.constraints,
            "timestamp": self.timestamp,
        }


@dataclass
class HealingResult:
    """
    Final result of a complete healing cycle (all attempts).
    
    Contains success status, all attempt history, and recommendations
    for human engineers if healing failed.
    """
    success: bool
    total_attempts: int
    final_patch: Optional[str]
    failure_summary: str
    attempt_history: List[AttemptState] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    total_duration: float = 0.0
    total_tokens: int = 0
    total_cost: float = 0.0
    
    def __str__(self) -> str:
        """Human-readable summary."""
        if self.success:
            return f"✅ Healing SUCCESSFUL after {self.total_attempts} attempt(s) ({self.total_duration:.2f}s)"
        else:
            return f"❌ Healing FAILED after {self.total_attempts} attempt(s) ({self.total_duration:.2f}s)"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "success": self.success,
            "total_attempts": self.total_attempts,
            "final_patch": self.final_patch,
            "failure_summary": self.failure_summary,
            "attempt_history": [attempt.to_dict() for attempt in self.attempt_history],
            "recommendations": self.recommendations,
            "total_duration": self.total_duration,
            "total_tokens": self.total_tokens,
            "total_cost": self.total_cost,
        }
    
    def get_summary_report(self) -> str:
        """
        Generate a detailed human-readable report.
        
        Returns:
            Formatted multi-line report string
        """
        lines = []
        lines.append("=" * 80)
        lines.append("AGENTIC-HEALER FINAL REPORT")
        lines.append("=" * 80)
        lines.append("")
        
        # Overall status
        if self.success:
            lines.append("✅ STATUS: HEALING SUCCESSFUL")
        else:
            lines.append("❌ STATUS: HEALING FAILED")
        lines.append(f"Total Attempts: {self.total_attempts}")
        lines.append(f"Total Duration: {self.total_duration:.2f}s")
        lines.append(f"Total Tokens: {self.total_tokens:,}")
        lines.append(f"Total Cost: ${self.total_cost:.4f}")
        lines.append("")
        
        # Attempt log
        lines.append("ATTEMPT LOG (Compact):")
        lines.append("-" * 80)
        for attempt in self.attempt_history:
            lines.append(f"  {attempt}")
            # Show main hypothesis
            hypothesis_line = attempt.architect_hypothesis.split('\n')[0][:60]
            lines.append(f"    Hypothesis: {hypothesis_line}...")
            if not attempt.ci_outcome.get("passed", False):
                reason = attempt.critic_verdict.get("reasoning", "N/A")[:60]
                lines.append(f"    Failure: {reason}...")
        lines.append("")
        
        # Final result
        if self.success:
            lines.append("FINAL PATCH:")
            lines.append("-" * 80)
            lines.append(self.final_patch or "N/A")
        else:
            lines.append("FAILURE SUMMARY:")
            lines.append("-" * 80)
            lines.append(self.failure_summary)
            lines.append("")
            lines.append("RECOMMENDATIONS FOR HUMAN ENGINEER:")
            for i, rec in enumerate(self.recommendations, 1):
                lines.append(f"  {i}. {rec}")
        
        lines.append("=" * 80)
        return "\n".join(lines)


@dataclass
class AgentResponse:
    """
    Standardized response format from AutoGen agents.
    
    Used for consistent parsing and error handling.
    """
    success: bool
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    
    @staticmethod
    def from_autogen_message(message) -> "AgentResponse":
        """
        Parse an AutoGen chat message into AgentResponse.
        
        Args:
            message: AutoGen ChatResult or message dict
            
        Returns:
            Parsed AgentResponse
        """
        if hasattr(message, "chat_history"):
            # ChatResult object
            last_message = message.chat_history[-1] if message.chat_history else {}
            content = last_message.get("content", "")
            return AgentResponse(success=True, content=content)
        elif isinstance(message, dict):
            content = message.get("content", "")
            return AgentResponse(success=True, content=content)
        else:
            return AgentResponse(
                success=False,
                content="",
                error=f"Unexpected message type: {type(message)}"
            )
