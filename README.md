# Libretita 📒

**Your health meters, written down for you.** Plug in your meter and its readings are saved to a simple file on your computer. No account, no cloud.

[Español](#español)

## Use it

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), connect your meter and run:

```bash
uvx --from git+https://github.com/refactor-ia/libretita libretita import
```

Readings are saved to `Libretita/mediciones.csv` in your home folder, which opens in Excel, Numbers or Google Sheets. Run it as often as you like: it only adds what's new and keeps readings the meter has since deleted.

For now it runs in the terminal, with messages in Spanish.

## Meters

| Meter | Measures | Connection | Status |
|---|---|---|---|
| VivaChek Ino (VGM01), mg/dL | Glucose | USB | Verified on macOS |

The mmol/L version of the Ino hasn't been tested and [may be read wrongly](docs/vivachek-ino.md).

Blood pressure monitors, oximeters and ketone meters are welcome. **Have one? [Help us add it](CONTRIBUTING.md)**; you don't need to code.

## Good to know

- Not a medical device. Don't use it to make treatment decisions, and check values against your meter's screen.
- Not affiliated with VivaChek or any other manufacturer.
- Your readings stay on your computer. The file is not encrypted.
- Libretita does not use AI to read or analyze your readings. The command shows only how many it saved and where; open the file yourself to see them.
- An AI assistant can run the command for you with [our skill](skills/libretita/SKILL.md) and sees how many were saved and where, never the values. Do not ask it to open the file, because its provider may receive your readings. If you copied the skill before this change, replace it: the old one, which says "mostralas con fecha y valor", makes the assistant open the file.
- Times come from the meter's own clock.

## Español

**Conectá tu medidor y se anota solo.** Libretita guarda tus mediciones en un archivo simple de tu computadora. Sin cuentas y sin nube.

1. Instalá [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Conectá el medidor con un cable USB **de datos** (algunos solo cargan) y fijate que la pantalla diga **PC**.
3. Ejecutá:

   ```bash
   uvx --from git+https://github.com/refactor-ia/libretita libretita import
   ```

Tus mediciones quedan en `Libretita/mediciones.csv`, dentro de tu carpeta personal, y se abren con Excel, Numbers o Google Sheets. Podés repetirlo cuando quieras: solo agrega lo nuevo.

Por ahora funciona con el **VivaChek Ino (VGM01) en mg/dL**, probado en macOS. ¿Tenés un tensiómetro, un oxímetro u otro medidor? [Ayudanos a sumarlo](https://github.com/refactor-ia/libretita/issues/new/choose); no hace falta programar.

**Libretita no usa IA para leer ni analizar tus mediciones.** El comando solo muestra cuántas guardó y dónde; para verlas, abrí vos el archivo. Un asistente de IA puede ejecutar el comando con [nuestra skill](skills/libretita/SKILL.md) y ve cuántas guardó y dónde, nunca los valores. No le pidas que abra el archivo, porque su proveedor puede recibir tus mediciones. Si copiaste la skill antes de este cambio, reemplazala: la anterior, que dice «mostralas con fecha y valor», hace que el asistente abra el archivo.

**No es un dispositivo médico** ni tiene relación con los fabricantes. No lo uses para decidir tratamientos y compará los valores con la pantalla de tu medidor.

## License

[MIT](LICENSE)

<a href="https://github.com/Gentleman-Programming/gentle-ai">
  <img width="220" src="https://raw.githubusercontent.com/Gentleman-Programming/gentle-ai/main/docs/assets/brand/built-with-gentle-ai.png" alt="Built with Gentle-AI">
</a>
