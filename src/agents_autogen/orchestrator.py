"""
Core orchestrator for the Agentic-Healer system.

Implements the OBSERVER → ARCHITECT → SURGEON → CRITIC workflow
with iterative feedback loops and attempt tracking using async/await.
"""

import asyncio
import time
import re
from typing import List, Dict, Optional, Any
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import TextMessage
from autogen_core import CancellationToken

from .agents import AgentFactory
from .data_structures import AttemptState, HealingResult
from .config import MAX_ATTEMPTS


class HealingOrchestrator:
    """
    Coordinates the four-agent healing workflow with feedback-driven refinement.
    
    Manages:
    - Sequential agent invocation (OBSERVER → ARCHITECT → SURGEON → CRITIC)
    - Attempt tracking and constraint extraction
    - Feedback loop for iterative refinement
    - Final report generation
    """
    
    def __init__(self, max_attempts: int = MAX_ATTEMPTS, verbose: bool = True):
        """
        Initialize the orchestrator.
        
        Args:
            max_attempts: Maximum healing attempts before giving up
            verbose: Whether to print detailed progress logs
        """
        self.max_attempts = max_attempts
        self.verbose = verbose
        
        # Create agents
        self.agent_factory = AgentFactory()
        self.agents = self.agent_factory.create_agents()
        
        # State tracking
        self.attempt_history: List[AttemptState] = []
        self.total_tokens = 0
        self.total_cost = 0.0
        self.start_time = 0.0
    
    async def run_healing_cycle(
        self,
        logs: str,
        source_code: str,
        file_path: str = "unknown.py"
    ) -> HealingResult:
        """
        Execute the complete healing workflow asynchronously.
        
        Args:
            logs: Raw CI/CD error logs
            source_code: Current source code of the failing file
            file_path: Path to the file being healed (for context)
            
        Returns:
            HealingResult with success status and all attempt data
        """
        self.start_time = time.time()
        self.attempt_history = []
        self.total_tokens = 0  # Reset tokens
        self.total_cost = 0.0  # Reset cost
        self._log_header("STARTING HEALING CYCLE")
        self._log(f"Target: {file_path}")
        self._log(f"Max attempts: {self.max_attempts}")
        
        # Reset agents for fresh start
        self.agent_factory.reset_agents()
        
        for attempt_num in range(1, self.max_attempts + 1):
            self._log_header(f"ATTEMPT {attempt_num}/{self.max_attempts}")
            
            # Extract constraints from previous failures
            constraints = self._extract_constraints_from_history()
            
            # Execute single attempt
            attempt_state = await self._execute_single_attempt(
                logs=logs,
                source_code=source_code,
                file_path=file_path,
                attempt_number=attempt_num,
                constraints=constraints
            )
            
            # Store attempt
            self.attempt_history.append(attempt_state)
            
            # Check success
            if attempt_state.ci_outcome.get("passed", False) and \
               attempt_state.critic_verdict.get("approved", False):
                return self._create_success_result(attempt_state)
            
            self._log(f"❌ Attempt {attempt_num} failed. Extracting learnings...")
        
        # All attempts exhausted
        return self._create_failure_result()
    
    async def _execute_single_attempt(
        self,
        logs: str,
        source_code: str,
        file_path: str,
        attempt_number: int,
        constraints: List[str]
    ) -> AttemptState:
        """
        Execute a single healing attempt through all four agents.
        
        Args:
            logs: Error logs
            source_code: Current code
            file_path: File being modified
            attempt_number: Current attempt index
            constraints: Learned constraints from previous attempts
            
        Returns:
            Complete AttemptState with all agent outputs
        """
        # Step 1: OBSERVER analyzes logs
        self._log("│")
        self._log("├─ [1/4] OBSERVER analyzing logs...")
        observer_summary = await self._call_observer(logs, self.attempt_history)
        self._log(f"│   → {observer_summary[:80]}...")
        
        # Step 2: ARCHITECT plans repair
        self._log("│")
        self._log("├─ [2/4] ARCHITECT planning repair...")
        architect_output = await self._call_architect(
            observer_summary,
            self.attempt_history,
            constraints
        )
        self._log(f"│   → Hypothesis: {architect_output['hypothesis'][:60]}...")
        
        # Step 3: SURGEON generates patch
        self._log("│")
        self._log("├─ [3/4] SURGEON generating patch...")
        surgeon_patch = await self._call_surgeon(
            architect_output["plan"],
            source_code,
            constraints
        )
        self._log(f"│   → Patch size: {len(surgeon_patch)} chars")
        
        # Step 4: CRITIC evaluates
        self._log("│")
        self._log("└─ [4/4] CRITIC evaluating patch...")
        critic_verdict = await self._call_critic(
            original_error=observer_summary,
            proposed_patch=surgeon_patch,
            strategy=architect_output["plan"],
            previous_attempts=self.attempt_history
        )
        approval = "✓ APPROVED" if critic_verdict["approved"] else "✗ REJECTED"
        self._log(f"    → {approval}: {critic_verdict['reasoning'][:60]}...")
        
        # Simulate CI outcome (in real use, this would run tests)
        # For now, critic's verdict determines the outcome
        ci_outcome = {
            "passed": critic_verdict["approved"],
            "logs": "Tests would be run here",
            "duration": 0.0
        }
        
        return AttemptState(
            attempt_number=attempt_number,
            observer_summary=observer_summary,
            architect_hypothesis=architect_output["hypothesis"],
            architect_plan=architect_output["plan"],
            surgeon_patch=surgeon_patch,
            critic_verdict=critic_verdict,
            ci_outcome=ci_outcome,
            constraints=constraints,
            timestamp=time.time()
        )
    
    async def _call_observer(self, logs: str, previous_attempts: List[AttemptState]) -> str:
        """
        Invoke Observer agent to analyze logs.
        
        Args:
            logs: Raw error logs
            previous_attempts: History for context
            
        Returns:
            Structured error summary
        """
        context = self._build_context_for_observer(previous_attempts)
        
        prompt = f"""Analyze the following CI/CD failure logs and provide a structured summary.

{context}

LOGS:
{logs}

Provide your analysis in the structured format specified in your system message.
"""
        
        observer = self.agents["observer"]
        message = TextMessage(content=prompt, source="user")
        cancellation_token = CancellationToken()
        
        response = await observer.on_messages([message], cancellation_token)
        self._track_usage(response)
        return self._extract_chat_message_content(response.chat_message)
    
    async def _call_architect(
        self,
        observer_summary: str,
        previous_attempts: List[AttemptState],
        constraints: List[str]
    ) -> Dict[str, str]:
        """
        Invoke Architect agent for root cause analysis and planning.
        
        Args:
            observer_summary: Error analysis from Observer
            previous_attempts: Attempt history
            constraints: Learned constraints
            
        Returns:
            Dictionary with 'hypothesis' and 'plan' keys
        """
        context = self._build_context_for_architect(previous_attempts, constraints)
        
        prompt = f"""Perform root cause analysis and create a repair strategy.

{context}

OBSERVER'S ERROR SUMMARY:
{observer_summary}

Provide your analysis in the structured format specified in your system message.
"""
        
        architect = self.agents["architect"]
        message = TextMessage(content=prompt, source="user")
        cancellation_token = CancellationToken()
        
        response = await architect.on_messages([message], cancellation_token)
        self._track_usage(response)
        content = self._extract_chat_message_content(response.chat_message)
        
        # Parse hypothesis and plan
        hypothesis = self._extract_section(content, "HYPOTHESIS")
        plan = self._extract_section(content, "REPAIR_STRATEGY")
        
        return {
            "hypothesis": hypothesis,
            "plan": plan,
            "raw": content
        }
    
    async def _call_surgeon(
        self,
        architect_plan: str,
        source_code: str,
        constraints: List[str]
    ) -> str:
        """
        Invoke Surgeon agent to generate code patch.
        
        Args:
            architect_plan: Repair strategy from Architect
            source_code: Current source code
            constraints: Modification constraints
            
        Returns:
            Patched source code
        """
        constraints_text = "\n".join(f"- {c}" for c in constraints) if constraints else "None"
        
        prompt = f"""Generate a code patch following the repair strategy.

REPAIR STRATEGY:
{architect_plan}

CONSTRAINTS (DO NOT VIOLATE):
{constraints_text}

CURRENT SOURCE CODE:
```python
{source_code}
```

Provide the fixed code in the format specified in your system message.
"""
        
        surgeon = self.agents["surgeon"]
        message = TextMessage(content=prompt, source="user")
        cancellation_token = CancellationToken()
        
        response = await surgeon.on_messages([message], cancellation_token)
        self._track_usage(response)
        content = self._extract_chat_message_content(response.chat_message)
        
        # Extract patch between PATCH_START and PATCH_END
        patch = self._extract_patch(content)
        return patch if patch else content
    
    async def _call_critic(
        self,
        original_error: str,
        proposed_patch: str,
        strategy: str,
        previous_attempts: List[AttemptState]
    ) -> Dict[str, Any]:
        """
        Invoke Critic agent to evaluate patch quality.
        
        Args:
            original_error: Error from Observer
            proposed_patch: Patch from Surgeon
            strategy: Plan from Architect
            previous_attempts: History for deep analysis
            
        Returns:
            Dictionary with approval decision and reasoning
        """
        history_summary = self._build_history_for_critic(previous_attempts)
        
        prompt = f"""Evaluate the proposed code patch for correctness and safety.

ORIGINAL ERROR:
{original_error}

REPAIR STRATEGY:
{strategy}

PROPOSED PATCH:
```python
{proposed_patch}
```

{history_summary}

Provide your evaluation in the structured format specified in your system message.
"""
        
        critic = self.agents["critic"]
        message = TextMessage(content=prompt, source="user")
        cancellation_token = CancellationToken()
        
        response = await critic.on_messages([message], cancellation_token)
        self._track_usage(response)
        content = self._extract_chat_message_content(response.chat_message)
        
        # Parse verdict
        approved = "APPROVED: YES" in content.upper()
        reasoning = self._extract_section(content, "REASONING")
        suggestions = self._extract_list_section(content, "IMPROVEMENT_SUGGESTIONS")
        
        return {
            "approved": approved,
            "reasoning": reasoning,
            "suggestions": suggestions,
            "raw": content
        }
    
    def _extract_constraints_from_history(self) -> List[str]:
        """
        Extract learned constraints from failed attempts.
        
        Analyzes previous failures to generate specific constraints
        for the next attempt.
        
        Returns:
            List of constraint strings
        """
        if not self.attempt_history:
            return []
        
        constraints = []
        
        for attempt in self.attempt_history:
            # If patch was rejected, extract critic's suggestions
            if not attempt.critic_verdict.get("approved", False):
                suggestions = attempt.critic_verdict.get("suggestions", [])
                for suggestion in suggestions:
                    if suggestion and suggestion.lower() != "none":
                        constraints.append(f"Previous failure: {suggestion}")
            
            # Track failed hypotheses
            if not attempt.ci_outcome.get("passed", False):
                hypothesis_line = attempt.architect_hypothesis.split('\n')[0][:100]
                constraints.append(f"Failed hypothesis (attempt {attempt.attempt_number}): {hypothesis_line}")
        
        return constraints[-5:]  # Keep last 5 constraints to avoid context explosion
    
    def _build_context_for_observer(self, previous_attempts: List[AttemptState]) -> str:
        """Build context string for Observer from previous attempts."""
        if not previous_attempts:
            return "This is the first attempt."
        
        return f"PREVIOUS ATTEMPTS: {len(previous_attempts)} failed. Focus on identifying details missed before."
    
    def _build_context_for_architect(
        self,
        previous_attempts: List[AttemptState],
        constraints: List[str]
    ) -> str:
        """Build context string for Architect."""
        if not previous_attempts:
            return "This is the first attempt. No constraints."
        
        context_lines = [
            f"PREVIOUS ATTEMPTS: {len(previous_attempts)} failed.",
            "",
            "CONSTRAINTS (DO NOT REPEAT THESE MISTAKES):"
        ]
        
        for constraint in constraints:
            context_lines.append(f"  - {constraint}")
        
        return "\n".join(context_lines)
    
    def _build_history_for_critic(self, previous_attempts: List[AttemptState]) -> str:
        """Build history summary for Critic's deep analysis."""
        if not previous_attempts:
            return ""
        
        lines = ["", "PREVIOUS ATTEMPT HISTORY:"]
        for attempt in previous_attempts:
            status = "PASS" if attempt.ci_outcome.get("passed") else "FAIL"
            lines.append(f"  Attempt {attempt.attempt_number}: {status}")
            lines.append(f"    Hypothesis: {attempt.architect_hypothesis[:80]}...")
        
        return "\n".join(lines)
    
    def _create_success_result(self, final_attempt: AttemptState) -> HealingResult:
        """Create successful HealingResult."""
        duration = time.time() - self.start_time
        
        return HealingResult(
            success=True,
            total_attempts=len(self.attempt_history),
            final_patch=final_attempt.surgeon_patch,
            failure_summary="",
            attempt_history=self.attempt_history,
            recommendations=[],
            total_duration=duration,
            total_tokens=self.total_tokens,
            total_cost=self.total_cost
        )
    
    def _create_failure_result(self) -> HealingResult:
        """Create failed HealingResult with recommendations."""
        duration = time.time() - self.start_time
        
        # Generate recommendations from all attempts
        recommendations = self._generate_recommendations()
        
        # Create failure summary
        failure_lines = ["All healing attempts failed.", ""]
        for attempt in self.attempt_history:
            failure_lines.append(f"Attempt {attempt.attempt_number}:")
            failure_lines.append(f"  Hypothesis: {attempt.architect_hypothesis[:100]}...")
            failure_lines.append(f"  Outcome: {attempt.critic_verdict.get('reasoning', 'Unknown')[:100]}...")
        
        return HealingResult(
            success=False,
            total_attempts=len(self.attempt_history),
            final_patch=None,
            failure_summary="\n".join(failure_lines),
            attempt_history=self.attempt_history,
            recommendations=recommendations,
            total_duration=duration,
            total_tokens=self.total_tokens,
            total_cost=self.total_cost
        )
    
    def _generate_recommendations(self) -> List[str]:
        """Generate actionable recommendations for human engineer."""
        recommendations = [
            "Manual investigation required. Consider:",
            "1. Review all attempted hypotheses - the root cause may be more complex",
            "2. Check for non-deterministic behavior or environmental issues",
            "3. Verify test suite quality - tests may have false positives/negatives",
        ]
        
        # Add specific recommendations from critic
        for attempt in self.attempt_history:
            for suggestion in attempt.critic_verdict.get("suggestions", []):
                if suggestion and suggestion.lower() != "none":
                    recommendations.append(f"4. {suggestion}")
                    break
        
        return recommendations
    
    # Helper methods for parsing
    
    def _extract_chat_message_content(self, chat_message: Any) -> str:
        """Extract text content from AutoGen chat message."""
        if hasattr(chat_message, 'content'):
            return str(chat_message.content)
        elif isinstance(chat_message, str):
            return chat_message
        else:
            return str(chat_message)
    
    def _extract_section(self, text: str, section_name: str) -> str:
        """Extract a named section from structured output."""
        pattern = rf"{section_name}:\s*\n?(.*?)(?=\n\n[A-Z_]+:|$)"
        match = re.search(pattern, text, re.DOTALL | re.MULTILINE)
        if match:
            return match.group(1).strip()
        return f"(Could not parse {section_name})"
    
    def _extract_list_section(self, text: str, section_name: str) -> List[str]:
        """Extract a list from a section."""
        section = self._extract_section(text, section_name)
        lines = section.split('\n')
        items = []
        for line in lines:
            line = line.strip()
            if line.startswith('-') or line.startswith('•'):
                items.append(line[1:].strip())
            elif line and not line.startswith('('):
                items.append(line)
        return items
    
    def _extract_patch(self, text: str) -> Optional[str]:
        """Extract code between PATCH_START and PATCH_END markers."""
        match = re.search(r"PATCH_START\s*\n(.*?)\nPATCH_END", text, re.DOTALL)
        if match:
            return match.group(1).strip()
        return None
    
    def _log(self, message: str):
        """Log message if verbose mode enabled."""
        if self.verbose:
            print(message)

    def _track_usage(self, response: Any):
        """Extract token usage from agent response and update totals."""
        try:
            # AutoGen 0.10 response structure
            if hasattr(response, 'chat_message') and hasattr(response.chat_message, 'models_usage'):
                usage = response.chat_message.models_usage
                if usage:
                    tokens = getattr(usage, 'prompt_tokens', 0) + getattr(usage, 'completion_tokens', 0)
                    self.total_tokens += tokens
                    
                    # Simple cost estimation (approximate for gpt-4o-mini)
                    # Input: $0.15 / 1M tokens, Output: $0.60 / 1M tokens
                    input_cost = (getattr(usage, 'prompt_tokens', 0) / 1_000_000) * 0.15
                    output_cost = (getattr(usage, 'completion_tokens', 0) / 1_000_000) * 0.60
                    self.total_cost += (input_cost + output_cost)
        except Exception as e:
            if self.verbose:
                print(f"⚠️ Failed to track usage: {e}")
    
    def _log_header(self, title: str):
        """Log a formatted header."""
        if self.verbose:
            print()
            print("=" * 80)
            print(f"  {title}")
            print("=" * 80)
