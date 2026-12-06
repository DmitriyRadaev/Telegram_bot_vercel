"""Offline regression tests. No real Telegram messages are sent."""
import copy
import os
import unittest
from unittest.mock import AsyncMock, patch

from aiogram import Bot
from aiogram.methods import SendMessage
from fastapi.testclient import TestClient

from app import app
from bot import card, category_keyboard, main_keyboard, search, short_query
from catalog import CATEGORIES, TOTAL_BENEFITS


class CatalogTests(unittest.TestCase):
    def test_complete_catalog_and_buttons(self):
        self.assertEqual(len(CATEGORIES), 15)
        self.assertGreater(TOTAL_BENEFITS, 75)
        self.assertEqual(len(CATEGORIES[0]["benefits"]), 9)
        keyboards = [main_keyboard()]
        for ci, cat in enumerate(CATEGORIES):
            keyboards.append(category_keyboard(ci))
            for bi, benefit in enumerate(cat["benefits"]):
                text, keyboard = card(ci, bi)
                self.assertIn(benefit["name"], text)
                self.assertIn(cat["name"], text)
                self.assertIn("Условия:", text)
                self.assertLess(len(text), 4096)
                keyboards.append(keyboard)
        for keyboard in keyboards:
            for row in keyboard.inline_keyboard:
                for button in row:
                    if button.callback_data:
                        self.assertLessEqual(len(button.callback_data.encode()), 64)

    def test_search_disambiguates_categories_and_understands_aliases(self):
        self.assertGreater(len(search("ЖКХ")), 8)
        self.assertTrue(all(ci == 0 for ci, _ in search("ЖКХ пенсионерам")))
        for query in ["маткапитал", "многодетные", "инвалидность", "проезд студентам",
                      "пособие по безработице", "ТСР", "донор", "сирота"]:
            with self.subTest(query=query):
                self.assertTrue(search(query))
        self.assertFalse(search(""))
        self.assertFalse(search("несуществующееслово"))
        self.assertLessEqual(len(short_query("я" * 100).encode()), 48)


class WebhookTests(unittest.TestCase):
    def test_routes_and_all_category_and_benefit_callbacks(self):
        headers = {"X-Telegram-Bot-Api-Secret-Token": "offline_secret"}
        message = {
            "message_id": 1, "date": 1700000000,
            "chat": {"id": 42, "type": "private"},
            "from": {"id": 42, "is_bot": False, "first_name": "Test"},
            "text": "/start", "entities": [{"type": "bot_command", "offset": 0, "length": 6}],
        }
        with patch.dict(os.environ, {"BOT_TOKEN": "", "WEBHOOK_SECRET": ""}):
            with TestClient(app) as client:
                health = client.get("/").json()
                self.assertEqual(health["version"], "2.0.0")
                self.assertEqual(health["benefits"], TOTAL_BENEFITS)
                self.assertEqual(client.post("/api/webhook", json={}).status_code, 503)
        with patch.dict(os.environ, {
            "BOT_TOKEN": "123456789:" + "A" * 35,  # deliberately synthetic test token
            "WEBHOOK_SECRET": "offline_secret",
        }), patch.object(Bot, "__call__", new_callable=AsyncMock, return_value=True) as send:
            with TestClient(app) as client:
                self.assertEqual(client.post("/api/webhook", json={}).status_code, 403)
                self.assertEqual(client.post("/api/webhook", headers=headers, json={}).status_code, 400)

                def post(update):
                    result = client.post("/api/webhook", headers=headers, json=update)
                    self.assertEqual(result.status_code, 200, result.text)
                    replies = [c.args[0] for c in send.call_args_list if isinstance(c.args[0], SendMessage)]
                    self.assertTrue(replies)
                    for reply in replies:
                        self.assertLess(len(reply.text), 4096)
                        if reply.reply_markup:
                            for row in reply.reply_markup.inline_keyboard:
                                for b in row:
                                    if b.callback_data:
                                        self.assertLessEqual(len(b.callback_data.encode()), 64)
                    latest = replies[-1]
                    send.reset_mock()
                    return latest

                for command in ["/start", "/menu", "/help", "/about", "/search", "/search ЖКХ"]:
                    msg = copy.deepcopy(message)
                    msg["text"] = command
                    msg["entities"][0]["length"] = len(command.split()[0])
                    reply = post({"update_id": 1, "message": msg})
                    if command == "/start":
                        self.assertIn("15", reply.text)

                for query in ["ЖКХ", "маткапитал", "проезд студентам", "<script>нет</script>"]:
                    msg = copy.deepcopy(message)
                    msg["text"] = query
                    msg.pop("entities")
                    reply = post({"update_id": 2, "message": msg})
                    self.assertNotIn("<script>", reply.text)

                callbacks = ["menu", "help", "about", "benefit:0", "benefit:8", "b:-1:0",
                             "b:0:999", "cat:999", "unknown", "s:1:ЖКХ", "s:-100:ЖКХ",
                             "s:999:ЖКХ"]
                for ci, cat in enumerate(CATEGORIES):
                    callbacks.append(f"cat:{ci}")
                    callbacks.extend(f"b:{ci}:{bi}" for bi in range(len(cat["benefits"])))
                for data in callbacks:
                    with self.subTest(callback=data):
                        post({"update_id": 3, "callback_query": {
                            "id": "offline", "from": message["from"], "chat_instance": "test",
                            "data": data, "message": message,
                        }})


if __name__ == "__main__":
    unittest.main()
