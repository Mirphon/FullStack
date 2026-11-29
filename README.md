## Запуск

Нужны Python 3.12+, Node.js 22.12+ и PostgreSQL. Сначала выполните настройку из [backend/README.md](backend/README.md), создайте таблицы и запустите API. В другом терминале:

```powershell
cd frontend
npm ci
npm run dev
```

## Структура

- `backend/app/api/auth.py` — регистрация, вход, обновление токена, текущий пользователь и выход.
- `backend/app/security.py` — хеширование и выпуск JWT.
- `backend/app/api/dependencies.py` — проверка access token и сессии.
- `backend/app/models/session.py` — refresh-сессии в базе.
- `frontend/src/shared/api/client.ts` — HTTP-запросы, токен и повтор после обновления.
- `frontend/src/entities/user/AuthContext.tsx` — состояние пользователя и защита страниц.
- `frontend/src/entities/inspection/repository.ts` — работа истории с API.
