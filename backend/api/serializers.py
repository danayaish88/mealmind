from rest_framework import serializers

from .models import Recipe


class RecipeSerializer(serializers.ModelSerializer):
    """One of the cook's recipes. `saved_at` comes from their SavedRecipe."""

    saved_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Recipe
        fields = [
            'id', 'name', 'tag', 'minutes', 'difficulty', 'url', 'caption',
            'ingredients', 'steps', 'servings', 'saved_at',
        ]
        # Filled in by the background task from the post's caption.
        read_only_fields = ['caption', 'ingredients', 'steps', 'servings']
