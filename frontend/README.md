# Frontend — лабораторная №4

React, TypeScript, Material UI и React Router. Нужен запущенный backend на порту 8000.

```powershell
npm ci
npm run dev
```

Проверка типов и сборка: `npm run build`. Просмотр сборки: `npm run preview`.

Vite перенаправляет `/api` на backend как при разработке, так и при просмотре сборки. Вход восстанавливается через HttpOnly cookie. Страницы `/car`, `/photo` и `/history` защищены. Главная, вход и регистрация публичны.

Подробности и сценарии проверки находятся в [основном README](../README.md).
