"""Construct exact-length, position-controlled token sequences."""

import hashlib
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    seed: int
    trial: int
    length: int
    position: int

    @property
    def key(self):
        return f"{self.seed}/{self.trial}/{self.length}/{self.position}"


@dataclass
class Prompt:
    tokens: list[int]
    expected: str
    offset: int
    width: int
    digest: str


def digest(value):
    encoded = json.dumps(value, separators=(",", ":"), sort_keys=True).encode()
    return hashlib.sha256(encoded).hexdigest()


def code(seed, trial, domain, index=0):
    return digest([seed, trial, domain, index])[:12].upper()


def filler(seed, trial, start, count):
    materials = ("clay", "cedar", "bronze", "glass", "linen", "paper", "slate")
    for i in range(start, start + count):
        tag = code(seed, trial, "archive", i)
        value = code(seed, trial, "decoy", i)
        material = materials[int(tag[:2], 16) % len(materials)]
        yield (f"Archive {tag} | access code {value}\n"
               f"The {material} samples are stored on shelf {i % 97} in the east wing.\n")


class Builder:
    """Cache components within one trial. Position controls only insertion."""

    def __init__(self, tokenize, seed, trial):
        self.tokenize = tokenize
        self.seed = seed
        self.trial = trial
        self.expected = code(seed, trial, "answer")
        target = code(seed, trial, "target")
        self.header = tokenize(
            "Read the archive. Answer the final question with the exact "
            "12-character access code only.\n\n", True)
        self.needle = tokenize(f"\nArchive {target} | access code {self.expected}\n", False)
        self.question = tokenize(
            f"\nWhat is the access code for archive {target}?\nAnswer:", False)
        self.padding = []
        self.lines = 0

    def extend(self, needed):
        # Fixed batches keep the sequence independent of requested length order.
        while len(self.padding) < needed:
            count = 128
            block = "".join(filler(self.seed, self.trial, self.lines, count))
            tokens = self.tokenize(block, False)
            if not tokens:
                raise ValueError("tokenizer returned empty filler")
            self.padding.extend(tokens)
            self.lines += count

    def build(self, length, position):
        fixed = len(self.header) + len(self.needle) + len(self.question)
        available = length - fixed
        if available < 100:
            raise ValueError(f"length {length} needs at least {fixed + 100} tokens")
        self.extend(available)
        split = (available * position + 50) // 100
        tokens = (self.header + self.padding[:split] + self.needle
                  + self.padding[split:available] + self.question)
        return Prompt(tokens, self.expected, len(self.header) + split,
                      len(self.needle), digest(tokens))
