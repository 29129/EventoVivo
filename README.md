# EventoVivo

Prototipo local de agenda universitaria para gestionar talleres con cupos, lista de espera, acceso y encuesta. Proyecto 4 de Modelado Ágil de Software.

## Ejecución local

Se necesita Python 3.10 o posterior con Tkinter para la interfaz. La CI usa Python 3.12. El prototipo y las pruebas emplean la biblioteca estándar.

```powershell
python -m unittest -v
python app.py
```

En Windows también se puede usar `py`. Si el ejecutable no está en el `PATH`, sustituye `python` por `& 'ruta completa a python.exe'`. Comprueba Tkinter con `python -m tkinter` antes de abrir la aplicación.

## Recorrido de demostración

1. Selecciona el rol Organizador y pulsa **Cargar datos ficticios**.
2. Como P01 y P02, solicita una plaza en la primera sesión. Como P03, solicita otra y verifica que queda en espera, sin credencial.
3. P01 cancela. P03 vuelve a consultar su estado y obtiene el código.
4. En Organización, valida el código de P03 dos veces. La primera registra acceso y la segunda indica que ya estaba registrado. La asistencia queda en uno.
5. Valida un código ficticio desconocido y confirma que se rechaza sin aumentar la asistencia.

## Ramas y recuperación

- `main` contiene la versión estable. La rama `feature/HU05-devops` documenta el fallo controlado y su corrección.
- GitHub Actions prepara Python 3.12, valida la sintaxis y ejecuta `python -m unittest -v` en cambios y solicitudes de incorporación.
- Cierra la aplicación antes de copiar `demo.sqlite3`. Para volver a una versión estable, abre el código de esa revisión en otra carpeta, restaura allí una copia compatible de la base y repite las pruebas y el recorrido principal. Conserva la copia actual hasta comprobar la recuperación.

Las identidades son ficticias y los roles se seleccionan en la interfaz de demostración. Usa el prototipo localmente. La base de la demo, los entornos virtuales y los archivos de variables quedan fuera del repositorio. Para servicios futuros, guarda las credenciales solo como secretos del entorno.
