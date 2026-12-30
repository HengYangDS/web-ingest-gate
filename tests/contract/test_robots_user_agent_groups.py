import unittest


class RobotsUserAgentGroupTests(unittest.TestCase):
    def test_a_substring_token_does_not_override_the_wildcard_group(self):
        from web_ingestion.policy import (
            evaluate_robots,
            parse_content_signals,
            parse_crawl_delay,
        )

        robots = (
            "User-agent: *\nDisallow: /\n\n"
            "User-agent: web\nDisallow:\nCrawl-delay: 9\nContent-Signal: ai-input=no\n"
        )
        decision = evaluate_robots(robots, "https://example.com/page")
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, "robots_disallow")
        self.assertIsNone(parse_crawl_delay(robots))
        self.assertEqual(parse_content_signals(robots), {})

    def test_an_ingest_substring_token_does_not_select_a_group(self):
        from web_ingestion.policy import evaluate_robots

        robots = "User-agent: ingest\nDisallow: /\n\nUser-agent: *\nDisallow:\n"
        self.assertTrue(evaluate_robots(robots, "https://example.com/page").allowed)

    def test_a_longer_token_containing_the_gate_token_is_not_the_gate_group(self):
        from web_ingestion.policy import evaluate_robots, parse_crawl_delay

        robots = (
            "User-agent: WebIngestGateBot\nDisallow: /\nCrawl-delay: 5\n\n"
            "User-agent: *\nDisallow:\n"
        )
        self.assertTrue(evaluate_robots(robots, "https://example.com/").allowed)
        self.assertIsNone(parse_crawl_delay(robots))

    def test_the_product_token_matches_case_insensitively(self):
        from web_ingestion.policy import evaluate_robots

        robots = "User-agent: *\nDisallow: /\n\nUser-agent: WEBINGESTGATE\nDisallow: /private\n"
        self.assertTrue(evaluate_robots(robots, "https://example.com/public").allowed)
        self.assertFalse(evaluate_robots(robots, "https://example.com/private/x").allowed)

    def test_crawl_delay_and_content_signal_come_from_the_exact_group(self):
        from web_ingestion.policy import parse_content_signals, parse_crawl_delay

        robots = (
            "User-agent: *\nCrawl-delay: 2\nContent-Signal: ai-input=yes\n\n"
            "User-agent: WebIngestGate\nCrawl-delay: 0.5\nContent-Signal: ai-input=no\n"
        )
        self.assertEqual(parse_crawl_delay(robots), 0.5)
        self.assertEqual(parse_content_signals(robots), {"ai-input": "no"})

    def test_groups_matching_the_product_token_are_merged(self):
        from web_ingestion.policy import evaluate_robots

        robots = (
            "User-agent: WebIngestGate\nDisallow: /a\n\n"
            "User-agent: other\nDisallow: /\n\n"
            "User-agent: webingestgate\nDisallow: /b\n"
        )
        self.assertFalse(evaluate_robots(robots, "https://example.com/a/x").allowed)
        self.assertFalse(evaluate_robots(robots, "https://example.com/b/x").allowed)
        self.assertTrue(evaluate_robots(robots, "https://example.com/c").allowed)

    def test_a_substring_group_before_the_token_group_does_not_decide(self):
        from web_ingestion.policy import evaluate_robots

        robots = "User-agent: web\nDisallow: /x\n\nUser-agent: WebIngestGate\nDisallow:\n"
        self.assertTrue(evaluate_robots(robots, "https://example.com/x").allowed)

    def test_the_full_user_agent_with_its_version_does_not_match(self):
        from web_ingestion.policy import evaluate_robots

        robots = "User-agent: WebIngestGate/1.0\nDisallow: /\n\nUser-agent: *\nDisallow:\n"
        self.assertTrue(evaluate_robots(robots, "https://example.com/x").allowed)

    def test_an_empty_user_agent_value_matches_no_group(self):
        from web_ingestion.policy import evaluate_robots

        robots = "User-agent:\nDisallow: /\n"
        self.assertTrue(evaluate_robots(robots, "https://example.com/x").allowed)

    def test_the_last_valid_crawl_delay_across_token_groups_wins(self):
        from web_ingestion.policy import parse_crawl_delay

        robots = (
            "User-agent: WebIngestGate\nCrawl-delay: 5\n\n"
            "User-agent: webingestgate\nCrawl-delay: 1\n"
        )
        self.assertEqual(parse_crawl_delay(robots), 1.0)

    def test_content_signal_merges_per_signal_across_token_groups(self):
        from web_ingestion.policy import parse_content_signals

        robots = (
            "User-agent: WebIngestGate\nContent-Signal: ai-input=no, ai-train=no\n\n"
            "User-agent: webingestgate\nContent-Signal: ai-input=yes\n"
        )
        self.assertEqual(parse_content_signals(robots), {"ai-input": "yes", "ai-train": "no"})

    def test_no_group_at_all_allows(self):
        from web_ingestion.policy import evaluate_robots

        self.assertTrue(evaluate_robots("", "https://example.com/x").allowed)


if __name__ == "__main__":
    unittest.main()
