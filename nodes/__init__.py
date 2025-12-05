from .enhancer import PromptEnhancer

NODE_CLASS_MAPPINGS = {
    "PromptEnhancer": PromptEnhancer,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "PromptEnhancer": "Prompt Enhancer (LLM)",
}

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
