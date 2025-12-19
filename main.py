import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.exceptions import TelegramBadRequest
import json
import os
import logging


BOT_TOKEN = "8522584638:AAHj_51lRxWAx1BHP1hP4VVS4hdhY1KIQr4"
QUESTIONS_CHAT_ID = "-4993093690"


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

DATA_FILE = "bot_data.json"


def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return {
        "questions": {},  # Хранит связь: message_id в группе -> user_id отправителя
        "question_counter": 1,  # Счетчик вопросов
        "group_info": {}  # Информация о группе
    }


# Сохранение данных в файл
def save_data(data):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"Ошибка сохранения данных: {e}")


# Инициализация данных
bot_data = load_data()


# Получение ID группы
@dp.message(Command("getid"))
async def get_id_handler(message: types.Message):
    chat_id = message.chat.id
    await message.answer(f"📋 ID этого чата: `{chat_id}`\n\n"
                         f"Тип чата: {message.chat.type}\n"
                         f"Название: {message.chat.title or 'Личный чат'}",
                         parse_mode="Markdown")

    # Если это группа/супергруппа
    if message.chat.id < 0:
        await message.answer("✅ Это отрицательный ID, подходит для группы вопросов!")
        await message.answer("⚠️ Скопируйте этот ID и вставьте в переменную QUESTIONS_CHAT_ID в коде бота")


# Проверка доступа бота к группе
async def check_bot_in_group():
    try:
        chat = await bot.get_chat(QUESTIONS_CHAT_ID)
        bot_data["group_info"] = {
            "title": chat.title,
            "username": chat.username,
            "type": chat.type
        }
        save_data(bot_data)
        logger.info(f"✅ Бот имеет доступ к группе: {chat.title}")
        return True
    except TelegramBadRequest as e:
        logger.error(f"❌ Ошибка доступа к группе: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ Неизвестная ошибка: {e}")
        return False


# Обработчик команды /start
@dp.message(Command("start"))
async def start_handler(message: types.Message):
    await message.answer(
        "👋 Привет! Я бот для вопросов и ответов.\n\n"
        "📝 Просто напишите мне свой вопрос, и я перешлю его в группу, "
        "где участники смогут на него ответить.\n\n"
        "📨 Ответы на ваши вопросы будут приходить от меня.\n\n"
        "ℹ️ Используйте /help для инструкции"
    )


# Обработчик команды /help
@dp.message(Command("help"))
async def help_handler(message: types.Message):
    await message.answer(
        "ℹ️ Как пользоваться ботом:\n\n"
        "1. Напишите мне свой вопрос в личных сообщениях\n"
        "2. Я перешлю его в группу вопросов\n"
        "3. Участники группы отвечают на ваше сообщение через reply\n"
        "4. Ответы будут приходить к вам от меня\n\n"
        "📋 Команды:\n"
        "• /start - приветствие\n"
        "• /help - эта инструкция\n"
        "• /myquestions - список ваших вопросов\n"
        "• /getid - получить ID чата (для настройки)\n\n"
        "🔄 Чтобы задать новый вопрос, просто напишите его мне!"
    )


# Обработчик команды /status (проверка состояния бота)
@dp.message(Command("status"))
async def status_handler(message: types.Message):
    # Проверяем, доступна ли группа
    group_accessible = await check_bot_in_group()

    if group_accessible and bot_data.get("group_info"):
        group_title = bot_data["group_info"].get("title", "Неизвестно")
        response = (
            f"✅ Бот работает нормально\n"
            f"📊 Статистика:\n"
            f"• Всего вопросов: {len(bot_data['questions'])}\n"
            f"• Следующий номер: #{bot_data['question_counter']}\n"
            f"• Группа вопросов: {group_title}"
        )
    else:
        response = (
            f"⚠️ Проблемы с настройкой:\n"
            f"• Бот не имеет доступа к группе вопросов\n"
            f"• Проверьте ID группы: {QUESTIONS_CHAT_ID}\n"
            f"• Убедитесь, что бот добавлен в группу\n\n"
            f"Используйте /getid в группе, чтобы получить правильный ID"
        )

    await message.answer(response)


