from django.contrib.auth import get_user_model
from foodgram.fields import Base64ImageField
from recipes.models import Recipe
from recipes.serializers import RecipeMinifiedSerializer
from rest_framework import serializers

from .models import Subscription

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    is_subscribed = serializers.SerializerMethodField()
    avatar = serializers.ImageField(read_only=True, use_url=True)

    class Meta:
        model = User
        fields = (
            "email",
            "id",
            "username",
            "first_name",
            "last_name",
            "is_subscribed",
            "avatar",
        )

    def get_is_subscribed(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        return Subscription.objects.filter(user=request.user, author=obj).exists()


class UserRegistrationSerializer(serializers.ModelSerializer):
    username = serializers.CharField(max_length=150, allow_blank=False)
    first_name = serializers.CharField(max_length=150, allow_blank=False)
    last_name = serializers.CharField(max_length=150, allow_blank=False)
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ("id", "username", "first_name", "last_name", "email", "password")

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class AvatarUpdateSerializer(serializers.Serializer):
    avatar = Base64ImageField()


class SetPasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_current_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Неверный текущий пароль.")
        return value


class UserWithRecipesSerializer(UserSerializer):
    recipes = serializers.SerializerMethodField()
    recipes_count = serializers.SerializerMethodField()

    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + ("recipes", "recipes_count")

    def _recipes_queryset(self, obj):
        request = self.context.get("request")
        requested_limit = 3
        if request:
            try:
                requested_limit = int(request.query_params.get("recipes_limit", 3))
            except (TypeError, ValueError):
                requested_limit = 3

        limit = max(0, min(requested_limit, 100))
        return Recipe.objects.filter(author=obj)[:limit]

    def get_recipes(self, obj):
        return RecipeMinifiedSerializer(
            self._recipes_queryset(obj), many=True, context=self.context
        ).data

    def get_recipes_count(self, obj):
        return Recipe.objects.filter(author=obj).count()
