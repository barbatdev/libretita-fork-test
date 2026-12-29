# Keeping health data out of the repository

Real readings, serial numbers and captures never belong here. A check looks at every version of every file, including files deleted in a later commit.

Run it before you push, after committing:

```bash
python3 .github/scripts/check_health_data.py
```

## If it finds something

**It is real.** Do not push, and do not paste it into an issue. Remove it from your commits, not only from the latest one. If you already pushed it, [report it privately](https://github.com/refactor-ia/libretita/security/advisories/new) without copying the data: closing a pull request does not erase it.

**It is invented.** Write `synthetic` in one of the first five lines of the file. Only do this for data made up from scratch; editing a real capture does not count. Exported histories are never accepted, so build them inside the test instead.

**It is a false alarm.** Open an issue that names the file and the message, not the content.

## What it cannot see

It does not understand screenshots, compressed files, serial numbers in free text or meters it does not know. Passing does not prove that a file is anonymous, so a person still has to look.
