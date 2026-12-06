import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from recipes.models import Ingredient


class Command(BaseCommand):
    help = "Загружает справочник ингредиентов из data/ingredients.json"

    def add_arguments(self, parser):
        parser.add_argument("--file", dest="file_path", help="Путь к JSON-файлу")

    def handle(self, *args, **options):
        if options.get("file_path"):
            source = Path(options["file_path"])
        else:
            candidates = [
                Path("/data/ingredients.json"),
                settings.BASE_DIR.parent / "data" / "ingredients.json",
                settings.BASE_DIR.parent.parent / "data" / "ingredients.json",
            ]
            source = next((path for path in candidates if path.exists()), candidates[0])

        if not source.exists():
            raise CommandError(
                f"Файл ингредиентов не найден: {source}. Передайте путь через --file."
            )

        try:
            data = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise CommandError(f"Не удалось прочитать {source}: {error}") from error

        if not isinstance(data, list):
            raise CommandError("Ожидался JSON-массив ингредиентов.")

        created = 0
        existing = 0
        for row in data:
            name = str(row.get("name", "")).strip()
            unit = str(row.get("measurement_unit", "")).strip()
            if not name or not unit:
                continue
            _, was_created = Ingredient.objects.get_or_create(
                name=name,
                measurement_unit=unit,
            )
            if was_created:
                created += 1
            else:
                existing += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Ингредиенты загружены из {source}: добавлено {created}, уже было {existing}."
            )
        )
