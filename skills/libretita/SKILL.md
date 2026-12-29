---
name: libretita
description: "Importa mediciones de medidores de salud conectados por USB (hoy, glucómetro VivaChek Ino) a un historial CSV local. Trigger: libretita, glucómetro, glucometer, vivachek, importar mediciones, medidas de glucosa, glucemia, bajar datos del medidor."
---

# Libretita: importar mediciones

1. Pedile al usuario que conecte el medidor y verifique que la pantalla diga **PC**. Si ya está conectado, no preguntes.
2. Ejecutá con un timeout mayor a 150 s. Espera al medidor hasta 2 minutos, no hagas polling:

   ```bash
   uvx --from git+https://github.com/refactor-ia/libretita libretita import
   ```

3. Informá solo cuántas mediciones nuevas hay y dónde quedó el archivo. Si son 0, ya estaba al día. Si el comando pide comparar valores con la pantalla, pasale ese pedido al usuario; no lo hagas vos.

El historial queda en `~/Libretita/mediciones.csv`. Repetir no duplica ni borra. `-o` cambia el destino.

## Reglas

- El script obtiene y guarda los datos; vos solo lo ejecutás. No abras, leas, resumas ni analices el historial: tu proveedor de IA recibiría datos de salud.
- Si el usuario te pide ver o analizar valores, explicale eso y dale la ruta para que lo abra en su planilla. No uses herramientas que muestren el contenido.
- No diagnostiques ni sugieras cambios de tratamiento.
- No envíes otros comandos al medidor ni edites valores a mano.

## Si falla

- **No ve el medidor:** probar otro cable; muchos solo cargan. Funciona a través de un hub.
- **Lo ve pero no lo lee:** ponerlo en modo PC, o desenchufar y volver a conectar.
- **Es otro modelo:** ejecutar el mismo comando con `doctor` en lugar de `import`. El reporte no incluye datos personales y sirve para pedir soporte en el repo.
