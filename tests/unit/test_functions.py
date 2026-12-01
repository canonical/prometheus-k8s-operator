# Copyright 2022 Canonical Ltd.
# See LICENSE file for licensing details.

import copy
import unittest

import deepdiff
from charms.prometheus_k8s.v0.prometheus_scrape import _dedupe_job_names


class TestFunctions(unittest.TestCase):
    def test_dedupe_job_names(self):
        jobs = [
            {
                "job_name": "job0",
                "static_configs": [{"targets": ["localhost:9090"]}],
                "scrape_interval": "5s",
            },
            {
                "job_name": "job0",
                "static_configs": [{"targets": ["localhost:9090"]}],
                "scrape_interval": "5s",
            },
            {
                "job_name": "job1",
                "static_configs": [{"targets": ["localhost:9090"]}],
                "scrape_interval": "5s",
            },
            {
                "job_name": "job0",
                "static_configs": [{"targets": ["localhost:9090"]}],
                "scrape_interval": "10s",
            },
            {
                "job_name": "job0",
                "static_configs": [{"targets": ["localhost:9091"]}],
                "scrape_interval": "5s",
            },
        ]
        jobs_original = copy.deepcopy(jobs)
        expected = [
            {
                "job_name": "job0_9678a0e95d783e70f38588762d71c016c6ab008669a696d453049f9f0af4623d",
                "scrape_interval": "5s",
                "static_configs": [{"targets": ["localhost:9090"]}],
            },
            {
                "job_name": "job0_cb103bbba6a9a535e1704dd94c662e3d93c1f6ce84cdfb8f810de5c97f0e4f6d",
                "scrape_interval": "10s",
                "static_configs": [{"targets": ["localhost:9090"]}],
            },
            {
                "job_name": "job0_fbfa1a15d404c807af4fcb6d1af03027b0a777b173b9ba40ced9ec5e1f360019",
                "scrape_interval": "5s",
                "static_configs": [{"targets": ["localhost:9091"]}],
            },
            {
                "job_name": "job1",
                "scrape_interval": "5s",
                "static_configs": [{"targets": ["localhost:9090"]}],
            },
        ]
        self.assertTrue(len(deepdiff.DeepDiff(_dedupe_job_names(jobs), expected)) == 0)
        # Make sure the function does not modify its argument
        self.assertEqual(jobs, jobs_original)

    def test_dedupe_job_names_ignores_dict_key_order(self):
        """Identical jobs must hash the same however their keys happen to be ordered.

        The hash is appended to duplicate job names, so if it depended on dict key
        order, the same job could be named differently between hooks and churn the
        rendered config.
        """
        job_a = {
            "job_name": "job0",
            "static_configs": [{"targets": ["localhost:9090"]}],
            "scrape_interval": "5s",
        }
        job_b = {
            "scrape_interval": "5s",
            "job_name": "job0",
            "static_configs": [{"targets": ["localhost:9090"]}],
        }

        result = _dedupe_job_names([job_a, job_b])

        # THEN the two same-content jobs collapse into one, with a stable name
        self.assertEqual(len(result), 1)
        self.assertTrue(result[0]["job_name"].startswith("job0_"))
        self.assertEqual(result, _dedupe_job_names([job_b, job_a]))
