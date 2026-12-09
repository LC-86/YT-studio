import contextlib
import io
import json
import unittest
from unittest.mock import patch

import analytics
import youtube_api


class AnalyticsTest(unittest.TestCase):
    def test_weekly_report_uses_content_types_and_local_publication_date(self):
        with patch("analytics.yt.YouTube") as factory, patch("analytics.secret_dir"), contextlib.redirect_stdout(io.StringIO()) as output:
            api = factory.return_value
            api.granted_scopes.return_value = list(youtube_api.SCOPES)
            api.get.side_effect = [
                {"items": [{"id": analytics.CHANNEL_ID, "snippet": {"title": "Ray Chui"},
                            "statistics": {"subscriberCount": "21"}}]},
                {"items": [{"id": "-4HO6ZOc1dg", "snippet": {"channelId": analytics.CHANNEL_ID,
                            "publishedAt": "2026-11-02T01:00:00Z"}, "status": {"privacyStatus": "public"}},
                           {"id": "thaRy7NHyN8", "snippet": {"channelId": analytics.CHANNEL_ID,
                            "publishedAt": "2026-12-01T01:00:00Z"}, "status": {"privacyStatus": "public"}}]},
            ]
            api.report.side_effect = [
                [{"creatorContentType": "SHORTS", "estimatedMinutesWatched": 6000},
                 {"creatorContentType": "VIDEO_ON_DEMAND", "estimatedMinutesWatched": 120}],
                [{"creatorContentType": "SHORTS", "views": 300}],
                [{"day": "2026-12-05", "views": 1}],
                [{"views": 40}],
            ]
            code = analytics.main(["--end-date", "2026-12-07", "--video-ids=-4HO6ZOc1dg,thaRy7NHyN8"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["channel"]["subscriberCount"], 21)
        self.assertEqual(result["longVideoWatchHours12Months"],
                         {"startDate": "2025-12-08", "endDate": "2026-12-07", "hours": 2})
        self.assertEqual(result["shortsViews90Days"],
                         {"startDate": "2026-09-09", "endDate": "2026-12-07", "views": 300})
        complete, pending = result["videoViewsFirst28Days"]
        self.assertEqual(complete, {"videoId": "-4HO6ZOc1dg", "startDate": "2026-11-01",
                                    "endDate": "2026-11-28", "views": 40})
        self.assertIsNone(pending["views"])
        api.report.assert_called_with(ids=f"channel=={analytics.CHANNEL_ID}", startDate="2026-11-01",
                                      endDate="2026-11-28", metrics="views", filters="video==-4HO6ZOc1dg")
