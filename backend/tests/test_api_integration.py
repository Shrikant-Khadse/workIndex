import csv
import io
import json
import os
import unittest

from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError


BASE_URL = os.getenv(
    "FRESHERHIRE_API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

API_PREFIX = "/api/v1"


class FresherHireIntegrationTests(
    unittest.TestCase
):

    def request(
        self,
        path,
        params=None,
        body=None,
        expected_status=200
    ):

        url = BASE_URL + path

        if params:

            url += "?" + urlencode(params)

        headers = {
            "Accept": "application/json"
        }

        data = None

        if body is not None:

            data = json.dumps(
                body
            ).encode("utf-8")

            headers["Content-Type"] = (
                "application/json"
            )

        request = Request(
            url,

            data=data,

            headers=headers
        )

        try:

            with urlopen(
                request,
                timeout=60
            ) as response:

                status = response.status

                content = response.read()

                response_headers = response.headers

        except HTTPError as error:

            status = error.code

            content = error.read()

            response_headers = error.headers

        self.assertEqual(

            status,

            expected_status,

            msg=(
                f"Request: {url}\n"

                f"Expected: {expected_status}\n"

                f"Actual: {status}\n"

                f"Response: {content[:1000]}"
            )
        )

        return content, response_headers

    def get_json(
        self,
        path,
        params=None,
        expected_status=200
    ):

        content, _ = self.request(

            path,

            params=params,

            expected_status=expected_status
        )

        return json.loads(content)

    def post_json(
        self,
        path,
        body,
        expected_status=200
    ):

        content, _ = self.request(

            path,

            body=body,

            expected_status=expected_status
        )

        return json.loads(content)

    def get_csv(
        self,
        report_type,
        params=None
    ):

        content, headers = self.request(

            API_PREFIX
            + f"/reports/export/{report_type}",

            params=params
        )

        self.assertIn(

            "text/csv",

            headers.get("Content-Type", "")
        )

        self.assertTrue(

            content.startswith(
                b"\xef\xbb\xbf"
            )
        )

        rows = list(
            csv.DictReader(
                io.StringIO(
                    content.decode("utf-8-sig")
                )
            )
        )

        self.assertEqual(

            int(headers["X-Export-Rows"]),

            len(rows)
        )

        return rows

    # -------------------------------------------------
    # 01 - SYSTEM HEALTH
    # -------------------------------------------------

    def test_01_system_health(self):

        root = self.get_json("/")

        self.assertEqual(
            root["status"],
            "running"
        )

        health = self.get_json(
            API_PREFIX + "/health"
        )

        self.assertEqual(
            health["status"],
            "healthy"
        )

        self.assertEqual(
            health["database"],
            "connected"
        )

    # -------------------------------------------------
    # 02 - DASHBOARD KPIs
    # -------------------------------------------------

    def test_02_dashboard_kpis(self):

        result = self.get_json(
            API_PREFIX + "/dashboard/overview"
        )

        expected = {

            "total_jobs": 21123,

            "company_labels": 6944,

            "role_categories": 6,

            "locations": 42,

            "fresher_jobs": 1285,

            "early_career_jobs": 5814,

            "valid_salary_jobs": 2058,

            "remote_jobs": 2110,

            "hybrid_jobs": 1974,

            "onsite_jobs": 17039
        }

        for field, value in expected.items():

            with self.subTest(field=field):

                self.assertEqual(
                    result[field],
                    value
                )

        self.assertAlmostEqual(
            result["median_salary_lpa"],
            14.50,
            places=2
        )

    # -------------------------------------------------
    # 03 - GLOBAL FILTERS
    # -------------------------------------------------

    def test_03_global_filters(self):

        test_cases = [

            (
                {"career_stage": "fresher"},
                1285
            ),

            (
                {"role_id": 2},
                4451
            ),

            (
                {
                    "role_id": 2,
                    "career_stage": "fresher"
                },
                494
            ),

            (
                {
                    "career_stage": "fresher",
                    "work_mode": "Remote"
                },
                107
            ),

            (
                {"skill_id": 59},
                3740
            )
        ]

        for params, expected in test_cases:

            with self.subTest(params=params):

                result = self.get_json(

                    API_PREFIX
                    + "/dashboard/overview",

                    params=params
                )

                self.assertEqual(

                    result["total_jobs"],

                    expected
                )

    # -------------------------------------------------
    # 04 - FILTER OPTIONS
    # -------------------------------------------------

    def test_04_filter_options(self):

        result = self.get_json(
            API_PREFIX + "/filters/options"
        )

        self.assertEqual(
            len(result["roles"]),
            6
        )

        self.assertEqual(
            len(result["locations"]),
            42
        )

        self.assertEqual(
            len(result["work_modes"]),
            3
        )

        self.assertEqual(
            result["snapshot_start"],
            "2025-06-10"
        )

        skills = self.get_json(

            API_PREFIX + "/filters/skills",

            params={
                "search": "Python",
                "limit": 10
            }
        )

        python_skill = next(

            item for item in skills["items"]

            if item["label"] == "Python"
        )

        self.assertEqual(
            python_skill["value"],
            59
        )

        companies = self.get_json(

            API_PREFIX + "/filters/companies",

            params={
                "search": "Tata",
                "limit": 5
            }
        )

        self.assertTrue(

            any(

                item["value"] == 5919

                for item in companies["items"]
            )
        )

    # -------------------------------------------------
    # 05 - ROLE INTELLIGENCE
    # -------------------------------------------------

    def test_05_role_intelligence(self):

        result = self.get_json(
            API_PREFIX + "/roles/overview"
        )

        self.assertEqual(
            result["total_roles"],
            6
        )

        self.assertEqual(

            sum(
                row["total_jobs"]
                for row in result["roles"]
            ),

            21123
        )

        skills = self.get_json(

            API_PREFIX + "/roles/top-skills",

            params={

                "role_id": 2,

                "career_stage": "fresher",

                "top_n": 5
            }
        )

        self.assertEqual(
            len(skills),
            5
        )

        self.assertEqual(
            skills[0]["skill_name"],
            "Data Analysis"
        )

    # -------------------------------------------------
    # 06 - SKILL INTELLIGENCE
    # -------------------------------------------------

    def test_06_skill_intelligence(self):

        result = self.get_json(

            API_PREFIX + "/skills/overview",

            params={"top_n": 10}
        )

        self.assertEqual(
            result["unique_skills"],
            10631
        )

        self.assertEqual(
            result["skill_relationships"],
            160953
        )

        self.assertEqual(
            result["jobs_with_skills"],
            20636
        )

        self.assertEqual(
            result["skills"][0]["skill_name"],
            "Python"
        )

    # -------------------------------------------------
    # 07 - SKILL PAIRS
    # -------------------------------------------------

    def test_07_skill_pairs(self):

        result = self.get_json(

            API_PREFIX + "/skills/pairs",

            params={

                "top_n": 5,

                "sort_by": "demand"
            }
        )

        self.assertEqual(
            result["source"],
            "summary"
        )

        self.assertEqual(
            result["items"][0]["pair_jobs"],
            1051
        )

        filtered = self.get_json(

            API_PREFIX + "/skills/pairs",

            params={

                "role_id": 2,

                "career_stage": "fresher",

                "top_n": 5
            }
        )

        self.assertEqual(
            filtered["total_jobs"],
            494
        )

        self.assertEqual(
            filtered["source"],
            "dynamic"
        )

    # -------------------------------------------------
    # 08 - ROLE-WISE SKILL PAIRS
    # -------------------------------------------------

    def test_08_role_skill_pairs(self):

        result = self.get_json(

            API_PREFIX + "/skills/role-pairs"
        )

        self.assertEqual(
            result["total_roles"],
            6
        )

        self.assertEqual(
            len(result["items"]),
            60
        )

    # -------------------------------------------------
    # 09 - SALARY OVERVIEW
    # -------------------------------------------------

    def test_09_salary_overview(self):

        result = self.get_json(
            API_PREFIX + "/salary/overview"
        )

        self.assertEqual(
            result["valid_salary_jobs"],
            2058
        )

        self.assertAlmostEqual(
            result["average_salary_lpa"],
            15.73,
            places=2
        )

        self.assertEqual(

            sum(
                row["job_count"]

                for row in
                result["salary_band_distribution"]
            ),

            2058
        )

        self.assertEqual(

            sum(
                row["job_count"]

                for row in
                result["salary_status_distribution"]
            ),

            21123
        )

    # -------------------------------------------------
    # 10 - SALARY SAMPLE CONTROLS
    # -------------------------------------------------

    def test_10_salary_comparison(self):

        result = self.get_json(

            API_PREFIX + "/salary/comparison",

            params={
                "group_by": "role"
            }
        )

        self.assertEqual(
            result["total_groups"],
            6
        )

        self.assertEqual(

            sum(
                row["valid_salary_jobs"]

                for row in result["items"]
            ),

            2058
        )

        limited = self.get_json(

            API_PREFIX + "/salary/comparison",

            params={

                "career_stage": "fresher",

                "min_salary_samples": 151
            }
        )

        self.assertEqual(
            limited["groups_meeting_minimum_sample"],
            0
        )

        for row in limited["items"]:

            self.assertIsNone(
                row["median_salary_lpa"]
            )

    # -------------------------------------------------
    # 11 - LOCATION INTELLIGENCE
    # -------------------------------------------------

    def test_11_location_overview(self):

        result = self.get_json(
            API_PREFIX + "/locations/overview"
        )

        self.assertEqual(
            result["total_location_labels"],
            42
        )

        self.assertEqual(
            result["locations"][0]["city_name"],
            "Mumbai"
        )

        self.assertEqual(

            sum(
                row["total_jobs"]

                for row in result["locations"]
            ),

            21123
        )

    # -------------------------------------------------
    # 12 - LOCATION BREAKDOWN
    # -------------------------------------------------

    def test_12_location_breakdown(self):

        result = self.get_json(

            API_PREFIX + "/locations/breakdown",

            params={

                "location_id": 24,

                "top_n": 5
            }
        )

        self.assertEqual(
            result["total_jobs"],
            3171
        )

        self.assertEqual(

            sum(
                row["role_jobs"]

                for row in result["role_items"]
            ),

            3171
        )

        self.assertEqual(
            len(result["skill_items"]),
            5
        )

    # -------------------------------------------------
    # 13 - COMPANY PAGINATION
    # -------------------------------------------------

    def test_13_company_pagination(self):

        first = self.get_json(

            API_PREFIX + "/companies/overview",

            params={
                "page": 1,
                "page_size": 25
            }
        )

        second = self.get_json(

            API_PREFIX + "/companies/overview",

            params={
                "page": 2,
                "page_size": 25
            }
        )

        self.assertEqual(
            first["total_company_labels"],
            6944
        )

        first_ids = {

            row["company_id"]

            for row in first["companies"]
        }

        second_ids = {

            row["company_id"]

            for row in second["companies"]
        }

        self.assertFalse(
            first_ids & second_ids
        )

    # -------------------------------------------------
    # 14 - COMPANY PROFILE
    # -------------------------------------------------

    def test_14_company_profile(self):

        result = self.get_json(

            API_PREFIX + "/companies/profile",

            params={
                "company_id": 5919
            }
        )

        self.assertEqual(
            result["total_jobs"],
            503
        )

        self.assertEqual(
            result["valid_salary_jobs"],
            58
        )

        self.assertEqual(

            sum(
                row["job_count"]

                for row in result["roles"]
            ),

            503
        )

    # -------------------------------------------------
    # 15 - PERSONALIZED MATCHING
    # -------------------------------------------------

    def test_15_career_matching(self):

        result = self.post_json(

            API_PREFIX + "/career/match",

            {

                "selected_skill_ids": [
                    59, 60, 53
                ],

                "role_id": 2,

                "career_stage": "fresher",

                "min_match_percentage": 25,

                "top_n": 10
            }
        )

        self.assertEqual(
            result["total_jobs"],
            494
        )

        self.assertEqual(
            result["qualifying_jobs"],
            13
        )

        for job in result["matches"]:

            self.assertEqual(

                job["recorded_skill_count"],

                job["matched_skill_count"]
                + job["missing_skill_count"]
            )

            expected_score = (

                100.0 * job["matched_skill_count"]

                / job["recorded_skill_count"]
            )

            self.assertAlmostEqual(

                job["match_percentage"],

                expected_score,

                delta=0.011
            )

    # -------------------------------------------------
    # 16 - SKILL GAP ANALYSIS
    # -------------------------------------------------

    def test_16_skill_gap_analysis(self):

        result = self.post_json(

            API_PREFIX + "/career/skill-gap",

            {

                "selected_skill_ids": [
                    59, 60, 53
                ],

                "role_id": 2,

                "career_stage": "fresher",

                "min_match_percentage": 25,

                "sort_by": "threshold_gain",

                "top_n": 10
            }
        )

        self.assertEqual(
            result["current_qualifying_jobs"],
            13
        )

        self.assertEqual(

            result["recommendations"][0][
                "potential_qualifying_jobs"
            ],

            66
        )

        for item in result["recommendations"]:

            self.assertNotIn(

                item["skill_id"],

                {59, 60, 53}
            )

    # -------------------------------------------------
    # 17 - JOB EXPLORER
    # -------------------------------------------------

    def test_17_job_explorer(self):

        result = self.get_json(

            API_PREFIX + "/jobs",

            params={

                "role_id": 2,

                "career_stage": "fresher"
            }
        )

        self.assertEqual(
            result["total_jobs"],
            494
        )

        self.assertEqual(
            len(result["jobs"]),
            25
        )

        for job in result["jobs"]:

            self.assertEqual(
                job["role_id"],
                2
            )

            self.assertTrue(
                job["is_fresher_friendly"]
            )

    # -------------------------------------------------
    # 18 - JOB DETAILS
    # -------------------------------------------------

    def test_18_job_details(self):

        result = self.get_json(
            API_PREFIX + "/jobs/7477"
        )

        self.assertEqual(
            result["job_id"],
            7477
        )

        self.assertEqual(
            result["recorded_skill_count"],
            8
        )

        self.assertEqual(
            len(result["skills"]),
            8
        )

    # -------------------------------------------------
    # 19 - BUSINESS INSIGHTS
    # -------------------------------------------------

    def test_19_business_insights(self):

        result = self.get_json(
            API_PREFIX + "/insights"
        )

        self.assertEqual(
            result["total_insights"],
            10
        )

        insights = {

            row["insight_id"]: row

            for row in result["insights"]
        }

        self.assertEqual(

            insights["top_role"]["filter_value"],

            4
        )

        self.assertAlmostEqual(

            insights["salary_coverage"][
                "metric_value"
            ],

            9.74,

            places=2
        )

    # -------------------------------------------------
    # 20 - CSV EXPORTS
    # -------------------------------------------------

    def test_20_csv_exports(self):

        catalog = self.get_json(
            API_PREFIX + "/reports/catalog"
        )

        self.assertEqual(
            catalog["total_reports"],
            7
        )

        expected_counts = {

            "jobs": 21123,

            "roles": 6,

            "skills": 10631,

            "locations": 42,

            "companies": 6944,

            "salary": 6,

            "insights": 10
        }

        for report, expected in expected_counts.items():

            with self.subTest(report=report):

                rows = self.get_csv(report)

                self.assertEqual(
                    len(rows),
                    expected
                )

                if report == "skills":

                    self.assertEqual(

                        sum(
                            int(row["total_jobs"])

                            for row in rows
                        ),

                        160953
                    )

        filtered = self.get_csv(

            "jobs",

            params={

                "role_id": 2,

                "career_stage": "fresher"
            }
        )

        self.assertEqual(
            len(filtered),
            494
        )

    # -------------------------------------------------
    # 21 - API ERROR AND EMPTY STATE HANDLING
    # -------------------------------------------------

    def test_21_error_handling(self):

        self.get_json(

            API_PREFIX + "/jobs/999999",

            expected_status=404
        )

        self.get_json(

            API_PREFIX + "/companies/profile",

            params={
                "company_id": 999999
            },

            expected_status=404
        )

        self.get_json(

            API_PREFIX + "/jobs",

            params={
                "page_size": 101
            },

            expected_status=422
        )

        self.post_json(

            API_PREFIX + "/career/match",

            {
                "selected_skill_ids": [999999]
            },

            expected_status=422
        )

        empty = self.get_json(

            API_PREFIX + "/dashboard/overview",

            params={
                "role_id": 999999
            }
        )

        self.assertEqual(
            empty["total_jobs"],
            0
        )

        self.assertIsNone(
            empty["median_salary_lpa"]
        )

        empty_report = self.get_csv(

            "jobs",

            params={
                "role_id": 999999
            }
        )

        self.assertEqual(
            len(empty_report),
            0
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)