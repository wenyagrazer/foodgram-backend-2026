from django.db import transaction
from foodgram.fields import Base64ImageField
from rest_framework import serializers

from .models import Ingredient, Recipe, RecipeIngredient


class IngredientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ingredient
        fields = ("id", "name", "measurement_unit")


class IngredientInRecipeSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="ingredient_id", read_only=True)
    name = serializers.CharField(source="ingredient.name", read_only=True)
    measurement_unit = serializers.CharField(
        source="ingredient.measurement_unit", read_only=True
    )

    class Meta:
        model = RecipeIngredient
        fields = ("id", "name", "measurement_unit", "amount")


class RecipeMinifiedSerializer(serializers.ModelSerializer):
    image = serializers.ImageField(read_only=True)

    class Meta:
        model = Recipe
        fields = ("id", "name", "image", "cooking_time")


class RecipeAuthorSerializer(serializers.Serializer):
    email = serializers.EmailField()
    id = serializers.IntegerField()
    username = serializers.CharField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    is_subscribed = serializers.SerializerMethodField()
    avatar = serializers.ImageField(read_only=True, use_url=True)

    def get_is_subscribed(self, obj):
        request = self.context.get("request")
        return bool(
            request
            and request.user.is_authenticated
            and obj.subscribers.filter(user=request.user).exists()
        )


class RecipeReadSerializer(serializers.ModelSerializer):
    author = RecipeAuthorSerializer(read_only=True)
    ingredients = IngredientInRecipeSerializer(
        source="recipe_ingredients", many=True, read_only=True
    )
    image = serializers.ImageField(read_only=True)
    is_favorited = serializers.SerializerMethodField()
    is_in_shopping_cart = serializers.SerializerMethodField()

    class Meta:
        model = Recipe
        fields = (
            "id",
            "author",
            "ingredients",
            "is_favorited",
            "is_in_shopping_cart",
            "name",
            "image",
            "text",
            "cooking_time",
        )

    def get_is_favorited(self, obj):
        request = self.context.get("request")
        return bool(
            request
            and request.user.is_authenticated
            and obj.favorites.filter(user=request.user).exists()
        )

    def get_is_in_shopping_cart(self, obj):
        request = self.context.get("request")
        return bool(
            request
            and request.user.is_authenticated
            and obj.shopping_cart_items.filter(user=request.user).exists()
        )


class RecipeIngredientInputSerializer(serializers.Serializer):
    id = serializers.IntegerField(min_value=1)
    amount = serializers.IntegerField(min_value=1)


class RecipeWriteSerializer(serializers.ModelSerializer):
    ingredients = RecipeIngredientInputSerializer(many=True, allow_empty=False)
    image = Base64ImageField()

    class Meta:
        model = Recipe
        fields = ("id", "ingredients", "image", "name", "text", "cooking_time")
        extra_kwargs = {  # noqa: RUF012
            "name": {"max_length": 256, "allow_blank": False},
            "text": {"allow_blank": False},
            "cooking_time": {"min_value": 1},
        }

    def validate_ingredients(self, values):
        ingredient_ids = [item["id"] for item in values]
        if len(ingredient_ids) != len(set(ingredient_ids)):
            raise serializers.ValidationError("Ингредиенты не должны повторяться.")
        found_ids = set(
            Ingredient.objects.filter(id__in=ingredient_ids).values_list(
                "id", flat=True
            )
        )
        missing_ids = set(ingredient_ids) - found_ids
        if missing_ids:
            raise serializers.ValidationError(
                f"Ингредиенты с id {', '.join(map(str, sorted(missing_ids)))} не найдены."
            )
        return values

    def validate(self, attrs):
        # The project API checks ingredients on PATCH as well as on POST.
        if self.instance is not None and "ingredients" not in attrs:
            raise serializers.ValidationError(
                {"ingredients": "Это поле обязательно при обновлении рецепта."}
            )
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        ingredients_data = validated_data.pop("ingredients")
        recipe = Recipe.objects.create(
            author=self.context["request"].user,
            **validated_data,
        )
        RecipeIngredient.objects.bulk_create(
            [
                RecipeIngredient(
                    recipe=recipe,
                    ingredient_id=item["id"],
                    amount=item["amount"],
                )
                for item in ingredients_data
            ]
        )
        return recipe

    @transaction.atomic
    def update(self, instance, validated_data):
        ingredients_data = validated_data.pop("ingredients")
        instance = super().update(instance, validated_data)
        instance.recipe_ingredients.all().delete()
        RecipeIngredient.objects.bulk_create(
            [
                RecipeIngredient(
                    recipe=instance,
                    ingredient_id=item["id"],
                    amount=item["amount"],
                )
                for item in ingredients_data
            ]
        )
        return instance

    def to_representation(self, instance):
        return RecipeReadSerializer(instance, context=self.context).data
