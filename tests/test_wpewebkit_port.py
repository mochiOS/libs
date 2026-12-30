"""Check the WPE dependency graph and development release policy."""
from pathlib import Path
import json
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import libs
class WPEPort(unittest.TestCase):
    def test_standard_graph_includes_both_ports_in_the_approval_gated_release(self):
        catalog = libs.read_catalog(ROOT)
        ordered = libs.order(catalog)
        for name in ['mesa', 'epoxy', 'wpewebkit']:
            self.assertIn(name, libs.transitive_dependencies(catalog, 'webkit'))
            self.assertLess(ordered.index(name), ordered.index('webkit'))
        plan = libs.make_plan(ROOT)
        self.assertFalse(plan['sdk'].get('development_only'))
        for name in ['wpewebkit', 'webkit']:
            self.assertIn(name, ordered)
            self.assertNotIn(name, plan['publication_holds'])
        self.assertEqual(plan['sources']['wpewebkit'], plan['sources']['webkit'])
        adapter = libs.recipe(ROOT, catalog['libraries']['webkit'])
        self.assertEqual(adapter['options']['MWK_BACKEND_SOURCES'], 'src/wpe_backend.cpp')
        self.assertEqual(len(adapter['executables']), 2)

    def test_official_archive_matches_the_reviewed_upstream_pin(self):
        record=json.loads((ROOT/'sources.lock.json').read_text())['sources']['wpewebkit']
        upstream=json.loads((ROOT/'engines/webkit/webkit.lock.json').read_text())
        self.assertEqual(record['archive'],{'url':upstream['url'],'sha256':upstream['sha256']})
        self.assertEqual(record['version'],upstream['version'])


class MediaGraph(unittest.TestCase):
    def test_webkit_and_bootstrap_agree_on_media_backend(self):
        catalog = libs.read_catalog(ROOT)
        dependencies = libs.transitive_dependencies(catalog, 'wpewebkit')
        for name in ('gstreamer', 'aom', 'opus', 'vpx'):
            self.assertIn(name, dependencies)
        options = libs.recipe(ROOT, catalog['libraries']['wpewebkit'])['options']
        bootstrap = (ROOT / 'engines/webkit/cmake/bootstrap.cmake').read_text()
        for feature in ('ENABLE_VIDEO', 'ENABLE_MEDIA_SOURCE', 'USE_GSTREAMER', 'USE_GSTREAMER_FULL'):
            self.assertIs(options[feature], True)
            self.assertIn(f'set({feature} ON CACHE BOOL "" FORCE)', bootstrap)
        gst = libs.recipe(ROOT, catalog['libraries']['gstreamer'])
        self.assertIn('gstreamer-full-1.0', gst['pkg_config_modules'])
        self.assertEqual(gst['options']['gst-full-target-type'], 'shared_library')

if __name__=='__main__':unittest.main()
