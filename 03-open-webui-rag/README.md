# 03. Локальный RAG: Ollama и Open WebUI

Продолжение [02-rag](../02-rag/README.md). Вместо собственного Python-клиента и отдельного Qdrant используется Open WebUI со встроенным векторным хранилищем. [Отчёт об экспериментах](REPORT.md).

## 1. Архитектура

```mermaid
flowchart TD
  U[Браузер] -->|HTTP 3000| W[Open WebUI]
  W -->|API 11434| O[Ollama]
  O --> Q[Qwen 1.5B или 3B]
  O --> E[EmbeddingGemma 300M]
  W --> V[(Векторное хранилище)]
  W --> D[(Том данных)]
  O --> M[(Том моделей)]
```

При индексации Open WebUI извлекает текст, делит его на чанки, передаёт их EmbeddingGemma и сохраняет векторы. При запросе выполняется поиск, найденный контекст подставляется в RAG Template, Qwen генерирует ответ. Размерность эмбеддинга на стенде — 768.

## 2. Требования

Linux x86_64 (на стенде Ubuntu), Bash, Docker Engine, Compose v2, curl, Python 3. На учебной ВМ первоначально было 7,8 ГиБ RAM, 4 vCPU, swap 4 ГиБ. Желательно выделить не менее 40–50 ГБ диска с учётом архивов, распакованных слоёв, GGUF и индексов. Реальная потребность зависит от версии образов. GPU не требуется. Для доступа с хоста использовался Bridged; NAT нужен лишь для предварительной подготовки, если требуется интернет.

## 3. Подготовка офлайн-комплекта

На машине с интернетом заранее получите образы и модели. Если Docker установлен:

```bash
docker pull --platform linux/amd64 ollama/ollama:latest
docker pull --platform linux/amd64 ghcr.io/open-webui/open-webui:main
docker save -o ollama.tar ollama/ollama:latest
docker save -o open-webui.tar ghcr.io/open-webui/open-webui:main
```

Альтернатива без Docker на Windows — Crane (PowerShell):

```powershell
.\crane.exe pull --platform linux/amd64 ollama/ollama:latest ollama.tar
.\crane.exe pull --platform linux/amd64 ghcr.io/open-webui/open-webui:main open-webui.tar
```

Перенесите файлы на целевую ВМ через SFTP/MobaXterm или физический носитель. На целевой машине ничего скачивать не требуется. Структура:

```text
03-open-webui-rag/
  deploy.sh
  compose.yaml
  ollama.tar
  open-webui.tar
  models/
    qwen2.5-1.5b-instruct-q4_k_m.gguf
    embeddinggemma-300m-q8_0.gguf
    qwen2.5-3b-instruct-q4_k_m.gguf  # необязательно
  modelfiles/
  prompts/
```

Теги main/latest изменяемы. Для повторяемости фиксируйте image ID, digest, версии приложений и sha256sum архивов/GGUF. В исследовании точные версии не сохранены. Не храните большие бинарные файлы в Git.

## 4. Автоматический запуск

```bash
cp .env.example .env
# При необходимости: WEBUI_BIND=<IP Bridged-интерфейса ВМ> в .env
sudo bash deploy.sh
```

Скрипт проверяет комплект, импортирует образы, запускает Ollama, регистрирует локальные модели, проверяет API и запускает WebUI. Повторный запуск не удаляет тома и пропускает существующие модели с тем же именем; для обновления модели используйте явный ollama create. При конфликте с контейнером прежнего проекта скрипт остановится. Сохраните резервные копии томов и остановите прежний проект его собственным compose down (без -v). Новый проект использует собственные тома, а не автоматически переносит старые данные. Скрипт не настраивает пользовательский аккаунт и все параметры RAG через закрытые API: шаги 6–7 выполняются в браузере.

Сеть internal: true ограничивает исходящий доступ контейнеров; опубликованный порт доступен через хост (проверить на своей версии Docker). OFFLINE_MODE и HF_HUB_OFFLINE дополнительно отключают интернет-зависимые функции, но сами по себе не являются сетевым барьером. По умолчанию WebUI привязан к localhost; можно использовать SSH-туннель: `ssh -L 3000:127.0.0.1:3000 user@VM_IP`. Для доступа с хоста по Bridged укажите конкретный IP ВМ в .env. Не публикуйте интерфейс в Интернет; HTTP не шифрует трафик.

## 5. Ручное развёртывание

Все команды выполняются в каталоге раздела; если пользователь не имеет доступа к Docker, добавьте sudo. Перед запуском подготовьте .env по предыдущему пункту.

```bash
df -h /
free -h
nproc
docker load -i ollama.tar
docker load -i open-webui.tar
docker image ls
docker compose config -q
docker compose up -d --pull never ollama
curl -fsS http://127.0.0.1:11434/api/tags
```

После успешного ответа API импортируйте модели:

```bash
docker exec llm-ollama ollama create qwen-local:1.5b -f /modelfiles/Modelfile-qwen-1.5b
docker exec llm-ollama ollama create embeddinggemma-local:300m -f /modelfiles/Modelfile-embedding
# Опционально, если файл 3B присутствует:
docker exec llm-ollama ollama create qwen-local:3b -f /modelfiles/Modelfile-qwen-3b
docker exec llm-ollama ollama list
```

Проверка генерации и эмбеддингов:

