cd "C:\Users\fermi\Videos\medi\frontend"
npx playwright test --project=chromium --reporter=line 2>&1 | Select-Object -First 50