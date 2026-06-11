import tiktoken
from app.core.config import settings

class TokenizerService:
    def __init__(self, model_name: str = settings.DEFAULT_MODEL):
        self.model_name = model_name
        try:
            # tiktoken.encoding_for_model will return o200k_base for gpt-4o, cl100k_base for gpt-4
            self.encoding = tiktoken.encoding_for_model(model_name)
        except KeyError:
            # Fallback to gpt-4o's default encoding (o200k_base)
            self.encoding = tiktoken.get_encoding("o200k_base")

    def count_tokens(self, text: str) -> int:
        """Counts the number of tokens in the given text string."""
        if not text:
            return 0
        return len(self.encoding.encode(text))

    def encode(self, text: str) -> list[int]:
        """Encodes text into a list of token integers."""
        if not text:
            return []
        return self.encoding.encode(text)

    def decode(self, tokens: list[int]) -> str:
        """Decodes a list of token integers back into a text string."""
        if not tokens:
            return ""
        return self.encoding.decode(tokens)

# Singleton instance
tokenizer_service = TokenizerService()
