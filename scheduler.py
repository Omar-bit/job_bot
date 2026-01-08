import time
import random
import os
import json
from browser.applicant import login_and_collect_jobs, apply_to_job

with open("profile.json") as f:
    profile = json.load(f)

while True:
    jobs = login_and_collect_jobs()
    random.shuffle(jobs)

    for job in jobs:
        apply_to_job(job, profile)
        break

    hours = int(os.getenv("APPLY_INTERVAL_HOURS", 6))
    sleep_time = random.randint(hours * 3600, (hours + 1) * 3600)
    time.sleep(sleep_time)
