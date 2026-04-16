from __future__ import annotations

import re
from typing import Iterable

import torch


class HashedTokenizer:
    def __init__(self, vocab_size: int = 4096) -> None:
        self.vocab_size = vocab_size
        self.pad_id = 0
        self.unk_id = 1
        self.bos_id = 2
        self.eos_id = 3

    def _hash(self, token: str) -> int:
        value = 0
        for char in token:
            value = (value * 33 + ord(char)) % self.vocab_size
        return max(4, value)

    def tokenize(self, text: str) -> list[str]:
        return re.findall(r"[A-Za-z0-9_#./:-]+|[^\s]", text.lower())

    def encode(self, text: str, max_length: int = 256) -> torch.Tensor:
        tokens = [self.bos_id]
        for token in self.tokenize(text)[: max_length - 2]:
            tokens.append(self._hash(token))
        tokens.append(self.eos_id)
        while len(tokens) < max_length:
            tokens.append(self.pad_id)
        return torch.tensor(tokens[:max_length], dtype=torch.long)

    def batch_encode(self, texts: Iterable[str], max_length: int = 256) -> torch.Tensor:
        return torch.stack([self.encode(text, max_length=max_length) for text in texts])