```bash
curl -fsS http://127.0.0.1:11434/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen-local:1.5b","messages":[{"role":"user","content":"Что такое RAG?"}],"stream":false}' | python3 -m json.tool --no-ensure-ascii
curl -fsS http://127.0.0.1:11434/api/embed \
  -H 'Content-Type: application/json' \
  -d '{"model":"embeddinggemma-local:300m","input":"Пьер Безухов — герой романа Война и мир."}' | python3 -c 'import json,sys; print(len(json.load(sys.stdin)["embeddings"][0]))'
docker compose up -d --pull never open-webui
docker compose ps
docker compose logs --tail 50 open-webui
```

Ожидаем размерность 768. Откройте http://localhost:3000 (через туннель) или http://VM_IP:3000 при соответствующей привязке. Первый пользователь становится администратором. Проверьте отсутствие открытой регистрации для посторонних.

## 6. Настройка моделей в интерфейсе

Профиль → Панель администратора → Настройки → Модели → редактировать Qwen → Расширенные параметры. Для обеих Qwen: Вызов функции = Устаревшие (Legacy), температура 0,1, num_ctx 8192, num_predict 256. EmbeddingGemma не предназначена для чата. Если возникает ошибка request exceeds context size, проверьте параметры, отключите ненужные инструменты, сравните прямой запрос /api/chat.

## 7. Настройка RAG

Профиль → Панель администратора → Настройки → Документы. Сохранённые в БД параметры могут иметь приоритет над переменными окружения. Проверьте всё вручную.

| Параметр | Базовая конфигурация |
|---|---|
| Механизм извлечения | По умолчанию |
| Разделитель | Символ |
| Размер фрагмента / перекрытие | 500 / 100 |
| Минимальный размер | 0 |
| OCR / обход встраивания | Выкл. |
| Движок / URL | Ollama / http://ollama:11434 |
| Модель | embeddinggemma-local:300m |
| Размер пакета | 1 |
| Асинхронная обработка | Выкл. |
| Параллельные запросы | 1, если доступно |
| Порог полного текста | 0 |
| Полный контекст | Выкл. |
| Top K | 3 |
| Гибридный поиск | Выкл. |
| Шаблон | prompts/rag-template-v1.txt |

В разделе Встраивание → Расширенные задайте префиксы (с пробелом на конце):
- Query: `task: search result | query: `
- Content: `title: none | text: `

При изменении модели эмбеддингов или префикса содержимого ранее созданные индексы необходимо пересоздать. Не сбрасывайте рабочую базу без резервной копии. Chroma явно указан в предоставленном compose; фактический тип хранилища исторического стенда отдельно не проверялся.

## 8. Индексация и тест

Рабочее пространство → Знания → + → «Война и мир». Загрузите локальный TXT UTF-8. Использованный файл содержал первые два тома (2 609 729 байт); для повторения берите тот же текст. После завершения откройте новый чат, выберите Qwen, подключите базу через #. Спросите: «С кем Пьер Безухов стрелялся на дуэли?» Сравните с чатом без базы. Нажмите на источник и проверьте фактический фрагмент, а не только ответ. Один источник может объединять несколько чанков.

Для экспериментов повторяйте одинаковые вопросы в новых чатах; меняйте по одному параметру. См. [REPORT.md](REPORT.md). Для отключения Query Generation и Follow Up Generation используйте Панель администратора → Настройки → Системная модель (названия зависят от версии). Для Hybrid Search: Документы → Поиск, Top K 5, Top K реранкера 5, вес BM25 0,5, порог 0, модель реранжирования пустая. При отсутствии локальной модели не включайте загрузку внешнего реранкера.

## 9. Мониторинг и диагностика

```bash
docker compose ps
docker stats --no-stream llm-ollama open-webui
docker logs -f --tail 20 llm-ollama
docker logs -f --tail 20 open-webui
docker exec llm-ollama ollama ps
docker logs --since 1h llm-ollama 2>&1 | grep 'POST.*"/api/embed"' | grep -Ec '\|[[:space:]]*200[[:space:]]*\|'
```

Последняя команда считает успешные запросы API, не фактические сохранённые векторы. При batch=1 и отсутствии других запросов это приблизительный счётчик обработки. Не перезапускайте стенд во время индексации. Ошибка invalid model name при импорте GGUF может быть следствием неверного регистра имени или пути; проверьте ls и FROM. При нехватке диска проверьте docker system df; не удаляйте тома. При медленной генерации снимайте prompt_eval_duration, eval_duration и числа токенов, проверяйте нагрузку и swap.

## 10. Остановка и сохранение данных

```bash
docker compose down
docker compose up -d --pull never
```

Тома сохраняются. Не используйте down -v, если нужны модели и знания. Резервное копирование томов делайте при остановленных сервисах. Для полного сетевого офлайна дополнительно проверяйте отсутствие внешней маршрутизации и используйте только доверенные локальные файлы.

## Ссылки

- https://docs.openwebui.com/
- https://docs.openwebui.com/reference/env-configuration/
- https://docs.ollama.com/modelfile
- https://docs.ollama.com/api
- https://ai.google.dev/gemma/docs/embeddinggemma
- https://github.com/google/go-containerregistry/tree/main/cmd/crane

Предоставленный скрипт — конфигурация на основе проведённой практики; его интеграционный запуск на чистой ВМ с конкретными архивами ещё требуется проверить.
