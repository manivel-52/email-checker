# Email Checker (Django REST + React)
- backend/checker is plain Python, no Django imports.
- Each file in checks/ has check(email), returning (status, reason) or None.
- Views and tasks call only check_email().
- Frontend goes in frontend/, API calls in frontend/src/api.
- Change only the files needed. List them and wait for my OK.
- Do not change existing function signatures or API formats without asking.
- Do not delete or weaken tests.
- Add tests, run all tests and report the result.
- Keep code simple and explain briefly.