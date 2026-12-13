import ast
from pathlib import Path
import re
import runpy
from string import Formatter
import sys
from types import SimpleNamespace, ModuleType
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
LOCALES = ROOT / 'resources' / 'language'


def read_strings(locale):
    path = LOCALES / ('resource.language.' + locale) / 'strings.po'
    entries = re.findall(r'^msgctxt "#(\d+)"\nmsgid (.+)\nmsgstr (.+)$',
                         path.read_text(encoding='utf-8'), re.MULTILINE)
    keys = [int(key) for key, _, _ in entries]
    if len(keys) != len(set(keys)):
        raise AssertionError('Duplicate string IDs in ' + locale)
    return {int(key): ast.literal_eval(value) or ast.literal_eval(source)
            for key, source, value in entries}


class CaptureNotificationsTest(unittest.TestCase):
    def capture(self, added, choices, locale='en_gb', item_title='Film, "Part 2"'):
        localized = read_strings('en_gb')
        localized.update(read_strings(locale))
        dialog = Mock()
        dialog.contextmenu.side_effect = choices
        database = ModuleType('database')
        database.listDatabases = Mock(return_value=['Weekend'])
        database.addItemToDatabase = Mock(return_value=added)
        database.deleteItemFromDatabase = Mock()
        item = Mock()
        item.getPath.return_value = 'plugin://fixture/film'
        item.getLabel.return_value = item_title
        item.getProperty.return_value = ''
        modules = {
            'xbmc': SimpleNamespace(getCondVisibility=lambda condition: False,
                                    getInfoLabel=lambda label: ''),
            'xbmcgui': SimpleNamespace(Dialog=lambda: dialog),
            'xbmcaddon': SimpleNamespace(Addon=lambda **kwargs: SimpleNamespace(
                getLocalizedString=localized.__getitem__)),
            'database': database,
        }
        with patch.dict(sys.modules, modules), patch.object(sys, 'listitem', item, create=True):
            runpy.run_path(str(ROOT / 'capture.py'))
        return dialog, database

    def test_added_with_quotes_and_comma(self):
        dialog, db = self.capture(True, [0])
        dialog.notification.assert_called_once_with(
            'Shortlist', 'Added "Film, "Part 2"" to Weekend.')
        db.deleteItemFromDatabase.assert_not_called()

    def test_duplicate_keep_in_slovak(self):
        dialog, db = self.capture(False, [0, 0], 'sk_sk', 'Film')
        self.assertEqual(dialog.contextmenu.call_args.args[0], ['Ponechať', 'Odstrániť'])
        self.assertEqual(dialog.notification.call_args.args[1],
                         'Položka „Film“ zostala v zozname Weekend.')
        db.deleteItemFromDatabase.assert_not_called()

    def test_duplicate_remove_in_french(self):
        dialog, db = self.capture(False, [0, 1], 'fr_fr', 'Film')
        self.assertEqual(dialog.contextmenu.call_args.args[0], ['Conserver', 'Retirer'])
        self.assertEqual(dialog.notification.call_args.args[1],
                         '« Film » a été retiré de Weekend.')
        db.deleteItemFromDatabase.assert_called_once_with('weekend.db', 'plugin://fixture/film')

    def test_back_from_duplicate_menu_is_silent(self):
        dialog, db = self.capture(False, [0, -1])
        dialog.notification.assert_not_called()
        db.deleteItemFromDatabase.assert_not_called()

    def test_back_from_list_picker_is_silent(self):
        dialog, db = self.capture(True, [-1])
        dialog.notification.assert_not_called()
        db.addItemToDatabase.assert_not_called()

    def test_localized_templates_retain_both_named_fields(self):
        for locale in ('en_gb', 'fr_fr', 'sk_sk'):
            strings = read_strings(locale)
            for key in (30015, 30016, 30017):
                with self.subTest(locale=locale, key=key):
                    fields = [name for _, name, _, _ in Formatter().parse(strings[key]) if name]
                    self.assertCountEqual(fields, ['item', 'shortlist'])


if __name__ == '__main__':
    unittest.main()
