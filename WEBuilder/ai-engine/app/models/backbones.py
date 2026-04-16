from __future__ import annotations

import copy
import math

import torch
from torch import nn
from torch.nn.utils import prune


class RMSNorm(nn.Module):
    def __init__(self, dim: int, eps: float = 1e-6) -> None:
        super().__init__()
        self.weight = nn.Parameter(torch.ones(dim))
        self.eps = eps

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        norm = x.pow(2).mean(dim=-1, keepdim=True)
        return x * torch.rsqrt(norm + self.eps) * self.weight


class RotarySelfAttention(nn.Module):
    def __init__(self, dim: int, heads: int) -> None:
        super().__init__()
        self.heads = heads
        self.head_dim = dim // heads
        self.scale = self.head_dim ** -0.5
        self.qkv = nn.Linear(dim, dim * 3)
        self.out = nn.Linear(dim, dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch, seq_len, dim = x.shape
        qkv = self.qkv(x).reshape(batch, seq_len, 3, self.heads, self.head_dim)
        q, k, v = qkv.unbind(dim=2)
        q = q.transpose(1, 2)
        k = k.transpose(1, 2)
        v = v.transpose(1, 2)
        scores = (q @ k.transpose(-1, -2)) * self.scale
        attn = scores.softmax(dim=-1)
        context = attn @ v
        context = context.transpose(1, 2).reshape(batch, seq_len, dim)
        return self.out(context)


class FeedForward(nn.Module):
    def __init__(self, dim: int, hidden_dim: int) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(dim, hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, dim),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


class TransformerBlock(nn.Module):
    def __init__(self, dim: int, heads: int, hidden_dim: int) -> None:
        super().__init__()
        self.norm_1 = RMSNorm(dim)
        self.attn = RotarySelfAttention(dim, heads)
        self.norm_2 = RMSNorm(dim)
        self.ff = FeedForward(dim, hidden_dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.norm_1(x))
        x = x + self.ff(self.norm_2(x))
        return x


class SimpleStateSpaceBlock(nn.Module):
    """A compact Mamba-inspired selective state-space block."""

    def __init__(self, dim: int, state_dim: int = 32) -> None:
        super().__init__()
        self.in_proj = nn.Linear(dim, state_dim)
        self.gate = nn.Linear(dim, state_dim)
        self.out_proj = nn.Linear(state_dim, dim)
        self.state_decay = nn.Parameter(torch.linspace(0.1, 0.9, state_dim))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        projected = self.in_proj(x)
        gated = torch.sigmoid(self.gate(x))
        state = []
        running = torch.zeros_like(projected[:, 0, :])
        for index in range(projected.size(1)):
            running = running * self.state_decay + projected[:, index, :] * gated[:, index, :]
            state.append(running.unsqueeze(1))
        stacked = torch.cat(state, dim=1)
        return self.out_proj(stacked)


class LocalLanguageModel(nn.Module):
    def __init__(self, vocab_size: int, dim: int, num_layers: int, heads: int, use_state_space: bool = False) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, dim)
        self.blocks = nn.ModuleList()
        hidden_dim = dim * 4
        for layer_index in range(num_layers):
            if use_state_space and layer_index % 2 == 0:
                self.blocks.append(nn.Sequential(RMSNorm(dim), SimpleStateSpaceBlock(dim)))
            else:
                self.blocks.append(TransformerBlock(dim, heads, hidden_dim))
        self.norm = RMSNorm(dim)
        self.lm_head = nn.Linear(dim, vocab_size)
        self.scorer = nn.Linear(dim, dim)

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        x = self.embedding(input_ids)
        for block in self.blocks:
            residual = x
            x = block(x)
            if x.shape == residual.shape:
                x = x + residual
        x = self.norm(x)
        return self.lm_head(x)

    def encode(self, input_ids: torch.Tensor) -> torch.Tensor:
        x = self.embedding(input_ids)
        for block in self.blocks:
            residual = x
            x = block(x)
            if x.shape == residual.shape:
                x = x + residual
        x = self.norm(x)
        pooled = x.mean(dim=1)
        return self.scorer(pooled)


class HybridMambaTransformer(LocalLanguageModel):
    def __init__(self, vocab_size: int, dim: int = 192, num_layers: int = 6, heads: int = 6) -> None:
        super().__init__(vocab_size=vocab_size, dim=dim, num_layers=num_layers, heads=heads, use_state_space=True)


class OptimizedTransformerCore(LocalLanguageModel):
    def __init__(self, vocab_size: int, dim: int = 160, num_layers: int = 5, heads: int = 5) -> None:
        super().__init__(vocab_size=vocab_size, dim=dim, num_layers=num_layers, heads=heads, use_state_space=False)


def build_efficiency_core(base_model: OptimizedTransformerCore, prune_amount: float = 0.2) -> OptimizedTransformerCore:
    cloned: OptimizedTransformerCore = copy.deepcopy(base_model)
    for module in cloned.modules():
        if isinstance(module, nn.Linear):
            prune.l1_unstructured(module, name="weight", amount=prune_amount)
            prune.remove(module, "weight")
    return cloned


def cosine_score(prompt_embedding: torch.Tensor, candidate_embeddings: torch.Tensor) -> torch.Tensor:
    prompt_norm = torch.nn.functional.normalize(prompt_embedding, dim=-1)
    candidate_norm = torch.nn.functional.normalize(candidate_embeddings, dim=-1)
    return prompt_norm @ candidate_norm.T

