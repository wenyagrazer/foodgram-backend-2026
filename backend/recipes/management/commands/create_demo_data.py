from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from foodgram.config import config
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
                "email": config.ADMIN_EMAIL,
                "username": config.ADMIN_USERNAME,
                "first_name": config.ADMIN_FIRST_NAME,
                "last_name": config.ADMIN_LAST_NAME,
                "is_admin": True,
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
                    **{
                        key: value
                        for key, value in user_data.items()
                        if key != "is_admin"
                    },
                    "is_staff": user_data.get("is_admin", False),
                    "is_superuser": user_data.get("is_admin", False),
                },
            )
            if created:
                user.set_password(
                    config.ADMIN_PASSWORD.get_secret_value()
                    if user_data.get("is_admin")
                    else "FoodgramDemo123!"
                )
                user.save(update_fields=["password"])
            elif user_data.get("is_admin"):
                update_fields = []
                if not user.is_staff:
                    user.is_staff = True
                    update_fields.append("is_staff")
                if not user.is_superuser:
                    user.is_superuser = True
                    update_fields.append("is_superuser")

                admin_password = config.ADMIN_PASSWORD.get_secret_value()
                if not user.check_password(admin_password):
                    user.set_password(admin_password)
                    update_fields.append("password")

                if update_fields:
                    user.save(update_fields=update_fields)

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
            "Email для входа: demo@foodgram.local / chef@foodgram.local / "
            f"{config.ADMIN_EMAIL}"
        )
        self.stdout.write(
            "Пароль для demo-пользователей: FoodgramDemo123!; "
            "пароль администратора задаётся через ADMIN_PASSWORD."
        )
        self.stdout.write(
            f"Учетная запись {config.ADMIN_EMAIL} имеет права администратора."
        )
