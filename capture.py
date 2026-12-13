#
#       Copyright (C) 2014-
#       Sean Poyser (seanpoyser@gmail.com)
#
#  This Program is free software; you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation; either version 2, or (at your option)
#  any later version.
#
#  This Program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
#  GNU General Public License for more details.
#
#  You should have received a copy of the GNU General Public License
#  along with XBMC; see the file COPYING.  If not, write to
#  the Free Software Foundation, 675 Mass Ave, Cambridge, MA 02139, USA.
#  http://www.gnu.org/copyleft/gpl.html
#

import sys
import xbmc
import xbmcgui
import xbmcaddon
import os
import pickle
from shortlistitem import ShortlistItem
from video_metadata import capture_video_identity
from database import *

__addon__       = xbmcaddon.Addon(id='plugin.program.shortlist')

# if __name__ == '__main__':
def main():

    # Read info about the focused item BEFORE any dialog is shown, otherwise
    # the InfoLabels may refer to a different item than sys.listitem.
    is_folder = xbmc.getCondVisibility('ListItem.IsFolder')
    path = sys.listitem.getPath() or xbmc.getInfoLabel('ListItem.FilenameAndPath')
    media_type = xbmc.getInfoLabel('ListItem.DBType')

    lst = listDatabases()
    # xbmc.log( "; ".join(lst), xbmc.LOGNOTICE);

    dialog = xbmcgui.Dialog()
    ret = dialog.contextmenu(lst)

    if ret != -1:
        dbNice = lst[ret]
        dbName = dbNice.lower() + ".db"
        #xbmc.log( dbName, xbmc.LOGNOTICE);

        videoInfoTag = sys.listitem.getVideoInfoTag()

        item = ShortlistItem()
        item.filename = path
        item.isfolder = is_folder
        # item.filename = sys.listitem.getfilename()
        item.title = sys.listitem.getLabel()
        capture_video_identity(item, videoInfoTag, media_type, sys.listitem.getProperty('duration'))
        item.rating = videoInfoTag.getRating()
        item.year = videoInfoTag.getYear()
        item.plot = videoInfoTag.getPlot()
        item.plotoutline = videoInfoTag.getPlotOutline()
        item.thumb = sys.listitem.getArt( 'thumb' )
        item.poster = sys.listitem.getArt( 'poster' )
        item.fanart = sys.listitem.getArt( 'fanart' )
        item.banner = sys.listitem.getArt( 'banner' )
        item.clearart = sys.listitem.getArt( 'clearart' )
        item.clearlogo = sys.listitem.getArt( 'clearlogo' )
        item.landscape = sys.listitem.getArt( 'landscape' )
        item.icon = sys.listitem.getArt( 'icon' )

        result = addItemToDatabase( dbName, item )

        if result:
            message_id = 30015
        else:
            ret = dialog.contextmenu([
                __addon__.getLocalizedString(30018),
                __addon__.getLocalizedString(30019),
            ])
            if ret == 0:
                message_id = 30016
            elif ret == 1:
                deleteItemFromDatabase(dbName, item.filename)
                message_id = 30017
            else:
                return

        message = __addon__.getLocalizedString(message_id).format(
            item=item.title, shortlist=dbNice
        )
        dialog.notification(__addon__.getLocalizedString(30010), message)

main()
