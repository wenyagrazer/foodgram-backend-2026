from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError
from rest_framework import mixins, status, viewsets
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Subscription
from .serializers import (
    AvatarUpdateSerializer,
    SetPasswordSerializer,
    UserRegistrationSerializer,
    UserSerializer,
    UserWithRecipesSerializer,
)

User = get_user_model()


class UserViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [AllowAny]  # noqa: RUF012

    def get_serializer_class(self):
        if self.action == "create":
            return UserRegistrationSerializer
        if self.action in {"subscribe", "subscriptions"}:
            return UserWithRecipesSerializer
        return UserSerializer

    @action(
        detail=False,
        methods=["get"],
        url_path="me",
        permission_classes=[IsAuthenticated],
    )
    def me(self, request):
        return Response(self.get_serializer(request.user).data)

    @action(
        detail=False,
        methods=["put", "delete"],
        url_path="me/avatar",
        permission_classes=[IsAuthenticated],
    )
    def avatar(self, request):
        if request.method == "DELETE":
            if request.user.avatar:
                request.user.avatar.delete(save=True)
            return Response(status=status.HTTP_204_NO_CONTENT)

        serializer = AvatarUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.user.avatar = serializer.validated_data["avatar"]
        request.user.save(update_fields=["avatar"])
        return Response(
            {"avatar": request.build_absolute_uri(request.user.avatar.url)},
            status=status.HTTP_200_OK,
        )

    @action(
        detail=False,
        methods=["post"],
        url_path="set_password",
        permission_classes=[IsAuthenticated],
    )
    def set_password(self, request):
        serializer = SetPasswordSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=False,
        methods=["get"],
        url_path="subscriptions",
        permission_classes=[IsAuthenticated],
    )
    def subscriptions(self, request):
        authors = User.objects.filter(subscribers__user=request.user).distinct()
        page = self.paginate_queryset(authors)
        serializer = self.get_serializer(
            page if page is not None else authors,
            many=True,
        )
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    @action(
        detail=True,
        methods=["post", "delete"],
        url_path="subscribe",
        permission_classes=[IsAuthenticated],
    )
    def subscribe(self, request, pk=None):
        author = self.get_object()
        if request.method == "POST":
            if author == request.user:
                raise ValidationError({"errors": "Нельзя подписаться на самого себя."})
            if Subscription.objects.filter(user=request.user, author=author).exists():
                raise ValidationError(
                    {"errors": "Вы уже подписаны на этого пользователя."}
                )
            try:
                Subscription.objects.create(user=request.user, author=author)
            except IntegrityError:
                raise ValidationError({"errors": "Не удалось создать подписку."})
            data = self.get_serializer(author).data
            return Response(data, status=status.HTTP_201_CREATED)

        deleted, _ = Subscription.objects.filter(
            user=request.user,
            author=author,
        ).delete()
        if not deleted:
            raise ValidationError({"errors": "Вы не подписаны на этого пользователя."})
        return Response(status=status.HTTP_204_NO_CONTENT)


class TokenLoginView(APIView):
    permission_classes = [AllowAny]  # noqa: RUF012
    authentication_classes = []  # noqa: RUF012

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")
        if not email or not password:
            raise ValidationError({"detail": "Необходимо указать email и password."})
        user = authenticate(request, email=email, password=password)
        if user is None:
            raise ValidationError({"detail": "Неверный email или пароль."})
        token, _ = Token.objects.get_or_create(user=user)
        return Response({"auth_token": token.key}, status=status.HTTP_200_OK)


class TokenLogoutView(APIView):
    permission_classes = [IsAuthenticated]  # noqa: RUF012
    authentication_classes = [TokenAuthentication]  # noqa: RUF012

    def post(self, request):
        if request.auth:
            request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
