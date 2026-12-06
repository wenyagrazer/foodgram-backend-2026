from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from recipes.models import Ingredient, Recipe, RecipeIngredient

LEGACY_DEMO_PASSWORD = "FoodgramDemo123!"


DEMO_RECIPES = (
    {
        "email": "demo@foodgram.local",
        "username": "demo_user",
        "first_name": "Анна",
        "last_name": "Соколова",
        "name": "Тёплый салат с курицей и свежими овощами",
        "text": (
            "Сочный салат для лёгкого обеда: обжаренное куриное филе, свежие "
            "помидоры и огурцы заправляются оливковым маслом с чесноком и "
            "лимонным соком. Курицу сначала подрумяньте на горячей сковороде, "
            "дайте ей немного отдохнуть и нарежьте ломтиками. Овощи смешайте "
            "непосредственно перед подачей, чтобы они сохранили свежесть."
        ),
        "cooking_time": 25,
        "image": "recipe_01_chicken_salad.png",
        "ingredients": {
            "куриное филе": 300,
            "помидоры": 180,
            "огурцы": 150,
            "оливковое масло": 20,
            "чеснок": 5,
            "лимонный сок": 15,
        },
    },
    {
        "email": "chef@foodgram.local",
        "username": "demo_chef",
        "first_name": "Максим",
        "last_name": "Орлов",
        "name": "Спагетти с томатами и свежим базиликом",
        "text": (
            "Простая итальянская паста с ароматным томатным соусом. Прогрейте "
            "измельчённый чеснок в оливковом масле, добавьте нарезанные "
            "помидоры и тушите до густоты. Смешайте соус со спагетти, "
            "сваренными до состояния al dente, и завершите блюдо свежим "
            "базиликом. Подавайте сразу, пока соус остаётся сочным."
        ),
        "cooking_time": 30,
        "image": "recipe_02_tomato_pasta.png",
        "ingredients": {
            "спагетти": 180,
            "помидоры": 250,
            "чеснок": 8,
            "оливковое масло": 25,
            "базилик свежий": 12,
            "сыр твердый": 35,
        },
    },
    {
        "email": "elena@foodgram.local",
        "username": "elena_fish",
        "first_name": "Елена",
        "last_name": "Миронова",
        "name": "Рис с лососем и сливочным шпинатом",
        "text": (
            "Нежный ужин с рассыпчатым рисом и сочным лососем. Отварите рис "
            "до готовности, а шпинат быстро потушите со сливками. Филе лосося "
            "запеките или обжарьте до золотистой корочки, сбрызните лимонным "
            "соком и разберите на крупные кусочки. Выложите рыбу на рис, "
            "добавьте сливочный шпинат и немного свежего укропа."
        ),
        "cooking_time": 35,
        "image": "recipe_03_salmon_rice.png",
        "ingredients": {
            "рис": 160,
            "лосось": 250,
            "шпинат": 100,
            "сливки 20%": 100,
            "лимонный сок": 10,
            "укроп": 8,
        },
    },
    {
        "email": "igor@foodgram.local",
        "username": "igor_homechef",
        "first_name": "Игорь",
        "last_name": "Волков",
        "name": "Картофель, запечённый с шампиньонами",
        "text": (
            "Румяный картофель с грибами — сытное блюдо для семейного ужина. "
            "Нарежьте картофель крупными дольками, шампиньоны — пластинками, "
            "а лук — полукольцами. Перемешайте всё с чесноком и небольшим "
            "количеством масла, запекайте до мягкости картофеля и золотистой "
            "корочки. Подавайте со сметаной и рубленым укропом."
        ),
        "cooking_time": 45,
        "image": "recipe_04_baked_potatoes.png",
        "ingredients": {
            "картофель": 450,
            "шампиньоны": 200,
            "лук репчатый": 100,
            "чеснок": 6,
            "сметана": 70,
            "укроп": 10,
        },
    },
    {
        "email": "olga@foodgram.local",
        "username": "olga_syrniki",
        "first_name": "Ольга",
        "last_name": "Кузнецова",
        "name": "Банановые сырники с золотистой корочкой",
        "text": (
            "Мягкие сырники с естественной сладостью спелого банана. Разомните "
            "творог с бананом, добавьте яйцо и немного сахара, затем постепенно "
            "вмешайте муку. Сформируйте небольшие лепёшки и обжарьте на умеренном "
            "огне с двух сторон. Дайте сырникам немного остыть и подавайте со "
            "сметаной или натуральным йогуртом."
        ),
        "cooking_time": 25,
        "image": "recipe_05_banana_syrniki.png",
        "ingredients": {
            "творог": 300,
            "бананы": 120,
            "яйца куриные": 50,
            "мука": 45,
            "сахар": 15,
            "сметана": 60,
        },
    },
    {
        "email": "pavel@foodgram.local",
        "username": "pavel_breakfast",
        "first_name": "Павел",
        "last_name": "Зайцев",
        "name": "Овсяная каша с бананом, йогуртом и мёдом",
        "text": (
            "Уютный завтрак, который легко приготовить даже в будний день. "
            "Залейте овсяные хлопья молоком и варите на слабом огне, периодически "
            "помешивая. Когда каша станет кремовой, переложите её в миску, "
            "добавьте кружочки банана, ложку йогурта и немного мёда. Для более "
            "выразительного вкуса дайте каше постоять под крышкой пару минут."
        ),
        "cooking_time": 15,
        "image": "recipe_06_oatmeal.png",
        "ingredients": {
            "овсяные хлопья": 70,
            "молоко": 220,
            "бананы": 100,
            "йогурт": 60,
            "мед": 15,
        },
    },
    {
        "email": "marina@foodgram.local",
        "username": "marina_veggie",
        "first_name": "Марина",
        "last_name": "Белова",
        "name": "Овощное рагу с нутом и томатами",
        "text": (
            "Густое овощное рагу с нутом — полноценный вариант обеда без мяса. "
            "Обжарьте лук и морковь до мягкости, добавьте сладкий перец, "
            "помидоры и томатную пасту. Всыпьте заранее сваренный нут, влейте "
            "немного воды и тушите, пока овощи не станут мягкими, а соус — "
            "насыщенным. Перед подачей посыпьте свежей петрушкой."
        ),
        "cooking_time": 40,
        "image": "recipe_07_chickpea_stew.png",
        "ingredients": {
            "нут": 180,
            "перец болгарский": 120,
            "морковь": 100,
            "лук репчатый": 80,
            "помидоры": 200,
            "томатная паста": 30,
            "петрушка": 10,
        },
    },
    {
        "email": "daria@foodgram.local",
        "username": "daria_omelette",
        "first_name": "Дарья",
        "last_name": "Никитина",
        "name": "Омлет со шпинатом и тёртым сыром",
        "text": (
            "Воздушный омлет с зеленью и нежной сырной серединой. Взбейте яйца "
            "с молоком, слегка посолите и вылейте смесь на разогретую сковороду. "
            "Когда края начнут схватываться, распределите шпинат и тёртый сыр. "
            "Накройте крышкой и готовьте на небольшом огне, пока верх омлета "
            "не станет плотным, а сыр полностью не расплавится."
        ),
        "cooking_time": 15,
        "image": "recipe_08_spinach_omelette.png",
        "ingredients": {
            "яйца куриные": 150,
            "шпинат": 60,
            "сыр твердый": 45,
            "молоко": 40,
            "помидоры": 80,
        },
    },
    {
        "email": "sergey@foodgram.local",
        "username": "sergey_soup",
        "first_name": "Сергей",
        "last_name": "Громов",
        "name": "Ароматный суп из красной чечевицы",
        "text": (
            "Согревающий суп с мягкой текстурой и пряным овощным ароматом. "
            "Промойте чечевицу, добавьте её в кастрюлю с водой и доведите до "
            "кипения. Отдельно пассеруйте лук и морковь, вмешайте томатную пасту "
            "и переложите заправку в суп. Варите до мягкости чечевицы, добавьте "
            "чеснок и в конце посыпьте свежей петрушкой."
        ),
        "cooking_time": 35,
        "image": "recipe_09_lentil_soup.png",
        "ingredients": {
            "чечевица": 180,
            "морковь": 100,
            "лук репчатый": 90,
            "томатная паста": 25,
            "картофель": 150,
            "чеснок": 5,
            "петрушка": 10,
        },
    },
    {
        "email": "tatiana@foodgram.local",
        "username": "tatiana_bake",
        "first_name": "Татьяна",
        "last_name": "Романова",
        "name": "Творожная запеканка с клубникой",
        "text": (
            "Нежная запеканка с творожной основой и сочными кусочками клубники. "
            "Разотрите творог с яйцами, сахаром и йогуртом, затем добавьте "
            "манную крупу и оставьте массу на десять минут. Аккуратно вмешайте "
            "часть клубники, выложите в форму и распределите оставшиеся ягоды "
            "сверху. Выпекайте до упругой середины и золотистого края."
        ),
        "cooking_time": 50,
        "image": "recipe_10_cottage_cheese_bake.png",
        "ingredients": {
            "творог": 350,
            "клубника": 140,
            "яйца куриные": 100,
            "манная крупа": 35,
            "сахар": 35,
            "йогурт": 70,
        },
    },
)


