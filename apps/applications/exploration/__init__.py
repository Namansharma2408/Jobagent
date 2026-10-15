"""Application-flow exploration (read-only dry-run instrumentation).

Orchestrates the EXISTING FormScanner / FormEngine / knowledge /
answering-policy pipeline against live ATS application pages and records
machine-readable evidence. NEVER submits: no submit call exists anywhere
in this package (enforced by
``tests/test_application_exploration.py::test_exploration_has_no_submit_capability``).
"""
