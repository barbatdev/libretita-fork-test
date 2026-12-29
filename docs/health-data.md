# Keeping health data out of the repository

Real readings, serial numbers and captures never belong here. A check looks at every version of every file, including files deleted in a later commit.

Run it before you push, after committing:

```bash
python3 .github/scripts/check_health_data.py
```

## If it finds something

**It is real.** Do not push, and do not paste it into an issue. Remove it from your commits, not only from the latest one. If you already pushed it, [report it privately](https://github.com/refactor-ia/libretita/security/advisories/new) without copying the data: closing a pull request does not erase it.

**It is invented.** Write the word `synthetic` in one of the first five lines of the file, and change the commit that added it: a later commit does not fix the earlier version. Only do this for data made up from scratch; editing a real capture does not count. Exported histories are never accepted, so build them inside the test instead. Git ignores capture files, so add a marked one with `git add -f`.

**It is a false alarm.** Open an issue that names the file and the message, not the content.

## What it cannot see

The output shows file names, so never put a serial number or a person's name in one. A pull request is checked with the script from `main`, but it can still edit the workflow, so changes under `.github/` need a careful review.

It does not understand screenshots, compressed files, serial numbers in free text or meters it does not know. The `synthetic` marker covers the whole file, so check any new data added to a marked file. Commits removed by a force push may stay on GitHub, but the check no longer sees them. Passing does not prove that a file is anonymous, so a person still has to look.