class Command(BaseCommand):
    @transaction.atomic
    def handle(self, *args, **options):
        user_model = get_user_model()
        all_ingredient_names = {
            ingredient_name
            for recipe_data in DEMO_RECIPES
            for ingredient_name in recipe_data["ingredients"]
        }
        ingredients_by_name = {
            ingredient.name: ingredient
            for ingredient in Ingredient.objects.filter(name__in=all_ingredient_names)
        }
        missing_ingredients = sorted(all_ingredient_names - ingredients_by_name.keys())
        if missing_ingredients:
            raise CommandError(
                "Не найдены ингредиенты: "
                f"{', '.join(missing_ingredients)}. "
                "Сначала выполните load_ingredients."
            )

        images_dir = Path(__file__).resolve().parents[3] / "seed_media" / "recipes"
        created_users = 0
        created_recipes = 0
        updated_recipes = 0

        for recipe_data in DEMO_RECIPES:
            user, user_created = user_model.objects.get_or_create(
                email=recipe_data["email"],
                defaults={
                    "username": recipe_data["username"],
                    "first_name": recipe_data["first_name"],
                    "last_name": recipe_data["last_name"],
                },
            )
            if user_created:
                user.set_unusable_password()
                user.save(update_fields=["password"])
                created_users += 1
            else:
                if user.check_password(LEGACY_DEMO_PASSWORD):
                    user.set_unusable_password()
                    user.save(update_fields=["password"])

            user_fields_to_update = []
            for field in ("username", "first_name", "last_name"):
                expected_value = recipe_data[field]
                if getattr(user, field) != expected_value:
                    setattr(user, field, expected_value)
                    user_fields_to_update.append(field)
            if user_fields_to_update:
                user.save(update_fields=user_fields_to_update)

            recipe = Recipe.objects.filter(
                author=user,
                name=recipe_data["name"],
            ).first()
            if recipe is None:
                recipe = (
                    Recipe.objects.filter(
                        author=user,
                        name__startswith="Демо-рецепт:",
                    )
                    .order_by("id")
                    .first()
                )

            recipe_created = recipe is None
            if recipe_created:
                recipe = Recipe.objects.create(
                    author=user,
                    name=recipe_data["name"],
                    text=recipe_data["text"],
                    cooking_time=recipe_data["cooking_time"],
                )
                created_recipes += 1
            else:
                recipe.name = recipe_data["name"]
                recipe.text = recipe_data["text"]
                recipe.cooking_time = recipe_data["cooking_time"]
                recipe.save(update_fields=["name", "text", "cooking_time"])
                updated_recipes += 1

            image_path = images_dir / recipe_data["image"]
            if not image_path.is_file():
                raise CommandError(f"Не найден файл обложки рецепта: {image_path}")
            if not recipe.image or not recipe.image.storage.exists(recipe.image.name):
                with image_path.open("rb") as image_file:
                    recipe.image.save(image_path.name, File(image_file), save=True)

            expected_ingredient_ids = []
            for ingredient_name, amount in recipe_data["ingredients"].items():
                ingredient = ingredients_by_name[ingredient_name]
                expected_ingredient_ids.append(ingredient.id)
                RecipeIngredient.objects.update_or_create(
                    recipe=recipe,
                    ingredient=ingredient,
                    defaults={"amount": amount},
                )

            RecipeIngredient.objects.filter(recipe=recipe).exclude(
                ingredient_id__in=expected_ingredient_ids
            ).delete()
