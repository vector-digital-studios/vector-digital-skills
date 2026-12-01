# Autorizar Google Calendar (una sola vez)

1. Crea o elige un proyecto en <https://console.cloud.google.com/projectselector2/home/dashboard>.
2. Activa **Google Calendar API** en <https://console.cloud.google.com/apis/library>.
3. En *Credenciales* crea un **ID de cliente OAuth** de tipo **Aplicación de escritorio** y descarga el JSON.
4. Si la app está en modo *Pruebas*, añade tu cuenta como usuario de prueba (*Público de la audiencia*).
5. Genera el token con el ámbito `https://www.googleapis.com/auth/calendar`. Con `google-auth-oauthlib`:

```python
from google_auth_oauthlib.flow import InstalledAppFlow
flujo = InstalledAppFlow.from_client_secrets_file("client_secret.json", ["https://www.googleapis.com/auth/calendar"])
creds = flujo.run_local_server(port=0)
open("token.json", "w", encoding="utf-8").write(creds.to_json())
```

6. Pasa esa ruta con `--token token.json`.

## Seguridad

- `client_secret.json` y `token.json` **no se suben a ningún repositorio**: añádelos a `.gitignore`. Quien tenga el
  token puede leer y escribir tu calendario.
- El token se refresca solo. Si Google responde `invalid_grant: Token has been expired or revoked`, repite el
  paso 5; no hay otra forma de recuperarlo.
- Para revocar el acceso: <https://myaccount.google.com/permissions>.
