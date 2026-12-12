import unittest

from sim.data import REGIONS
from sim.geography import load_regions
from sim.site_regions import (
    PROVISIONAL_SITES,
    SITE_REGION_BASIS,
    SITE_TO_STRATEGIC_REGION,
    STRATEGIC_REGION_ANCHORS,
    validate_site_region_adapter,
)


class TestSiteStrategicRegionAdapter(unittest.TestCase):
    def test_crosswalk_covers_both_source_inventories(self):
        sites, _ = load_regions()
        self.assertEqual(set(SITE_TO_STRATEGIC_REGION), {site["name"] for site in sites})
        self.assertEqual(set(SITE_TO_STRATEGIC_REGION.values()), {region["id"] for region in REGIONS})
        validate_site_region_adapter(sites)

    def test_each_strategic_region_has_its_named_site_anchor(self):
        self.assertEqual(set(STRATEGIC_REGION_ANCHORS), {region["id"] for region in REGIONS})
        for region_id, site_name in STRATEGIC_REGION_ANCHORS.items():
            self.assertEqual(SITE_TO_STRATEGIC_REGION[site_name], region_id)
            self.assertNotIn(site_name, PROVISIONAL_SITES)

    def test_only_name_keys_are_used_and_provisional_set_is_explicit(self):
        # Appending a site cannot renumber existing keys or accidentally imply certainty.
        self.assertIn("Primm", SITE_TO_STRATEGIC_REGION)
        self.assertNotIn("0", SITE_TO_STRATEGIC_REGION)
        self.assertEqual(len(SITE_TO_STRATEGIC_REGION), 61)
        self.assertEqual(len(PROVISIONAL_SITES), 51)
        self.assertEqual(set(SITE_TO_STRATEGIC_REGION) - PROVISIONAL_SITES,
                         set(STRATEGIC_REGION_ANCHORS.values()))
        self.assertEqual(set(SITE_REGION_BASIS.values()), {"anchor", "provisional"})
        for site_name, basis in SITE_REGION_BASIS.items():
            self.assertEqual(site_name in PROVISIONAL_SITES, basis == "provisional")

    def test_validator_rejects_unassigned_or_extra_sites(self):
        sites, _ = load_regions()
        with self.assertRaisesRegex(ValueError, "unassigned=.*unknown_sites="):
            validate_site_region_adapter(sites[:-1])
        with self.assertRaisesRegex(ValueError, "unknown_sites=.*unknown_regions="):
            validate_site_region_adapter(sites + [{"name": "Not in the crosswalk"}])


if __name__ == "__main__":
    unittest.main()
