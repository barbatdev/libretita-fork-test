# Roadmap

Libretita should let anyone connect a health meter, understand their readings and take them to a doctor. It should also let anyone help add a meter the maintainers do not own.

- **Wave 0: House in order.** A safe repository, ready for outside contributions.
- **Wave 1: Decide and lay foundations.** Prove that a minimal desktop app can read a real meter, then define the data and driver contracts.
- **Wave 2: Ingestion and persistence.** A desktop app to connect, review, save and back up, with an encrypted history on your own computer and CSV only when you export it.
- **Wave 3: An interface for everyone.** Clear history, trends and a sheet for the doctor, plus a web demo with invented readings.
- **Wave 4: Community devices.** Report or add a meter, with or without coding.
- **Wave 5: Plug in and done.** The desktop app saves new readings when the meter is connected, with signed installers. Power users get a new command line, which eventually replaces the Python one, and, later, a Docker installation.

Reading, storing and analyzing data is done by ordinary code, without AI. Analytics or prediction with AI may be discussed at a later stage, but it is not planned and would first require changing the [constitution](constitution.md).

The [coordination index](https://github.com/refactor-ia/libretita/issues/30) is the living source for order and readiness; if the two differ, follow the index. There are no promised dates or versions.
