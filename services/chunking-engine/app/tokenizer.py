import os
from transformers import AutoTokenizer


class QwenTokenizer:

    def __init__(self):

        self.model_name = os.getenv(
            "TOKENIZER_MODEL",
            "Qwen/Qwen3-Embedding-0.6B"
        )

        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_name,
            use_fast=True
        )

    def encode(self, text: str) -> list[int]:

        return self.tokenizer.encode(
            text,
            add_special_tokens=False
        )

    def decode(self, tokens: list[int]) -> str:

        return self.tokenizer.decode(
            tokens,
            skip_special_tokens=True
        )

    def count_tokens(self, text: str) -> int:

        return len(self.encode(text))