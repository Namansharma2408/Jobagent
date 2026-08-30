from apps.jobboards.search import (
    build_search_url,
    stream_jobs,
)

url = build_search_url(
    "python developer",
    "India",
    ["Full-time"],
    True,
)

from apps.authagent.auth import LinkedInAuth

auth = LinkedInAuth()
try:
    auth.start()
    page = auth.login()

    count = 0
    for job in stream_jobs(
        page=page,
        keywords=["python developer"],
        location="India",
        job_types=["Full-time"],
        min_salary=0,
        easy_apply_only=False,
        max_pages_per_keyword=2,
    ):
        count += 1
        print(
            f"GOT JOB {count}: "
            f"id={job.job_id} "
            f"title={job.title[:60]!r}"
        )
        if count >= 15:
            break

    print(f"TOTAL YIELDED: {count}")
finally:
    auth.stop()
