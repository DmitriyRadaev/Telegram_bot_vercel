# Telegram-бот на Vercel

Версия Untitled-1.py для aiogram 3 + FastAPI. Исходный файл не изменён.
Логика меню и поиска сохранена. База данных для текущих функций не нужна.

## Текущее размещение

- Бот: https://t.me/Benefitssss_bot
- Production: https://telegram-bot-vercel-tawny-iota.vercel.app
- Webhook: https://telegram-bot-vercel-tawny-iota.vercel.app/api/webhook
- Проект Vercel: `telegram-bot-vercel`, аккаунт/команда `me-4f12`.

Токен и WEBHOOK_SECRET заданы как защищённые переменные Production в Vercel.
Публикация выполнена через CLI. Автодеплой из GitHub пока не подключён:
для него нужно добавить GitHub в Login Connections аккаунта Vercel,
затем подключить репозиторий в настройках Git проекта.

Чтобы опубликовать обновления из этой папки при сохранённом входе в Vercel:

```powershell
npx --yes vercel@latest deploy --prod --yes
```

При прежнем production-адресе и WEBHOOK_SECRET заново подключать webhook
после обновления кода не требуется.

## Размещение

1. Создайте GitHub-репозиторий и загрузите содержимое этой папки в его корень.
   Не загружайте исходный Untitled-1.py: в нём записан токен бота.
2. В Vercel: Add New → Project → импортируйте репозиторий.
   Framework Preset — FastAPI; Root Directory — папка с app.py.
   Если загружена эта папка целиком, укажите её как Root Directory.
3. В Environment Variables для Production добавьте:
   - BOT_TOKEN — токен существующего бота из BotFather.
   - WEBHOOK_SECRET — случайную строку из латинских букв, цифр, `_` и `-`.
     Её можно получить командой:
     `python -c "import secrets; print(secrets.token_urlsafe(32))"`
4. Нажмите Deploy. Откройте production-адрес проекта:
   должен появиться ответ `{"status":"ok"}`.
   Адрес webhook должен быть доступен Telegram без входа в Vercel
   (проверьте Deployment Protection для production).
5. Остановите старый запуск Untitled-1.py на компьютере.
6. Один раз на компьютере выполните из этой папки:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe setup_webhook.py
   ```

   Введите production-адрес Vercel, BOT_TOKEN и тот же WEBHOOK_SECRET.
   Скрипт подключает существующего бота к новому бэкенду.
7. Отправьте боту `/start`, нажмите кнопку и проверьте поиск по сообщению.
   После этого компьютер можно выключить.

После изменения переменных Vercel нужен Redeploy. При смене домена или
WEBHOOK_SECRET повторите регистрацию webhook. Для обычного обновления кода
при прежнем домене повторять её не требуется.

## Проверка и ограничения

- Логи ошибок: Vercel → проект → Logs.
- Неверный WEBHOOK_SECRET возвращает 403; отсутствующие настройки — 503.
- Обработчик ожидает завершения отправки ответа, а не запускает фоновый поток.
- Polling и webhook одновременно использовать нельзя.
- Telegram может повторить запрос при сетевой ошибке; текущий простой бот
  может в таком случае отправить повторный ответ. Для платежей или других
  операций с последствиями потребуется постоянное хранилище update_id.
- Материалы о льготах перенесены из исходника без проверки актуальности.

Документация:
- https://vercel.com/docs/frameworks/backend/fastapi
- https://docs.aiogram.dev/en/latest/dispatcher/webhook.html
- https://core.telegram.org/bots/api#setwebhook
