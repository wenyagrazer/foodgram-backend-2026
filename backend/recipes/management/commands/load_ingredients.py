import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from recipes.models import Ingredient


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("--file", dest="file_path", help="Путь к JSON-файлу")

    def _find_source(self, file_path):
        if file_path:
            return Path(file_path)

        candidates = (
            Path("/data/ingredients.json"),
            settings.BASE_DIR.parent / "data" / "ingredients.json",
            settings.BASE_DIR.parent.parent / "data" / "ingredients.json",
        )
        return next((path for path in candidates if path.is_file()), candidates[0])

    def handle(self, *args, **options):
        source = self._find_source(options.get("file_path"))
        if not source.is_file():
            raise CommandError(
                f"Файл ингредиентов не найден: {source}. Передайте путь через --file."
            )

        try:
            data = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise CommandError(f"Не удалось прочитать {source}: {error}") from error

        if not isinstance(data, list):
            raise CommandError("Ожидался JSON-массив ингредиентов.")

        unique_ingredients = {}
        skipped = 0
        for row in data:
            if not isinstance(row, dict):
                skipped += 1
                continue

            name = str(row.get("name", "")).strip()
            measurement_unit = str(row.get("measurement_unit", "")).strip()
            if not name or not measurement_unit:
                skipped += 1
                continue

            unique_ingredients[(name, measurement_unit)] = Ingredient(
                name=name,
                measurement_unit=measurement_unit,
            )

        if not unique_ingredients:
            raise CommandError(f"В файле {source} не найдено корректных ингредиентов.")

        with transaction.atomic():
            count_before = Ingredient.objects.count()
            Ingredient.objects.bulk_create(
                list(unique_ingredients.values()),
                batch_size=500,
                ignore_conflicts=True,
            )
            count_after = Ingredient.objects.count()

        created = count_after - count_before
        already_existed = len(unique_ingredients) - created
        self.stdout.write(
            self.style.SUCCESS(
                "Загрузка ингредиентов завершена: "
                f"в файле — {len(data)}, "
                f"корректных уникальных — {len(unique_ingredients)}, "
                f"добавлено — {created}, "
                f"уже было в базе — {already_existed}, "
                f"пропущено — {skipped}."
            )
        )
