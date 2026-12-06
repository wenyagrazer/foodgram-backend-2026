from django.db.models import Sum
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import (
    SAFE_METHODS,
    AllowAny,
    BasePermission,
    IsAuthenticated,
    IsAuthenticatedOrReadOnly,
)
from rest_framework.response import Response

from .models import Favorite, Ingredient, Recipe, RecipeIngredient, ShoppingCart
from .serializers import (
    IngredientSerializer,
    RecipeMinifiedSerializer,
    RecipeReadSerializer,
    RecipeWriteSerializer,
)


class IngredientViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = IngredientSerializer
    permission_classes = [AllowAny]  # noqa: RUF012
    pagination_class = None

    def get_queryset(self):
        queryset = Ingredient.objects.all()
        name = self.request.query_params.get("name")
        if name:
            queryset = queryset.filter(name__istartswith=name)
        return queryset


class RecipeAuthorPermission(BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.method in SAFE_METHODS or obj.author_id == request.user.id


class RecipeViewSet(viewsets.ModelViewSet):
    serializer_class = RecipeReadSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, RecipeAuthorPermission]  # noqa: RUF012
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]  # noqa: RUF012

    def get_queryset(self):
        queryset = Recipe.objects.select_related("author").prefetch_related(
            "recipe_ingredients__ingredient"
        )

        author = self.request.query_params.get("author")
        if author:
            queryset = queryset.filter(author_id=author)

        is_favorited = self.request.query_params.get("is_favorited")
        if is_favorited == "1":
            if self.request.user.is_authenticated:
                queryset = queryset.filter(favorites__user=self.request.user)
            else:
                queryset = queryset.none()

        in_cart = self.request.query_params.get("is_in_shopping_cart")
        if in_cart == "1":
            if self.request.user.is_authenticated:
                queryset = queryset.filter(shopping_cart_items__user=self.request.user)
            else:
                queryset = queryset.none()

        return queryset.distinct()

    def get_serializer_class(self):
        if self.action in ("create", "partial_update", "update"):
            return RecipeWriteSerializer
        return RecipeReadSerializer

    @action(
        detail=True, methods=["get"], url_path="get-link", permission_classes=[AllowAny]
    )
    def get_link(self, request, pk=None):
        recipe = self.get_object()
        # The code is generated once and remains unchanged when the recipe is edited.
        link = request.build_absolute_uri(f"/s/{recipe.short_code}/")
        return Response({"short-link": link}, status=status.HTTP_200_OK)

    def _update_user_recipe_relation(
        self,
        request,
        relation_model,
        already_added_message,
        not_added_message,
    ):
        recipe = self.get_object()
        relation = relation_model.objects.filter(user=request.user, recipe=recipe)

        if request.method == "POST":
            if relation.exists():
                raise ValidationError({"errors": already_added_message})
            relation_model.objects.create(user=request.user, recipe=recipe)
            return Response(
                RecipeMinifiedSerializer(recipe, context={"request": request}).data,
                status=status.HTTP_201_CREATED,
            )

        deleted, _ = relation.delete()
        if not deleted:
            raise ValidationError({"errors": not_added_message})
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=["post", "delete"],
        permission_classes=[IsAuthenticated],
    )
    def favorite(self, request, pk=None):
        return self._update_user_recipe_relation(
            request,
            Favorite,
            "Рецепт уже находится в избранном.",
            "Рецепта нет в избранном.",
        )

    @action(
        detail=True,
        methods=["post", "delete"],
        url_path="shopping_cart",
        permission_classes=[IsAuthenticated],
    )
    def shopping_cart(self, request, pk=None):
        return self._update_user_recipe_relation(
            request,
            ShoppingCart,
            "Рецепт уже находится в списке покупок.",
            "Рецепта нет в списке покупок.",
        )

    @action(
        detail=False,
        methods=["get"],
        url_path="download_shopping_cart",
        permission_classes=[IsAuthenticated],
    )
    def download_shopping_cart(self, request):
        ingredients = (
            RecipeIngredient.objects.filter(
                recipe__shopping_cart_items__user=request.user
            )
            .values("ingredient__name", "ingredient__measurement_unit")
            .annotate(total_amount=Sum("amount"))
            .order_by("ingredient__name", "ingredient__measurement_unit")
        )

        lines = ["Список покупок", ""]
        for item in ingredients:
            lines.append(
                f"{item['ingredient__name']} ({item['ingredient__measurement_unit']}) — {item['total_amount']}"
            )
        content = "\n".join(lines) + "\n"
        response = HttpResponse(content, content_type="text/plain; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="shopping-list.txt"'
        return response


def short_recipe_redirect(request, code):
    recipe = get_object_or_404(Recipe, short_code=code)
    return HttpResponseRedirect(f"/recipes/{recipe.pk}/")
