import xbmcaddon
import xbmcgui
import xbmcvfs

from list_storage import ListStore, StorageError

__addon__ = xbmcaddon.Addon(id='plugin.program.shortlist')
_store = ListStore(xbmcvfs.translatePath(__addon__.getAddonInfo('profile')))


def _call(operation, *args):
    try:
        return operation(*args)
    except (StorageError, OSError, UnicodeError) as error:
        message = __addon__.getLocalizedString(30020)
        if isinstance(error, StorageError):
            message += '\n' + str(error)
        xbmcgui.Dialog().ok(__addon__.getAddonInfo('name'), message)
        raise SystemExit from None


def _missing_list():
    raise StorageError('This list no longer exists.')


def addItem( database, item ):
    # Append item
    # TODO: Check if already in database
    database.append( item )

def addItemToDatabase( dbName, item ):
    # Adds an item to the specified database
    database = getDatabaseByName( dbName )
    if database is None:
        _call(_missing_list)

    # Check if already in database and add
    exists = itemExists( database, item )
    if not exists:
        # Add to database
        database.append( item )

        # Save database again
        saveDatabaseByName( database, dbName )
        return True;

    return False

    # Store as most recently used database

def itemExists( database, item ):
    # Search database end return if item exists based on filename
    for i in database:
        if( i.filename == item.filename ):
            return True;

    return False;

def deleteItem( database, filename ):
    # Delete item based on filename
    for item in database:
        if( item.filename == filename ) :
            database.remove( item )
            break

def deleteItemFromDatabase( dbName, filename ):
    # Delete item based on filename from named database
    database = getDatabaseByName( dbName )
    if database is not None:
        deleteItem( database, filename )
        saveDatabaseByName( database, dbName )

def moveUp( database, filename ):
    # Moves an item earlier in the list
    for i in range(0, len( database ) ):
        item = database[i]
        if item.filename == filename:
            database.remove( item )
            database.insert( i-1, item )

def moveDown( database, filename ):
    # Moves an item later in the list
    for i in range(0, len( database ) ):
        item = database[i]
        if item.filename == filename and i<(len(database)-1):
            database.remove( item )
            database.insert( i+1, item )
            break

def moveToTop( database, filename ):
	# Move an item to the start of the list
	for i in range(0, len( database ) ):
		item = database[i]
		if item.filename == filename and i>0:
			database.remove( item )
			database.insert( 0, item )

def moveToBottom( database, filename ):
	# Move an item to the end of the list
	length = len( database )

	for i in range(0, length - 1 ):
		item = database[i]
		if item.filename == filename and i<(len(database)-1):
			database.remove( item )
			database.insert( length - 1, item )

def getDatabaseByName(name):
    return _call(_store.load, name)


def saveDatabaseByName(items, name):
    return _call(_store.save, name, items)


def listDatabases():
    return _call(_store.names)


def createList(name):
    return _call(_store.create, name)


def renameList(old, new):
    return _call(_store.rename, old, new)


def deleteList(name):
    return _call(_store.delete, name)
