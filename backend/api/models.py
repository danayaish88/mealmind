from django.conf import settings
from django.db import models


class Recipe(models.Model):
    class Difficulty(models.TextChoices):
        EASY = 'easy', 'Easy'
        MEDIUM = 'medium', 'Medium'
        HARD = 'hard', 'Hard'

    name = models.CharField(max_length=120)
    # A short label the app filters by, e.g. "Chicken" or "Minced meat".
    tag = models.CharField(max_length=40)
    minutes = models.PositiveIntegerField(help_text='Total time to make it.')
    difficulty = models.CharField(max_length=10, choices=Difficulty.choices)
    # Where the recipe came from, e.g. the TikTok or Instagram post a cook shared.
    # Social links carry long tracking queries, so allow more than the default 200.
    url = models.URLField(max_length=500, blank=True)
    caption = models.TextField(blank=True)
    # Each ingredient is {"name": str, "amount": float | None, "unit": str}.
    ingredients = models.JSONField(default=list, blank=True)
    steps = models.JSONField(default=list, blank=True)
    servings = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class SavedRecipe(models.Model):
    """A recipe a cook has saved. Each cook saves a recipe at most once."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='saved_recipes'
    )
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name='saves')
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-saved_at', '-id']
        constraints = [
            models.UniqueConstraint(fields=['user', 'recipe'], name='unique_saved_recipe'),
        ]

    def __str__(self):
        return f'{self.user} saved {self.recipe}'
