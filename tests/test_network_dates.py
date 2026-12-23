from io import BytesIO
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from network import feed_metadata

SIGNUPS = "sign_id,from_date,to_date\n221,20260907,20270103\n224,20270104,20270418\n"
CALENDAR = "service_id,start_date,end_date\nB,20270104,20270418\nA,20260907,20270103\nC,20260907,20270103\n"


def read(signups=SIGNUPS, calendar=CALENDAR, info=None):
    data = BytesIO()
    with ZipFile(data, "w") as archive:
        if info is not None:
            archive.writestr("feed_info.txt", info)
        archive.writestr("signup_periods.txt", signups)
        archive.writestr("calendar.txt", calendar)
    with ZipFile(data) as archive:
        return feed_metadata(archive)


class NetworkDates(unittest.TestCase):
    def test_merged_schedule_preserves_unreported_version(self):
        self.assertEqual(read(), {
            "feedStart": "2026-09-07", "feedEnd": "2027-04-18",
            "feedDateSource": "signup_periods.txt + calendar.txt", "feedVersion": None,
        })

    def test_publisher_feed_dates_take_precedence(self):
        info = "feed_start_date,feed_end_date,feed_version\n20260907,20270103,26SEP\n"
        self.assertEqual(read(info=info)["feedVersion"], "26SEP")
        self.assertEqual(read(info=info)["feedEnd"], "2027-01-03")
        for broken in ("", info.replace("20270103", "20260230"), info.replace("20270103", "20260401")):
            with self.assertRaises(ValueError):
                read(info=broken)

    def test_missing_period_gap_or_overlap_rejected(self):
        with self.assertRaises(ValueError):
            read(calendar=CALENDAR.split("B,")[0])
        for start in ("20270103", "20270105"):
            with self.assertRaises(ValueError):
                read(SIGNUPS.replace("20270104", start), CALENDAR.replace("20270104", start))
