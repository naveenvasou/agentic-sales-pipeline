"""
Template Selector Tool - Selects the best email framework based on research signals.
"""

from typing import List, Optional, Dict, Any
from langchain.tools.base import BaseTool
import logging
import json

logger = logging.getLogger(__name__)

class TemplateSelectorTool(BaseTool):
    """Tool for selecting the best email outreach template/framework"""
    
    name: str = "template_selector"
    description: str = (
        "Selects the most effective email framework (e.g., PAS, AIDA, Congratulations) based on research findings. "
        "Analyzes signals like funding, product launches, or pain points to pick the right strategy. "
        "Input: JSON string with 'research_signals' (dict) and 'company_name' (string). "
        "Returns: JSON with 'template_name', 'description', and 'structure_guide'."
    )
    
    def _run(self, *args, **kwargs) -> str:
        """Select the best template based on signals"""
        
        # Parse input - can come as args, kwargs, or JSON string
        research_signals = {}
        company_name = "Unknown Company"
        
        # Try to parse from args (single JSON string)
        if args and len(args) > 0:
            first_arg = args[0]
            if isinstance(first_arg, str) and first_arg.strip().startswith('{'):
                try:
                    data = json.loads(first_arg)
                    research_signals = data.get('research_signals', data.get('company_signals', {}))
                    company_name = data.get('company_name', company_name)
                except:
                    pass
            elif isinstance(first_arg, dict):
                research_signals = first_arg
                if len(args) > 1:
                    company_name = args[1]
        
        # Try kwargs
        if 'research_signals' in kwargs:
            research_signals = kwargs['research_signals']
            if isinstance(research_signals, str):
                try:
                    research_signals = json.loads(research_signals)
                except:
                    pass
        if 'company_name' in kwargs:
            company_name = kwargs['company_name']
        if 'company_signals' in kwargs and not research_signals:
            research_signals = kwargs['company_signals']
        
        logger.info(f"Template selector received: company={company_name}, signals={research_signals}")
        
        # Default to Problem-Agitate-Solve
        selected_template = "problem_agitate_solve"
        reasoning = "Defaulting to PAS framework for general value proposition."
        
        # Check for specific signals
        recent_funding = research_signals.get("recent_funding")
        recent_milestones = research_signals.get("recent_milestones", [])
        challenges = research_signals.get("challenges_mentioned", [])
        growth_indicators = research_signals.get("growth_indicators", [])
        
        # Logic for template selection
        if recent_funding and recent_funding != "N/A":
            selected_template = "congratulations_growth"
            reasoning = f"Company recently raised funding ({recent_funding}). Focus on growth and scaling."
            
        elif any("launch" in str(m).lower() for m in recent_milestones):
            selected_template = "product_launch_support"
            reasoning = "Company recently launched a product. Focus on support and amplification."
            
        elif challenges and len(challenges) > 0:
            selected_template = "problem_agitate_solve"
            reasoning = f"Identified specific challenges: {', '.join(challenges[:2])}. PAS is best to address these."
            
        elif growth_indicators and len(growth_indicators) > 0:
            selected_template = "scaling_infrastructure"
            reasoning = "Company showing growth signals. Focus on infrastructure and scaling solutions."
            
        # Define templates
        templates = {
            "problem_agitate_solve": {
                "name": "Problem-Agitate-Solve (PAS)",
                "description": "Focus on a specific pain point, agitate it, and offer your solution.",
                "structure": [
                    "Hook: Mention a specific challenge relevant to their industry/stage.",
                    "Problem: Describe the pain of that challenge (Agitate).",
                    "Solution: Briefly introduce your product as the fix.",
                    "CTA: Ask for a specific low-friction action."
                ]
            },
            "congratulations_growth": {
                "name": "Congratulations & Growth",
                "description": "Celebrate a recent win (funding/award) and pivot to how you help scale.",
                "structure": [
                    "Hook: Congratulate them on the specific news (funding/award).",
                    "Bridge: Connect their growth to a likely new need (hiring, scaling, efficiency).",
                    "Value: Explain how you solve that specific growing pain.",
                    "CTA: Ask if this is a priority right now."
                ]
            },
            "product_launch_support": {
                "name": "Product Launch Support",
                "description": "Acknowledge their new product and offer help to make it successful.",
                "structure": [
                    "Hook: Mention their new product launch specifically.",
                    "Relevance: Compliment the launch/feature.",
                    "Value: Show how you can help support/amplify/optimize this new initiative.",
                    "CTA: Soft ask to chat about the launch."
                ]
            },
            "scaling_infrastructure": {
                "name": "Scaling Infrastructure",
                "description": "For growing teams, focus on efficiency and process.",
                "structure": [
                    "Hook: Reference their growth signals (hiring, expansion).",
                    "Pain: Mention the chaos/inefficiency that usually comes with growth.",
                    "Solution: How you streamline operations/tech for scaling teams.",
                    "CTA: Ask about their current stack/process."
                ]
            }
        }
        
        template_details = templates.get(selected_template, templates["problem_agitate_solve"])
        
        return json.dumps({
            "template_name": template_details["name"],
            "reasoning": reasoning,
            "structure_guide": template_details["structure"],
            "description": template_details["description"]
        }, indent=2)
