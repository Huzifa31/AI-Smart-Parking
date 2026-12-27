AI SMART PARKING AVAILABILITY & FINDER
Beginner setup instructions (Windows)

1. Install Python from https://www.python.org/downloads/
   During installation, tick "Add Python to PATH".
2. Install Visual Studio Code from https://code.visualstudio.com/
3. Extract the SmartParking.zip file.
4. Open VS Code. Select File > Open Folder and choose the extracted SmartParking folder.
5. In VS Code, select Terminal > New Terminal.
6. Create a virtual environment:
      py -m venv .venv
7. Activate it:
      .venv\Scripts\activate
   If PowerShell blocks activation, run this one-time command in that terminal:
      Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   Then run the activation command again.
8. Install packages:
      python -m pip install -r requirements.txt
9. Start the website:
      python app.py
10. Open this address in Chrome:
      http://127.0.0.1:5000

DEMO LOGIN ACCOUNTS
Admin:      username admin       password admin123
Attendant:  username attendant   password attendant123
Driver:     username driver      password driver123

WHAT EACH FILE DOES
app.py                 Main Flask application, routes and database setup.
ai/prediction.py       Demo Random Forest machine-learning model.
templates/             HTML pages shown in the browser.
static/css/style.css   Website design and colours.
requirements.txt       Python packages needed by this project.
database.db            Created automatically when app.py first runs.

HOW TO TEST
- Login as admin and open Admin to see users and occupancy records.
- Open Parking. As admin or attendant, change a space to Occupied or Available.
- Open Dashboard to see updated totals.
- Open AI Prediction, choose a day and hour, and request a prediction.
- Login as driver to view spaces without changing them.

IMPORTANT PROJECT LIMITATIONS
- This is a working academic prototype using sample/demo data.
- The AI model is trained on generated illustrative data, not real university records.
- Parking updates are entered manually by an attendant; no camera or IoT sensor is connected.
- Predictions are estimates, not guaranteed availability.
- The database file is generated automatically. To reset the demo data, stop the app and delete database.db, then run app.py again.
- For deployment, change SECRET_KEY and remove or change demo passwords.

RAILWAY DEPLOYMENT
This project is configured for Railway Railpack with railpack.json. It uses
SQLite, so attach a Railway Volume to the service at /data before deploying.
Keep one service replica when using this SQLite setup.

1. Push this project to a GitHub repository and create a Railway project from it.
2. In the web service settings, add a Volume mounted at /data.
3. In the service settings, set the health check path to /health.
4. Add these service variables before the first deployment:
      DATABASE_PATH=/data/database.db
      SECRET_KEY=<a long random secret>
      ADMIN_USERNAME=<your admin username>
      ADMIN_PASSWORD=<a unique password with at least 12 characters>
      APP_ENV=production
5. Deploy. Railpack installs the Python requirements and starts Gunicorn using
   railpack.json. The database and initial admin account are created
   automatically.
6. Generate a Railway domain and open it to sign in with ADMIN_USERNAME and
   ADMIN_PASSWORD.

Do not enable ENABLE_DEMO_USERS in production. The SQLite volume is suitable
for this small, single-instance prototype; use a managed database such as
PostgreSQL if you need multiple replicas or higher write concurrency.
