# Working on this repository
Read the requested skill and config/machine.local.json (if supplied). Route staged scenes to s2fm-deadlock and replay capture to deadlock-reels. Never infer machine paths from historical examples.
Keep GPU work explicit and owned. No startup services, idle polling, desktop switching, global process kills or edits to the Steam installation for S2FM. Dolly's temporary mounts must restore through its own lifecycle.
Run scripts/validate_package.py and unit tests after changing helpers. Do not claim fresh-machine rendering from static checks. Do not commit machine.local.json, SDK/game files, credentials, weights, receipts or private chat exports.
