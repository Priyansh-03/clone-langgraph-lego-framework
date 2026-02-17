from typing import Protocol, runtime_checkable, Optional, Dict, Any, List
import os
import json
import requests
from dotenv import load_dotenv

# Load env vars at module level or inside implementation
load_dotenv()

@runtime_checkable
class LLMProvider(Protocol):
    def generate(self, prompt: str, system_message: Optional[str] = None, model: Optional[str] = None) -> str:
        """
        Generate text from an LLM.
        """
        ...
        
    def health_check(self) -> bool:
        ...

class LLMResponse(str):
    """
    A string subclass that carries LLM metadata (usage, model).
    This allows agents to use the response as a string while 
    observability tools can extract the metadata.
    """
    def __new__(cls, content, usage=None, model=None):
        obj = str.__new__(cls, content)
        obj.usage = usage
        obj.model = model
        return obj


# --- Implementations ---

class AnthropicLLMProvider:
    """Implementaion for Anthropic"""
    def __init__(self):
        self._api_key = os.getenv("ANTHROPIC_API_KEY")
        self._default_model = os.getenv("ANTHROPIC_MODEL", "claude-3-haiku-20240307")
        self._client = None
        
    @property
    def name(self) -> str:
        return "anthropic"

    def health_check(self) -> bool:
        if not self._api_key:
            return False
        try:
            import anthropic
            return True
        except ImportError:
            return False

    def _get_client(self):
        if not self._client:
            import anthropic
            self._client = anthropic.Anthropic(api_key=self._api_key)
        return self._client

    def generate(self, prompt: str, system_message: Optional[str] = None, model: Optional[str] = None) -> str:
        client = self._get_client()
        target_model = model or self._default_model
        
        try:
            kwargs = {
                "model": target_model,
                "max_tokens": 4096,
                "messages": [{"role": "user", "content": prompt}]
            }
            if system_message:
                kwargs["system"] = system_message
            
            response = client.messages.create(**kwargs)
            return response.content[0].text
        except Exception as e:
            print(f"[Anthropic] Error: {e}")
            raise e

class OpenAILLMProvider:
    """Implementation for OpenAI"""
    def __init__(self):
        self._api_key = os.getenv("OPENAI_API_KEY")
        self._default_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self._client = None

    @property
    def name(self) -> str:
        return "openai"

    def health_check(self) -> bool:
        if not self._api_key:
            return False
        try:
            import openai
            return True
        except ImportError:
            return False

    def _get_client(self):
        if not self._client:
            from openai import OpenAI
            self._client = OpenAI(api_key=self._api_key)
        return self._client

    def generate(self, prompt: str, system_message: Optional[str] = None, model: Optional[str] = None) -> str:
        client = self._get_client()
        target_model = model or self._default_model
        
        try:
            messages = []
            if system_message:
                messages.append({"role": "system", "content": system_message})
            messages.append({"role": "user", "content": prompt})

            response = client.chat.completions.create(
                model=target_model,
                messages=messages
            )
            content = response.choices[0].message.content
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
            return LLMResponse(content, usage=usage, model=target_model)
        except Exception as e:
            print(f"[OpenAI] Error: {e}")
            raise e

class OutsparkOpenAIStagingProvider:
    """Implementation for Outspark OpenAI Staging"""
    def __init__(self):
        self._api_key = os.getenv("OUTSPARK_OPENAI_STAGING_API_KEY")
        # User said "check what model it is", usually it's gpt-4o or similar for staging
        self._default_model = os.getenv("OUTSPARK_MODEL", "gpt-4o") 
        self._client = None

    @property
    def name(self) -> str:
        return "outspark-openai-staging"

    def health_check(self) -> bool:
        return bool(self._api_key)

    def _get_client(self):
        if not self._client:
            from openai import OpenAI
            self._client = OpenAI(api_key=self._api_key)
        return self._client

    def generate(self, prompt: str, system_message: Optional[str] = None, model: Optional[str] = None) -> str:
        client = self._get_client()
        target_model = model or self._default_model
        
        try:
            messages = []
            if system_message:
                messages.append({"role": "system", "content": system_message})
            messages.append({"role": "user", "content": prompt})

            response = client.chat.completions.create(
                model=target_model,
                messages=messages
            )
            content = response.choices[0].message.content
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
            return LLMResponse(content, usage=usage, model=target_model)
        except Exception as e:
            print(f"[OutsparkStaging] Error: {e}")
            raise e

