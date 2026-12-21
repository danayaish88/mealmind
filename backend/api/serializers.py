from rest_framework import serializers

from .models import Recipe


class RecipeSerializer(serializers.ModelSerializer):
    """One of the cook's recipes. `saved_at` and `favorite` come from their SavedRecipe."""

    saved_at = serializers.DateTimeField(read_only=True)
    # Set with PUT or DELETE on /api/me/recipes/<id>/favorite/.
    favorite = serializers.BooleanField(read_only=True)

    class Meta:
        model = Recipe
        fields = [
            'id', 'name', 'tag', 'minutes', 'difficulty', 'url', 'caption',
            'ingredients', 'steps', 'servings', 'saved_at', 'favorite',
        ]
        # Filled in by the background task from the post's caption.
        read_only_fields = ['caption', 'ingredients', 'steps', 'servings']

    def validate(self, attrs):
        # A link is enough: the caption task names the recipe. Without one,
        # nothing would ever fill the name in.
        if not attrs.get('url') and not attrs.get('name', '').strip():
            raise serializers.ValidationError({'name': 'Give the recipe a name or a link.'})
        return attrs
