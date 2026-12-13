# plugin.program.shortlist
A simple movie shortlist addon for KODI

Add movies from any place in KODI by selecting *Menu* and then *Add to Shortlist*, from there you will get a popup asking which list to add it to.

You can create new lists from the addon by selecting *Menu* and then *Add List*.

Features include:

- Multiple lists (e.g. Tonight, Funny, Favourites) with user defined names
- View lists using KODI standard movie views
- Sort by *Title*, *Duration*, *Year* and *Rating*
- *Playlist* order allows you to manually rearrange movies
- Adding movie to a list it's already in prompts you to *Keep or Delete*



## Saved lists and upgrade

Shortlist stores its lists as readable UTF-8 JSON in the `lists-v1` subfolder
of its Kodi add-on data directory. Each file contains the schema version and
the bookmarks in saved order. Paths in these files may be private; review
them before sharing a list.

The first time this version opens Shortlist, it copies valid legacy `.db`
lists into the new format. The original files stay unchanged in the parent
directory. If a list cannot be imported, Shortlist reports an error and leaves
the legacy files unchanged rather than starting with an empty list.

To go back to a previous Shortlist version, keep the original `.db` files.
A previous version sees the old snapshot, not edits made after conversion.
Keep a backup of both folders before changing files manually.
