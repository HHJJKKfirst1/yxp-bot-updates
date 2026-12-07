"""Dec 7 4th Anniversary / 189 new Baijia fates cloud rule pack (serial 12, v7)."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import unittest

from cloud_rules_contract import DEC07_CONTRACT, MAX_BYTES, checksum, validate_pack
from cloud_rules_notice_coverage import _review, balance_inventory
from cloud_rules_publisher import notice_effective_at

ROOT = Path(__file__).resolve().parents[1]
GID = '1851095567583348'


def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf8'))


class Dec07BaijiaUpdateTests(unittest.TestCase):
    def test_clock_before_abbreviated_month_effective_time_parses_strictly(self):
        notice = dict(
            date=int(datetime(2026, 12, 6, 3, 0, 57, tzinfo=timezone.utc).timestamp()),
            title='4th Anniversary Event Coming Soon',
            contents='[p]Hi everyone,[/p][p]Yi Xian will be update at 11:00 on Dec. 7 (UTC+8).[/p]',
        )
        self.assertEqual(notice_effective_at(notice), datetime.fromisoformat('2026-12-07T11:00:00+08:00'))
        # Ambiguous multiple timestamps or invalid clock must stay rejected.
        ambig = dict(notice, contents='update at 11:00 on Dec. 7 (UTC+8); update at 14:00 on Dec. 8 (UTC+8)')
        self.assertIsNone(notice_effective_at(ambig))
        bad_hour = dict(notice, contents='update at 25:00 on Dec. 7 (UTC+8)')
        self.assertIsNone(notice_effective_at(bad_hour))

    def test_dec07_serial12_pack_and_receipts_validate_under_size_limit(self):
        registry = load('registry.json')
        pack_path = ROOT / 'public/rules/2026.12.07.12.json'
        self.assertLessEqual(pack_path.stat().st_size, MAX_BYTES)
        pack = validate_pack(json.loads(pack_path.read_text(encoding='utf8')), registry)
        self.assertEqual((pack['revision'], pack['serial'], pack['engine_contract']),
                         ('2026.12.07.12', 12, DEC07_CONTRACT))
        self.assertEqual(len(pack['cards']), 78)
        self.assertEqual(len(pack['mechanism_cards']), 29)
        self.assertEqual(len(pack['fates']), 952)
        manifest = load('public/manifest.json')
        self.assertGreaterEqual(manifest['serial'], 12)
        if manifest['serial'] == 12:
            self.assertEqual(manifest['sha256'], checksum(pack))
            self.assertEqual(manifest['rules'], 'rules/2026.12.07.12.json')
            self.assertEqual(manifest['pending'], [])
            self.assertEqual(manifest['coverage_state'], 'reviewed')
        audit_path = ROOT / 'audits/2026-12-07-dec07-baijia-audit.json'
        audit = json.loads(audit_path.read_text(encoding='utf8'))
        audit_sha = hashlib.sha256(audit_path.read_bytes()).hexdigest()
        ledger = load('notice_coverage_reviews.json')
        entry = ledger['notices'][GID]
        self.assertEqual(entry['balance_sha256'], audit['balance_sha256'])
        self.assertEqual(len(entry['items']), 8)
        for item_id, rev in entry['items'].items():
            self.assertEqual(rev['engine_contract'], DEC07_CONTRACT)
            self.assertIn(audit_sha, rev['evidence_sha256'])
            inv = {'gid': GID, 'source': entry['source'], 'balance_sha256': entry['balance_sha256']}
            self.assertIsNotNone(_review(ledger, inv, {'item_id': item_id, 'item_sha256': rev['item_sha256']})[0])

    def test_dec07_season_mechanics_heading_extracts_all_items(self):
        notice = dict(
            gid=GID,
            title='4th Anniversary Event Coming Soon',
            date=1796526057,
            url=f'https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/{GID}',
            contents='[h2]1. Event[/h2][p]Sign in[/p]'
                     '[h2]2. Battle of Hundred Schools season mechanics updated:[/h2]'
                     '[p]Added over 160 new Immortal Fates.[/p]'
                     '[list][*][p]Ni Jue (exclusive fates)[/p][/*][/list]'
                     '[h2]3. UI improvement[/h2][p]Decorations[/p]',
        )
        inv = balance_inventory(notice)
        self.assertIsNone(inv['extraction_error'])
        self.assertEqual(len(inv['items']), 2)


if __name__ == '__main__':
    unittest.main()
