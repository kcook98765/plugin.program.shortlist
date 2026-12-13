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

## Install

Download the `plugin.program.shortlist-0.0.12.zip` package when the release is
available. In Kodi, open **Add-ons → Add-on browser → Install from zip file**
and choose that ZIP. Use the installable release ZIP, not GitHub’s “Source
code” archive. When upgrading, install over your existing copy so Kodi keeps
your saved lists. Back up your profile first.

## Saved lists and upgrades

JSON storage starts with version 0.0.12.

Shortlist stores lists as readable UTF-8 JSON under
`special://profile/addon_data/plugin.program.shortlist/lists-v1/`. Each file
contains one list, in bookmark order. The files can include local paths and
private URLs, so review them before sharing.

- **Before upgrading:** Back up the whole
  `special://profile/addon_data/plugin.program.shortlist/` folder.
- **First run:** Open Shortlist normally. It copies existing lists into the
  new format and leaves the original `.db` files untouched. If an import
  fails, Shortlist shows an error and does not publish a partial set of lists.
- **Rolling back:** An older version reads the original `.db` files, not the
  new JSON. Changes made after conversion will not appear in the older
  version. Keep both sets of files if you might switch back.
