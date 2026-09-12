#!/usr/bin/env python3
"""Migration script to move applied_jobs.json to SQLite database."""

from apps.applications.sqlite_logger import SQLiteAppliedJobsLogger


def main():
    logger = SQLiteAppliedJobsLogger()
    count = logger.migrate_from_json("data/applied_jobs.json")
    print(f"Migrated {count} entries to SQLite database")
    
    # Print stats
    stats = logger.stats()
    print("\nDatabase stats:")
    for status, count in stats.items():
        print(f"  {status}: {count}")


if __name__ == "__main__":
    main()