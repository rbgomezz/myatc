# My ATC

Aplicación de escritorio en Python (`PySide6`) pensada como interfaz de gestión y simulación de comunicaciones ATC para X-Plane.

Permite visualizar una tabla de frecuencias, gestionar dos radios VHF (activa/en espera y conmutación entre ambas), mostrar acciones según el tipo de frecuencia seleccionada, consultar un registro de comunicaciones y abrir una ventana de ajustes.

## Estado actual

Proyecto personal en desarrollo y fase de pruebas. Actualmente utiliza frecuencias de prueba definidas en `TEST_FREQS`.

## Requisitos

* Python 3.10 o superior (`str | None`)
* `PySide6`

## Uso básico

1. Instala la dependencia:

   ```bash
   pip install PySide6
   ```
2. Ejecuta la aplicación:

   ```bash
   python main.py
   ```

## Estructura básica del proyecto

* `main.py`: ventana principal (`MainWindow`), tabla de frecuencias, conexión entre radios/acciones y utilidades de interfaz.
* `ui/`: componentes de la interfaz gráfica.
  * `actions.py`: panel de acciones según el tipo de frecuencia (`ActionsUI`).
  * `comms.py`: controles de las radios VHF (`commUI`).
  * `log.py`: registro de comunicaciones (`LogUI`).
  * `settings.py`: ventana de ajustes (`SettingsWindow`).
