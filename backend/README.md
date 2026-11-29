# Backend — лабораторная №4

## Настройка PostgreSQL

Запустите PostgreSQL. В pgAdmin или psql от имени администратора создайте отдельную базу. Если роль `car_damage` уже есть после предыдущей работы, используйте её и выполните только создание базы.

```sql
CREATE USER car_damage WITH PASSWORD 'choose-your-password';
CREATE DATABASE car_damage_lab4 OWNER car_damage;
```

Команды выполняются из папки `backend`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

В `.env` укажите пароль PostgreSQL в `DB_PASSWORD`, а полученную случайную строку — в `JWT_SECRET`. Пустой ключ или ключ короче 32 символов не принимается. `.env` не включается в Git.

```powershell
.\.venv\Scripts\python.exe -m app.init_db
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Используйте новую базу `car_damage_lab4`: в ней добавлены `users.password_hash` и таблица `auth_sessions`. `create_all` создаёт отсутствующие таблицы, но не меняет структуру таблиц третьей работы. Существующие базы не удаляются и не изменяются автоматически.

Swagger: http://127.0.0.1:8000/docs. Выполните регистрацию или вход, скопируйте `access_token` из ответа в кнопку Authorize. Refresh token браузер получает через HttpOnly cookie. `/auth/refresh` и `/auth/logout` используют эту cookie автоматически.

## API

| Метод | Адрес | Доступ |
| --- | --- | --- |
| POST | `/api/auth/register` | Публичный; name, email, password; возвращает 201 |
| POST | `/api/auth/login` | Публичный; email, password |
| POST | `/api/auth/refresh` | По действующей refresh cookie |
| GET | `/api/auth/me` | По access token |
| POST | `/api/auth/logout` | Отзывает сессию из cookie, возвращает 204 |
| GET | `/api/users` | Только свой профиль в списке |
| GET, PUT, DELETE | `/api/users/{id}` | Только свой профиль |
| GET, POST | `/api/cars` | Только свои автомобили |
| GET, PUT, DELETE | `/api/cars/{id}` | Только свой автомобиль |
| GET, POST | `/api/inspections` | Только свои осмотры |
| GET, PUT, DELETE | `/api/inspections/{id}` | Только свой осмотр |

Публичное создание через `/api/users` удалено: аккаунт создаётся через `/api/auth/register`. PUT профиля принимает name и email. Хеш пароля никогда не выдаётся в ответах.

При создании и изменении автомобиля передаются `user_id`, `brand`, `model`, целочисленный `year`, необязательный `body`. `user_id` должен совпадать с текущим пользователем. Передать автомобиль другому пользователю нельзя.

Осмотр принимает `car_id`, `photo_name`, необязательный `notes`. Для нового и существующего осмотра проверяется владелец автомобиля. Разрешены имена JPG, JPEG, PNG и WebP. Передаётся имя, а не содержимое файла.

Списки автомобилей и осмотров поддерживают `offset` и `limit` (до 100). Фильтры `user_id` и `car_id` не позволяют получить чужие данные.

Ошибки: `401` — неверный вход или токен; `403` — чужой ресурс; `404` — ресурс отсутствует; `409` — конфликт почты; `422` — неправильные поля; `503` — ошибка базы данных.

## Тесты

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Тесты изолированы в SQLite в памяти и не подключаются к пользовательской базе PostgreSQL. Для проверки срока refresh token тест изменяет дату сессии в тестовой базе. Для проверки отзыва повторно отправляет сохранённую cookie после выхода.
