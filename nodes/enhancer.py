import json
import hashlib
import asyncio
from pathlib import Path
from datetime import datetime, timezone

from any_llm import acompletion

# Paths
ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT_DIR / "config.json"
CACHE_PATH = ROOT_DIR / "cache.json"
TEMPLATES_DIR = ROOT_DIR / "templates"


class PromptEnhancer:
    """LLM-based prompt enhancement node for ComfyUI."""

    @classmethod
    def INPUT_TYPES(cls):
        model_choices = get_model_choices()
        template_choices = get_template_choices()

        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": "a cat"}),
                "model": (model_choices,),
                "template": (template_choices,),
                "regenerate": ("BOOLEAN", {"default": False}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("enhanced_prompt",)
    FUNCTION = "enhance"
    OUTPUT_NODE = True
    CATEGORY = "Prompt Studio"

    @classmethod
    def IS_CHANGED(cls, prompt, model, template, regenerate):
        if regenerate:
            return float("NaN")
        system_prompt = load_template(template)
        return generate_cache_key(prompt, model, system_prompt)

    async def enhance(self, prompt: str, model: str, template: str, regenerate: bool):
        config = load_config()
        cache = load_cache()
        system_prompt = load_template(template)

        cache_key = generate_cache_key(prompt, model, system_prompt)

        # Check cache
        if not regenerate and cache_key in cache:
            cached = cache[cache_key]
            enhanced = cached["enhanced_prompt"]
            print(f"[PromptEnhancer] Cache hit: {cache_key[:16]}...")
        else:
            # Call LLM
            enhanced = await call_llm(config, model, system_prompt, prompt)

            # Update cache
            cache[cache_key] = {
                "prompt": prompt,
                "model": model,
                "template": template,
                "enhanced_prompt": enhanced,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            save_cache(cache)
            print(f"[PromptEnhancer] Generated and cached: {cache_key[:16]}...")

        return {
            "ui": {"text": [enhanced]},
            "result": (enhanced,),
        }


def get_model_choices() -> list[str]:
    """Get available models from config."""
    config = load_config()
    choices = []

    for provider, settings in config.get("providers", {}).items():
        models = settings.get("models", [])
        for model in models:
            choices.append(f"{provider}/{model}")

    return choices if choices else ["openai/gpt-4o"]


def get_template_choices() -> list[str]:
    """Get available templates from templates directory."""
    if not TEMPLATES_DIR.exists():
        return ["en"]

    choices = []
    for f in TEMPLATES_DIR.glob("enhancer_*.txt"):
        name = f.stem.replace("enhancer_", "")
        choices.append(name)

    return sorted(choices) if choices else ["en"]


def load_config() -> dict:
    """Load configuration from config.json."""
    if not CONFIG_PATH.exists():
        return {"providers": {}}

    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_cache() -> dict:
    """Load cache from cache.json."""
    if not CACHE_PATH.exists():
        return {}

    with open(CACHE_PATH, encoding="utf-8") as f:
        return json.load(f)


def save_cache(cache: dict) -> None:
    """Save cache to cache.json."""
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def load_template(template_name: str) -> str:
    """Load system prompt template."""
    path = TEMPLATES_DIR / f"enhancer_{template_name}.txt"
    if not path.exists():
        raise FileNotFoundError(f"Template not found: {path}")

    return path.read_text(encoding="utf-8").strip()


def generate_cache_key(prompt: str, model: str, system_prompt: str) -> str:
    """Generate cache key from inputs (all components hashed)."""
    prompt_hash = hashlib.sha256(prompt.strip().encode()).hexdigest()[:16]
    system_hash = hashlib.sha256(system_prompt.encode()).hexdigest()[:16]
    composite = f"{prompt_hash}|{model}|{system_hash}"
    return hashlib.sha256(composite.encode()).hexdigest()


async def call_llm(config: dict, model: str, system_prompt: str, user_prompt: str) -> str:
    """Call LLM via any-llm asynchronously."""
    provider, model_name = model.split("/", 1)
    provider_config = config.get("providers", {}).get(provider, {})

    # Build kwargs for any-llm
    kwargs = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": 1000,
        "temperature": 0.7,
    }

    # Add API key if configured
    api_key = provider_config.get("api_key")
    if api_key:
        kwargs["api_key"] = api_key

    # Add base URL if configured (for local models)
    base_url = provider_config.get("base_url")
    if base_url:
        kwargs["base_url"] = base_url

    response = await acompletion(**kwargs)
    return response.choices[0].message.content.strip()
