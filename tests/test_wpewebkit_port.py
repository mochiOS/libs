"""Resolve real WPE registry dependencies while keeping production publication disabled."""
from pathlib import Path
import json
import shutil
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import libs
import sdk_candidate
class WPEPort(unittest.TestCase):
    def test_standard_graph_builds_both_registered_ports_with_publication_held(self):
        catalog = libs.read_catalog(ROOT)
        ordered = libs.order(catalog)
        for name in ['mesa', 'epoxy', 'wpewebkit']:
            self.assertIn(name, libs.transitive_dependencies(catalog, 'webkit'))
            self.assertLess(ordered.index(name), ordered.index('webkit'))
        for name in ['wpewebkit', 'webkit']:
            self.assertTrue(catalog['libraries'][name]['publication_hold'])
        adapter = libs.recipe(ROOT, catalog['libraries']['webkit'])
        self.assertEqual(adapter['options']['MWK_BACKEND_SOURCES'], 'src/wpe_backend.cpp')
        self.assertEqual(len(adapter['executables']), 2)

    def test_official_archive_matches_the_reviewed_upstream_pin(self):
        record=json.loads((ROOT/'sources.lock.json').read_text())['sources']['wpewebkit']
        upstream=json.loads((ROOT/'engines/webkit/webkit.lock.json').read_text())
        self.assertEqual(record['archive'],{'url':upstream['url'],'sha256':upstream['sha256']})
        self.assertEqual(record['version'],upstream['version'])
if __name__=='__main__':unittest.main()
