from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from PIL import Image, ImageDraw

from recipes.models import Ingredient, Recipe, RecipeIngredient


class Command(BaseCommand):
    help = (
        "Создаёт трёх демонстрационных пользователей и по одному рецепту для каждого."
    )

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
            },
            {
                "email": "chef@foodgram.local",
                "username": "demo_chef",
                "first_name": "Шеф",
                "last_name": "Повар",
            },
            {
                "email": "admin@foodgram.local",
                "username": "demo_admin",
                "first_name": "Администратор",
                "last_name": "Foodgram",
            },
        ]

        buffer = BytesIO()
        image = Image.new("RGB", (640, 420), "#f3e7d3")
        draw = ImageDraw.Draw(image)
        draw.ellipse((170, 45, 470, 345), fill="#d58a45", outline="#8a4c24", width=12)
        draw.ellipse((235, 110, 405, 280), fill="#f7cb75")
        draw.text((210, 365), "Foodgram demo recipe", fill="#402512")
        image.save(buffer, format="PNG")
        image_content = buffer.getvalue()

        for index, user_data in enumerate(demo_users):
            user, created = user_model.objects.get_or_create(
                email=user_data["email"],
                defaults={
                    **user_data,
                    "is_staff": index == 2,
                    "is_superuser": index == 2,
                },
            )
            if created:
                user.set_password("FoodgramDemo123!")
                user.save(update_fields=["password"])
            elif index == 2 and not user.is_staff:
                user.is_staff = True
                user.is_superuser = True
                user.save(update_fields=["is_staff", "is_superuser"])

            if not Recipe.objects.filter(author=user).exists():
                recipe = Recipe.objects.create(
                    author=user,
                    name=(
                        "Демо-рецепт: овощная тарелка",
                        "Демо-рецепт: простой салат",
                        "Демо-рецепт: фирменное блюдо",
                    )[index],
                    text="Демонстрационный рецепт для проверки работы Foodgram.",
                    cooking_time=15 + index * 5,
                    image=ContentFile(
                        image_content, name=f"demo-recipe-{index + 1}.png"
                    ),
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

        self.stdout.write(
            self.style.SUCCESS("Демонстрационные пользователи и рецепты готовы.")
        )
        self.stdout.write(
            "Email для входа: demo@foodgram.local / chef@foodgram.local / admin@foodgram.local"
        )
        self.stdout.write("Пароль для новых demo-аккаунтов: FoodgramDemo123!")
        self.stdout.write(
            "Учетная запись admin@foodgram.local имеет права администратора."
        )
