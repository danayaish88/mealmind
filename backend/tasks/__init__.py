"""Background tasks: work that runs after a request has been answered."""

from .save_post import save_post_in_background

__all__ = ['save_post_in_background']
