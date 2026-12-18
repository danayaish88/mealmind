"""Background tasks: work that runs after a request has been answered."""

from .save_caption import save_caption_in_background

__all__ = ['save_caption_in_background']
