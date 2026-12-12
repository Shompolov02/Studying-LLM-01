#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
trap 'echo "Ошибка в строке $LINENO" >&2' ERR
die() { echo "$*" >&2; exit 1; }
for cmd in docker curl python3; do command -v "$cmd" >/dev/null || die "Не найден $cmd"; done
docker info >/dev/null || die 'Нет доступа к Docker'
docker compose version >/dev/null
for file in ollama.tar open-webui.tar compose.yaml models/qwen2.5-1.5b-instruct-q4_k_m.gguf models/embeddinggemma-300m-q8_0.gguf modelfiles/Modelfile-qwen-1.5b modelfiles/Modelfile-embedding; do
  [[ -s "$file" ]] || die "Отсутствует или пуст: $file"
done
if [[ -f models/qwen2.5-3b-instruct-q4_k_m.gguf ]]; then
  [[ -s models/qwen2.5-3b-instruct-q4_k_m.gguf && -s modelfiles/Modelfile-qwen-3b ]] || die 'Неполный комплект 3B'
fi
docker compose config -q
for name in llm-ollama open-webui; do
  if docker container inspect "$name" >/dev/null 2>&1; then
    project=$(docker inspect -f '{{index .Config.Labels "com.docker.compose.project"}}' "$name")
    [[ "$project" == open-webui-rag ]] || die "Контейнер $name принадлежит другому проекту: $project. Остановите его штатно."
  fi
done
df -h .
docker load -i ollama.tar
docker load -i open-webui.tar
for tag in ollama/ollama:latest ghcr.io/open-webui/open-webui:main; do
  docker image inspect "$tag" >/dev/null || die "Нет тега $tag"
done
docker compose up -d --pull never ollama
ready=0
for ((i=0;i<120;i++)); do
  if curl --max-time 3 -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then ready=1; break; fi
  sleep 2
done
[[ $ready == 1 ]] || die 'Ollama не ответила; проверьте docker compose logs'
import_model() {
  local name=$1 file=$2
  if docker exec llm-ollama ollama show "$name" >/dev/null 2>&1; then
    echo "Уже зарегистрирована: $name"
  else
    docker exec llm-ollama ollama create "$name" -f "/modelfiles/$file"
  fi
}
import_model qwen-local:1.5b Modelfile-qwen-1.5b
import_model embeddinggemma-local:300m Modelfile-embedding
if [[ -s models/qwen2.5-3b-instruct-q4_k_m.gguf ]]; then import_model qwen-local:3b Modelfile-qwen-3b; fi
docker exec llm-ollama ollama list
curl --max-time 300 -fsS http://127.0.0.1:11434/api/embed -H 'Content-Type: application/json' -d '{"model":"embeddinggemma-local:300m","input":"Проверка локальных эмбеддингов"}' | python3 -c 'import json,sys; n=len(json.load(sys.stdin)["embeddings"][0]); print("Vector dimensions:",n); sys.exit(0 if n==768 else 1)'
curl --max-time 300 -fsS http://127.0.0.1:11434/api/chat -H 'Content-Type: application/json' -d '{"model":"qwen-local:1.5b","messages":[{"role":"user","content":"Ответь одним словом: привет"}],"stream":false,"options":{"num_predict":16}}' | python3 -c 'import json,sys; r=json.load(sys.stdin); assert r.get("done") and r["message"]["content"].strip(); print(r["message"]["content"])'
docker compose up -d --pull never open-webui
for ((i=0;i<120;i++)); do
  if docker exec open-webui python -c 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:8080/health",timeout=3).close()' >/dev/null 2>&1; then
    docker compose ps
    echo 'Готово. Откройте WebUI на порту 3000 и завершите настройки по README.md.'
    exit 0
  fi
  sleep 2
done
docker compose logs --tail 50 open-webui
die 'Open WebUI не ответил на health'
