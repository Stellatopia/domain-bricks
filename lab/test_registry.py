import tempfile
import unittest
from pathlib import Path
from registry import Registry
from validation import validate_definition

READ = dict(id='tool.read',type='lookup',attributes={'max_length':32})
SEARCH = dict(id='tool.search',type='search',attributes={'limit':5})


class Store(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'catalog.db'
        self.db=Registry(self.path)
        self.db.publish(READ,0)
        self.db.publish(SEARCH,0)

    def test_restart_filter(self):
        db=Registry(self.path)
        self.assertEqual(db.catalog('lookup'),[dict(READ,version=1)])
        self.assertEqual(db.catalog('search'),[dict(SEARCH,version=1)])

    def test_validation(self):
        for d in [dict(READ,id='../x'),dict(READ,extra=True),dict(READ,type='other'),
                  dict(READ,attributes={'max_length':33}),dict(SEARCH,attributes={'limit':False}),
                  dict(SEARCH,attributes={'limit':0}),dict(SEARCH,attributes={'max_length':5})]:
            with self.assertRaises(ValueError):
                validate_definition(d)
