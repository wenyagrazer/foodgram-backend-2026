from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from foodgram.config import config


class Command(BaseCommand):
    @transaction.atomic
    def handle(self, *args, **options):
        email = config.ADMIN_EMAIL.strip()
        username = config.ADMIN_USERNAME.strip()
        password = config.ADMIN_PASSWORD.get_secret_value()

        if not email:
            raise CommandError("Переменная ADMIN_EMAIL не должна быть пустой.")
        if not username:
            raise CommandError("Переменная ADMIN_USERNAME не должна быть пустой.")
        if not password:
            raise CommandError("Переменная ADMIN_PASSWORD не должна быть пустой.")

        user_model = get_user_model()
        user, created = user_model.objects.get_or_create(
            email=email,
            defaults={
                "username": username,
                "first_name": config.ADMIN_FIRST_NAME,
                "last_name": config.ADMIN_LAST_NAME,
                "is_staff": True,
                "is_superuser": True,
                "is_active": True,
            },
        )

        update_fields = []
        expected_values = {
            "username": username,
            "first_name": config.ADMIN_FIRST_NAME,
            "last_name": config.ADMIN_LAST_NAME,
            "is_staff": True,
            "is_superuser": True,
            "is_active": True,
        }
        for field, value in expected_values.items():
            if getattr(user, field) != value:
                setattr(user, field, value)
                update_fields.append(field)

        if created or not user.check_password(password):
            user.set_password(password)
            update_fields.append("password")

        if update_fields:
            user.save(update_fields=update_fields)

        action = "создан" if created else "обновлён"
        self.stdout.write(
            self.style.SUCCESS(f"Администратор {email} успешно {action}.")
        )
