from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    email = models.EmailField("Адрес электронной почты", unique=True)
    avatar = models.ImageField(
        "Аватар",
        upload_to="users/",
        blank=True,
        null=True,
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "first_name", "last_name"]  # noqa: RUF012

    class Meta:
        ordering = ("id",)
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        return self.username


class Subscription(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="subscriptions",
        verbose_name="Подписчик",
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="subscribers",
        verbose_name="Автор",
    )
    created_at = models.DateTimeField("Дата подписки", auto_now_add=True)

    class Meta:
        ordering = ("id",)
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=("user", "author"),
                name="unique_user_author_subscription",
            ),
            models.CheckConstraint(
                condition=~models.Q(user=models.F("author")),
                name="subscription_not_to_self",
            ),
        ]
        verbose_name = "Подписка"
        verbose_name_plural = "Подписки"

    def __str__(self):
        return f"{self.user} → {self.author}"