class GeminiLLMProvider:
    """Implementation for Google Gemini"""
    def __init__(self):
        self._api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        self._default_model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        self._configured = False

    @property
    def name(self) -> str:
        return "gemini"

    def health_check(self) -> bool:
        if not self._api_key:
            return False
        try:
            import google.generativeai
            return True
        except ImportError:
            return False

    def _configure(self):
        if not self._configured:
            import google.generativeai as genai
            genai.configure(api_key=self._api_key)
            self._configured = True

    def generate(self, prompt: str, system_message: Optional[str] = None, model: Optional[str] = None) -> str:
        self._configure()
        import google.generativeai as genai
        
        target_model = model or self._default_model
        try:
            # Gemini system instructions supported in newer versions, or prepend
            gen_model = genai.GenerativeModel(target_model, system_instruction=system_message)
            response = gen_model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"[Gemini] Error: {e}")
            raise e

class OpenRouterLLMProvider:
    """Implementation for OpenRouter (e.g. DeepSeek)"""
    def __init__(self):
        self._api_key = os.getenv("OPENROUTER_API_KEY")
        # Default to free model as per request, but allowing override
        self._default_model = os.getenv("OPENROUTER_MODEL", "google/gemini-2.0-flash-exp:free")
        self._base_url = "https://openrouter.ai/api/v1"
        
    @property
    def name(self) -> str:
        return "openrouter"

    def health_check(self) -> bool:
        if not self._api_key:
            return False
        # Lightweight check or just assume true if key present
        return True

    def generate(self, prompt: str, system_message: Optional[str] = None, model: Optional[str] = None) -> str:
        target_model = model or self._default_model
        
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost", # Placeholder
            "X-Title": "LegoAI",
        }
        
        messages = []
        if system_message:
            messages.append({"role": "system", "content": system_message})
        messages.append({"role": "user", "content": prompt})

        data = {
            "model": target_model,
            "messages": messages
        }

        try:
            response = requests.post(
                url=f"{self._base_url}/chat/completions",
                headers=headers,
                data=json.dumps(data),
                timeout=60
            )
            response.raise_for_status()
            result = response.json()
            # Handle potential different response structures if needed, strictly OpenAI compat usually
            return result["choices"][0]["message"]["content"]
            
        except Exception as e:
            print(f"[OpenRouter] Error: {e}")
            if 'response' in locals() and hasattr(response, 'text'):
                print(f"  Response: {response.text}")
            raise e

class SmartLLMProvider:
    """
    Dispatcher that selects the best available provider.
    Priority: User Request > OpenRouter > OpenAI > Anthropic > Gemini
    """
    def __init__(self, preferred_provider: str = "openrouter"):
        self.providers: Dict[str, LLMProvider] = {
            "openai": OpenAILLMProvider(),
            "anthropic": AnthropicLLMProvider(),
            "gemini": GeminiLLMProvider(),
            "openrouter": OpenRouterLLMProvider()
        }
        self.preferred_provider = preferred_provider

    def health_check(self) -> bool:
        # Healthy if ANY provider works
        return any(p.health_check() for p in self.providers.values())

    def generate(self, prompt: str, system_message: Optional[str] = None, model: Optional[str] = None, provider: Optional[str] = None) -> str:
        # 1. Determine priority list
        providers_to_try = []
        
        # If specific provider requested, try it first
        start_provider = provider or self.preferred_provider
        if start_provider in self.providers and self.providers[start_provider].health_check():
            providers_to_try.append(self.providers[start_provider])
            
        # Add others as fallback
        for name, p in self.providers.items():
            if name != start_provider and p.health_check():
                providers_to_try.append(p)
                
        if not providers_to_try:
            raise RuntimeError("No healthy LLM providers available (check API keys).")

        # 2. Iterate and try to generate
        last_error = None
        for p in providers_to_try:
            try:
                print(f"Trying provider: {getattr(p, 'name', 'unknown')}...")
                return p.generate(prompt, system_message, model)
            except Exception as e:
                print(f"Warning: Provider '{getattr(p, 'name', 'unknown')}' failed with error: {e}")
                last_error = e
                continue
        
        # If valid code reaches here, all failed
        raise RuntimeError(f"All LLM providers failed. Last error: {last_error}")