# Обработчик вопросов от пользователей
@dp.message()
async def question_handler(message: types.Message):
    # Пропускаем команды
    if message.text and message.text.startswith('/'):
        return

    # Если сообщение из группы вопросов
    if str(message.chat.id) == QUESTIONS_CHAT_ID:
        await handle_group_reply(message)
        return

    # Если сообщение не из группы и не текст
    if not message.text or message.text.strip() == '':
        await message.answer("📎 Я принимаю только текстовые вопросы.")
        return

    # Проверяем доступ к группе перед отправкой
    if not await check_bot_in_group():
        await message.answer(
            "⚠️ Внимание! Бот не может отправить вопрос в группу.\n\n"
            "Причина: бот не добавлен в группу вопросов или у него нет прав.\n\n"
            "Пожалуйста, сообщите администратору:\n"
            f"1. Добавьте бота в группу\n"
            f"2. Дайте ему права администратора\n"
            f"3. Убедитесь, что ID группы правильный: {QUESTIONS_CHAT_ID}"
        )
        return

    # Отправляем вопрос в группу
    question_num = bot_data["question_counter"]

    try:
        sent_message = await bot.send_message(
            chat_id=QUESTIONS_CHAT_ID,
            text=f"❓ Вопрос #{question_num} (анонимно):\n\n"
                 f"{message.text}\n\n"
                 f"💭 Чтобы ответить, ответьте (reply) на это сообщение",
            parse_mode="HTML"
        )

        # Сохраняем связь
        bot_data["questions"][str(sent_message.message_id)] = {
            "user_id": message.from_user.id,
            "question_num": question_num,
            "question_text": message.text[:100]  # Сохраняем начало вопроса для отладки
        }
        bot_data["question_counter"] += 1
        save_data(bot_data)

        # Отправляем подтверждение пользователю
        await message.answer(
            f"✅ Ваш вопрос #{question_num} отправлен в группу!\n\n"
            f"📨 Ответы участников группы будут приходить вам сюда.\n\n"
            f"🔄 Чтобы задать новый вопрос, просто напишите его мне."
        )

        logger.info(f"Вопрос #{question_num} отправлен пользователем {message.from_user.id}")

    except TelegramBadRequest as e:
        logger.error(f"Ошибка отправки в группу: {e}")
        await message.answer(
            "❌ Не удалось отправить вопрос в группу.\n"
            "Возможно, у бота нет прав на отправку сообщений в эту группу.\n\n"
            "Проверьте:\n"
            "1. Бот добавлен в группу\n"
            "2. У бота есть права на отправку сообщений\n"
            "3. ID группы правильный"
        )
    except Exception as e:
        logger.error(f"Неизвестная ошибка: {e}")
        await message.answer("❌ Произошла неизвестная ошибка при отправке вопроса.")


# Обработчик ответов из группы вопросов
async def handle_group_reply(message: types.Message):
    # Пропускаем команды
    if message.text and message.text.startswith('/'):
        return

    # Проверяем, что это ответ на сообщение бота
    if not message.reply_to_message:
        return

    reply_to_id = str(message.reply_to_message.message_id)

    # Если отвечают на вопрос
    if reply_to_id in bot_data["questions"]:
        question_data = bot_data["questions"][reply_to_id]
        user_id = question_data["user_id"]
        question_num = question_data["question_num"]

        try:
            # Формируем ответ
            response_text = (
                f"📨 Ответ на ваш вопрос #{question_num}:\n\n"
                f"{message.text}\n\n"
                f"💬 Это ответ от участника группы."
            )

            # Отправляем ответ пользователю
            await bot.send_message(user_id, response_text)

            # Подтверждаем в группе
            confirmation = await message.reply(f"✅ Ответ отправлен автору вопроса #{question_num}!")

            # Удаляем подтверждение через 5 секунд (опционально)
            await asyncio.sleep(5)
            await confirmation.delete()

            logger.info(f"Ответ на вопрос #{question_num} отправлен пользователю {user_id}")

        except TelegramBadRequest as e:
            if "bot was blocked" in str(e).lower():
                await message.reply("❌ Не удалось отправить ответ: пользователь заблокировал бота.")
            else:
                await message.reply(f"❌ Ошибка отправки ответа: {e}")
        except Exception as e:
            logger.error(f"Ошибка отправки ответа: {e}")
            await message.reply("❌ Произошла ошибка при отправке ответа.")
    else:
        # Если отвечают не на вопрос
        pass  # Просто игнорируем


# Обработчик команды /myquestions (список своих вопросов)
@dp.message(Command("myquestions"))
async def my_questions_handler(message: types.Message):
    user_questions = []

    for msg_id, data in bot_data["questions"].items():
        if data["user_id"] == message.from_user.id:
            question_num = data["question_num"]
            preview = data.get("question_text", "Вопрос")[:50]
            user_questions.append(f"#{question_num}: {preview}...")

    if user_questions:
        questions_list = "\n".join(user_questions[:10])  # Ограничиваем 10 вопросами
        response = f"📋 Ваши вопросы (последние 10):\n\n{questions_list}"
        if len(user_questions) > 10:
            response += f"\n\n📄 Всего вопросов: {len(user_questions)}"
    else:
        response = "📭 У вас пока нет заданных вопросов."

    await message.answer(response)


async def main():
    print("🚀 Запуск бота...")
    print(f"🤖 ID бота: {BOT_TOKEN.split(':')[0]}")
    print(f"👥 ID группы вопросов: {QUESTIONS_CHAT_ID}")

    # Проверяем доступ к группе
    print("\n🔍 Проверка доступа к группе...")
    if await check_bot_in_group():
        print("✅ Бот имеет доступ к группе")
        if bot_data.get("group_info"):
            print(f"📌 Название группы: {bot_data['group_info'].get('title', 'Неизвестно')}")
    else:
        print("❌ Бот НЕ имеет доступа к группе!")
        print("⚠️ Перед использованием:")
        print(f"1. Добавьте бота в группу с ID: {QUESTIONS_CHAT_ID}")
        print("2. Дайте боту права администратора")
        print("3. Используйте /getid в группе для проверки ID")

    print(f"\n📊 Загружено вопросов: {len(bot_data['questions'])}")
    print("✅ Бот готов к работе!\n")
    print("📝 Доступные команды:")
    print("• /start - начать работу")
    print("• /help - помощь")
    print("• /status - состояние бота")
    print("• /getid - получить ID чата")
    print("• /myquestions - мои вопросы")

    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен")
    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")