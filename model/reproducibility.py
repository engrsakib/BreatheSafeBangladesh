import random
import numpy as np
import torch


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def seed_everything(seeds: tuple[int, ...]) -> None:
    if not seeds:
        raise ValueError("At least one seed is required")
    set_seed(seeds[0])
