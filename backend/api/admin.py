from django.contrib import admin

from .models import Recipe, SavedRecipe


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ['name', 'tag', 'minutes', 'difficulty']
    list_filter = ['tag', 'difficulty']
    search_fields = ['name', 'url']


@admin.register(SavedRecipe)
class SavedRecipeAdmin(admin.ModelAdmin):
    list_display = ['recipe', 'user', 'saved_at']
    # Users are Supabase ids, so search by email too.
    search_fields = ['recipe__name', 'user__username', 'user__email']
    autocomplete_fields = ['recipe']
