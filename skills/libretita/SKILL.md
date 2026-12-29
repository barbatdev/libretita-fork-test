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

3. Contá cuántas mediciones nuevas hay y mostralas con fecha y valor. Si son 0, ya estaba al día.

El historial queda en `~/Libretita/mediciones.csv`. Repetir no duplica ni borra. `-o` cambia el destino.

## Reglas

- Son datos de salud: no los subas ni los mandes a servicios externos sin pedido explícito.
- Informá los valores tal como salen; no diagnostiques ni sugieras cambios de tratamiento.
- No envíes otros comandos al medidor ni edites valores a mano.

## Si falla

- **No ve el medidor:** probar otro cable; muchos solo cargan. Funciona a través de un hub.
- **Lo ve pero no lo lee:** ponerlo en modo PC, o desenchufar y volver a conectar.
- **Es otro modelo:** ejecutar `libretita doctor` en lugar de `import`. El reporte no incluye datos personales y sirve para pedir soporte en el repo.
