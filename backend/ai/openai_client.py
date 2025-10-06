"""
OpenAI client for AI-powered analysis and ranking
"""

import os
import json
from typing import Dict, List, Optional, Any
from openai import OpenAI

class OpenAIClient:
    """Wrapper for OpenAI API operations"""
    
    def __init__(self):
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OPENAI_API_KEY must be set")
        
        self.client = OpenAI(api_key=api_key)
        self.default_model = "gpt-4-turbo-preview"  # or "gpt-4" or "gpt-3.5-turbo"
    
    def _make_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
        max_tokens: int = 1500,
        response_format: Optional[str] = None
    ) -> str:
        """Make a completion request to OpenAI"""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        kwargs = {
            "model": self.default_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        # Add JSON mode if requested (GPT-4 Turbo feature)
        if response_format == "json":
            kwargs["response_format"] = {"type": "json_object"}
        
        try:
            response = self.client.chat.completions.create(**kwargs)
            return response.choices[0].message.content
        except Exception as e:
            print(f"OpenAI API error: {e}")
            raise
    
    # ==================== MONTHLY PICKER ====================
    
    def rank_monthly_picks(
        self,
        candidates: List[Dict],
        market_context: Dict,
        recipe_prompts: Dict
    ) -> List[Dict]:
        """
        Use AI to select and rank Top 3 picks from candidates
        
        Args:
            candidates: List of candidate stocks with metrics
            market_context: Current market conditions (VIX, SPY, sectors)
            recipe_prompts: AI prompt templates from recipe config
        
        Returns:
            List of 3 picks with AI-generated rationales
        """
        # Get prompts from recipe
        system_prompt = recipe_prompts['monthly_picker']['system_prompt']
        user_prompt_template = recipe_prompts['monthly_picker']['user_prompt_template']
        temperature = recipe_prompts['monthly_picker'].get('temperature', 0.3)
        max_tokens = recipe_prompts['monthly_picker'].get('max_tokens', 1500)
        
        # Format candidates for AI
        candidates_json = json.dumps(candidates, indent=2)
        
        # Fill in user prompt template
        user_prompt = user_prompt_template.format(
            candidate_count=len(candidates),
            candidates_json=candidates_json,
            vix_level=market_context.get('vix_level', 'N/A'),
            spy_trend=market_context.get('spy_trend', 'N/A'),
            sector_summary=market_context.get('sector_summary', 'N/A')
        )
        
        # Get AI response
        response_text = self._make_completion(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format="json"
        )
        
        # Parse JSON response
        try:
            picks = json.loads(response_text)
            if isinstance(picks, dict) and 'picks' in picks:
                picks = picks['picks']
            return picks
        except json.JSONDecodeError as e:
            print(f"Failed to parse AI response as JSON: {e}")
            print(f"Response: {response_text}")
            # Fallback: return empty list or raise
            return []
    
    # ==================== DAILY MONITOR ====================
    
    def generate_daily_explanation(
        self,
        position: Dict,
        market_data: Dict,
        rule_status: str,
        recipe_prompts: Dict
    ) -> str:
        """
        Generate one-line explanation for daily HOLD/EXIT status
        
        Args:
            position: Position details (ticker, strike, expiration)
            market_data: Current close, EMAs, etc.
            rule_status: HOLD or EXIT_RULE
            recipe_prompts: AI prompt templates from recipe config
        
        Returns:
            One-sentence explanation
        """
        system_prompt = recipe_prompts['daily_monitor']['system_prompt']
        user_prompt_template = recipe_prompts['daily_monitor']['user_prompt_template']
        temperature = recipe_prompts['daily_monitor'].get('temperature', 0.2)
        max_tokens = recipe_prompts['daily_monitor'].get('max_tokens', 100)
        
        # Fill in user prompt template
        user_prompt = user_prompt_template.format(
            ticker=position['ticker'],
            strike=position['strike_price'],
            expiration=position['expiration_date'],
            close_price=market_data['close_price'],
            ema10=market_data['ema10'],
            ema20=market_data['ema20'],
            rule_status=rule_status
        )
        
        # Get AI response
        explanation = self._make_completion(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        return explanation.strip()
    
    # ==================== NARRATIVE SUMMARIZER ====================
    
    def generate_context_note(
        self,
        ticker: str,
        headlines: List[Dict],
        market_context: Dict,
        recipe_prompts: Dict
    ) -> str:
        """
        Generate context note about news and market conditions
        
        Args:
            ticker: Stock ticker
            headlines: Recent news headlines
            market_context: VIX, sector, SPY data
            recipe_prompts: AI prompt templates from recipe config
        
        Returns:
            Context note (≤120 words)
        """
        system_prompt = recipe_prompts['narrative_summarizer']['system_prompt']
        user_prompt_template = recipe_prompts['narrative_summarizer']['user_prompt_template']
        temperature = recipe_prompts['narrative_summarizer'].get('temperature', 0.4)
        max_tokens = recipe_prompts['narrative_summarizer'].get('max_tokens', 200)
        
        # Format headlines
        headlines_text = "\n".join([
            f"- {h.get('title', 'N/A')} ({h.get('published_utc', 'N/A')})"
            for h in headlines[:4]
        ])
        
        if not headlines_text:
            headlines_text = "No recent headlines available."
        
        # Fill in user prompt template
        user_prompt = user_prompt_template.format(
            ticker=ticker,
            headlines=headlines_text,
            vix_level=market_context.get('vix_level', 'N/A'),
            vix_change=market_context.get('vix_change', 'N/A'),
            sector_change=market_context.get('sector_change', 'N/A'),
            spy_change=market_context.get('spy_change', 'N/A')
        )
        
        # Get AI response
        context_note = self._make_completion(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        return context_note.strip()
    
    # ==================== GENERIC COMPLETION ====================
    
    def generate_completion(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 1000
    ) -> str:
        """Generic completion for custom use cases"""
        if system_message is None:
            system_message = "You are a helpful assistant for a trading application."
        
        return self._make_completion(
            system_prompt=system_message,
            user_prompt=prompt,
            temperature=temperature,
            max_tokens=max_tokens
        )


# Singleton instance
_client = None

def get_openai_client() -> OpenAIClient:
    """Get or create OpenAI client instance"""
    global _client
    if _client is None:
        _client = OpenAIClient()
    return _client
