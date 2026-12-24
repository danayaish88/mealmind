from django.conf import settings
from django.db import models


class Recipe(models.Model):
    class Difficulty(models.TextChoices):
        EASY = 'easy', 'Easy'
        MEDIUM = 'medium', 'Medium'
        HARD = 'hard', 'Hard'

    # A recipe saved from just a link starts with no name, tag, time or
    # difficulty; the caption task fills in whichever ones are still empty.
    name = models.CharField(max_length=120, blank=True)
    # A short label the app filters by, e.g. "Chicken" or "Minced meat".
    tag = models.CharField(max_length=40, blank=True)
    minutes = models.PositiveIntegerField(null=True, blank=True, help_text='Total time to make it.')
    difficulty = models.CharField(max_length=10, choices=Difficulty.choices, blank=True)
    # Where the recipe came from, e.g. the TikTok or Instagram post a cook shared.
    # Social links carry long tracking queries, so allow more than the default 200.
    url = models.URLField(max_length=500, blank=True)
    caption = models.TextField(blank=True)
    # Each ingredient is {"name": str, "amount": float | None, "amount_max": float | None,
    # "unit": str, "part": str}. amount_max is the top of a range ("2-3 tbsp"), else None.
    # part is the caption's heading for its group ("Sauce"), else "".
    ingredients = models.JSONField(default=list, blank=True)
    # Each step is {"text": str, "part": str}, in order; part as for ingredients.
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
    # The cook's own favourites among their saves (the heart on a recipe).
    favorite = models.BooleanField(default=False)

    class Meta:
        ordering = ['-saved_at', '-id']
        constraints = [
            models.UniqueConstraint(fields=['user', 'recipe'], name='unique_saved_recipe'),
        ]

    def __str__(self):
        return f'{self.user} saved {self.recipe}'
