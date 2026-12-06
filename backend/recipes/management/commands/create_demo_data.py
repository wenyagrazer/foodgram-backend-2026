from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from recipes.models import Ingredient, Recipe, RecipeIngredient


class Command(BaseCommand):
    def handle(self, *args, **options):
        user_model = get_user_model()
        ingredients = list(Ingredient.objects.order_by("id")[:3])
        if len(ingredients) < 3:
            raise CommandError(
                "Сначала загрузите ингредиенты: python manage.py load_ingredients"
            )

        demo_users = [
            {
                "email": "demo@foodgram.local",
                "username": "demo_user",
                "first_name": "Демо",
                "last_name": "Пользователь",
                "recipe_name": "Демо-рецепт: овощная тарелка",
            },
            {
                "email": "chef@foodgram.local",
                "username": "demo_chef",
                "first_name": "Шеф",
                "last_name": "Повар",
                "recipe_name": "Демо-рецепт: простой салат",
            },
        ]

        for index, user_data in enumerate(demo_users):
            user, created = user_model.objects.get_or_create(
                email=user_data["email"],
                defaults={
                    "username": user_data["username"],
                    "first_name": user_data["first_name"],
                    "last_name": user_data["last_name"],
                },
            )
            if created:
                user.set_password("FoodgramDemo123!")
                user.save(update_fields=["password"])

            if not Recipe.objects.filter(author=user).exists():
                recipe = Recipe.objects.create(
                    author=user,
                    name=user_data["recipe_name"],
                    text=("Демонстрационный рецепт для проверки работы Foodgram."),
                    cooking_time=15 + index * 5,
                )
                RecipeIngredient.objects.bulk_create(
                    [
                        RecipeIngredient(
                            recipe=recipe,
                            ingredient=ingredient,
                            amount=100 + index * 10,
                        )
                        for ingredient in ingredients[:2]
                    ]
                )
