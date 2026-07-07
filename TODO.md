# TODO

- [x] Cambiar `panel/index.html` para que apunte al backend FastAPI (en vez de LiveServer) usando una variable `API_BASE`.

- [x] Actualizar `panel/index.html`: `fetch('/chat')` -> `fetch(API_BASE + '/chat')` y `/history` -> `API_BASE + '/history'`.
- [ ] Guardar cambios y recargar LiveServer.
- [ ] Probar que ya no aparece 405 al enviar (POST /chat).


