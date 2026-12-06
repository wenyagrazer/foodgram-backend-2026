import uuid

from django.conf import settings
from django.db import models


def generate_short_code():
    return uuid.uuid4().hex[:8]


class Ingredient(models.Model):
    name = models.CharField("Название", max_length=128, db_index=True)
    measurement_unit = models.CharField("Единица измерения", max_length=64)

    class Meta:
        ordering = ("name", "id")
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=("name", "measurement_unit"),
                name="unique_ingredient_name_unit",
            )
        ]
        verbose_name = "Ингредиент"
        verbose_name_plural = "Ингредиенты"

    def __str__(self):
        return f"{self.name} ({self.measurement_unit})"


class Recipe(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recipes",
        verbose_name="Автор",
    )
    name = models.CharField("Название", max_length=256)
    image = models.ImageField("Изображение", upload_to="recipes/images/")
    text = models.TextField("Описание")
    ingredients = models.ManyToManyField(
        Ingredient,
        through="RecipeIngredient",
        related_name="recipes",
        verbose_name="Ингредиенты",
    )
    cooking_time = models.PositiveSmallIntegerField("Время приготовления, мин")
    pub_date = models.DateTimeField("Дата публикации", auto_now_add=True, db_index=True)
    short_code = models.CharField(
        "Короткий код",
        max_length=8,
        unique=True,
        default=generate_short_code,
        editable=False,
    )

    class Meta:
        ordering = ("-pub_date", "-id")
        verbose_name = "Рецепт"
        verbose_name_plural = "Рецепты"

    def __str__(self):
        return self.name


class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name="recipe_ingredients",
    )
    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.PROTECT,
        related_name="recipe_ingredients",
    )
    amount = models.PositiveIntegerField("Количество")

    class Meta:
        ordering = ("id",)
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=("recipe", "ingredient"),
                name="unique_ingredient_in_recipe",
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gte=1),
                name="recipe_ingredient_amount_gte_1",
            ),
        ]
        verbose_name = "Ингредиент рецепта"
        verbose_name_plural = "Ингредиенты рецептов"

    def __str__(self):
        return f"{self.ingredient}: {self.amount}"


class Favorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorites",
    )
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name="favorites",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("id",)
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=("user", "recipe"), name="unique_user_favorite_recipe"
            )
        ]
        verbose_name = "Избранное"
        verbose_name_plural = "Избранное"


class ShoppingCart(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="shopping_cart_items",
    )
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name="shopping_cart_items",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("id",)
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=("user", "recipe"), name="unique_user_cart_recipe"
            )
        ]
        verbose_name = "Список покупок"
        verbose_name_plural = "Списки покупок"
