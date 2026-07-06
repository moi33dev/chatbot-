# TODO - Chatbot de atención al cliente (spaCy + FastAPI)

- [ ] Crear estructura del módulo `news_aggregator/chatbot/`.
- [ ] Implementar `intent_classifier.py` (reglas + spaCy para normalización + match por keywords).
- [ ] Implementar `chat_db.py` (SQLite: guardar y listar historial por `user_id`).
- [ ] Implementar `app_fastapi.py` (endpoint `POST /chat` y `GET /history`).
- [ ] Crear panel web independiente para el chatbot (HTML+JS) en `news_aggregator/chatbot/panel/`.
- [ ] Servir el panel desde FastAPI (StaticFiles) sin tocar el panel Flask de noticias.
- [ ] Actualizar `news_aggregator/requirements.txt` (fastapi, uvicorn, spacy).
- [ ] Verificar: levantar `uvicorn` y probar `/chat` y el panel con historial persistido.

