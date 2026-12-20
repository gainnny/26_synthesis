# Submission exclusions

Exclude all local browser profiles under `experiment/raw/chrome-profile-*/`. These directories contain browser state such as Cookies, Login Data, History, preferences, caches and session files. They remain in place as required; `.gitignore` now excludes them from future Git tracking. Before packaging, verify the archive/file selection excludes these directories. Do not copy them into a submission bundle.
