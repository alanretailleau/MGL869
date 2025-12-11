"""
AutoGen agent instances for the Agentic-Healer system.

Defines the four specialized ConversableAgent instances:
- Observer: Log analysis and error extraction
- Architect: Root cause analysis and repair planning
- Surgeon: Code patch generation
- Critic: Patch validation and quality assessment
"""

from autogen_agentchat.agents import AssistantAgent
from typing import Dict
from .config import get_agent_configs


class AgentFactory:
    """
    Factory for creating and managing AutoGen ConversableAgent instances.
    
    Ensures agents are properly configured with system messages and LLM settings.
    """
    
    def __init__(self):
        """Initialize the agent factory."""
        self.configs = get_agent_configs()
        self._agents: Dict[str, ConversableAgent] = {}
    
    def create_agents(self) -> Dict[str, AssistantAgent]:
        """
        Create all four agents with their specialized configurations.
        
        Returns:
            Dictionary mapping agent names to AssistantAgent instances
        """
        if self._agents:
            return self._agents
        
        for agent_key, config in self.configs.items():
            self._agents[agent_key] = AssistantAgent(**config)
        
        return self._agents
    
    def get_observer(self) -> AssistantAgent:
        """Get the Observer agent."""
        if not self._agents:
            self.create_agents()
        return self._agents["observer"]
    
    def get_architect(self) -> AssistantAgent:
        """Get the Architect agent."""
        if not self._agents:
            self.create_agents()
        return self._agents["architect"]
    
    def get_surgeon(self) -> AssistantAgent:
        """Get the Surgeon agent."""
        if not self._agents:
            self.create_agents()
        return self._agents["surgeon"]
    
    def get_critic(self) -> AssistantAgent:
        """Get the Critic agent."""
        if not self._agents:
            self.create_agents()
        return self._agents["critic"]
    
    def reset_agents(self):
        """
        Reset all agents to fresh state.
        
        Note: AutoGen 0.10 agents don't have explicit reset.
        Creating new agents for each cycle if needed.
        """
        # AutoGen 0.10 AssistantAgent doesn't have a reset() method
        # Agents are stateless in the new API, so no reset needed
        pass


def create_healing_agents() -> Dict[str, AssistantAgent]:
    """
    Convenience function to create all healing agents.
    
    Returns:
        Dictionary with keys: observer, architect, surgeon, critic
    """
    factory = AgentFactory()
    return factory.create_agents()
