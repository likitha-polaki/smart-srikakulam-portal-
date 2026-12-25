SMART SRIKAKULAM MUNICIPAL CORPORATION PORTAL
ALL-IN-ONE STUDENT PROJECT PACKAGE

RUN ON WINDOWS
1. Extract this ZIP.
2. Open the extracted folder in VS Code.
3. Open Terminal > New Terminal.
4. Run these commands one by one:
   py -m venv venv
   venv\Scripts\activate
   py -m pip install -r requirements.txt
   py app.py
5. Open http://127.0.0.1:5000

DEMO ACCOUNTS
Admin:
  Email: admin@smartskm.local
  Password: admin123
Staff:
  Email: staff@smartskm.local
  Password: staff123
Mayor:
  Email: mayor@smartskm.local
  Password: mayor123

CITIZEN
- Register a citizen account from the website.
- Login and submit complaint.
- Upload optional JPG/JPEG/PNG/WEBP photo (max 5 MB).
- Choose area, category, priority.
- Browser location button can fill GPS coordinates after permission.
- Track complaint using the generated SKM-XXXXXXX ticket.
- View complaint history and submit feedback after Resolved.

ADMIN
- Review/filter complaints.
- Assign complaints to staff.
- Update status and add work notes.
- Toggle staff account active/inactive.
- View summary counts and download CSV report.

STAFF
- View assigned complaints and unassigned complaints.
- Update status and add work update notes.
- Attachments can be opened from the complaint row.

MAYOR
- View summary counts, category chart, area-wise counts, recent complaints.
- Download CSV report.

FEATURE COVERAGE
Implemented as a working academic prototype:
Citizen registration/login/profile identity; complaint submission; image upload; area/category/priority; ticket ID; tracking/history; feedback; complaint categories; status workflow; duplicate review can be done manually by admin; staff accounts; staff assignment; staff work updates; admin management; mayor dashboard; charts; CSV reports; GPS coordinate capture; OpenStreetMap link; Telugu labels on key citizen-facing screens; search/filter.

Not fully integrated / requires external setup:
- Real SMS and email gateway notifications (provider credentials and paid/approved API needed).
- Automatic AI complaint classification and image recognition (requires a trained model and dataset).
- Automatic duplicate detection (currently admin can review similar complaints manually).
- Official municipal corporation data/system, official staff identity verification, government payment systems and official mayor access (requires written authorization and API integration).
- This demo does not send complaints to Srikakulam Municipal Corporation.
- Google Maps API is not required; GPS coordinates link to OpenStreetMap.
- Payment/tax/PMAY services are not implemented; do not treat this portal as an official payment portal.

SECURITY WARNING
This is a college demonstration, not production-ready. Demo passwords are stored plainly for beginner-friendly testing. Before public deployment, use password hashing, CSRF protection, secure sessions, HTTPS, role-based audit controls, upload malware/content validation, database backups, privacy notice, data retention policy and security review. Change SECRET_KEY and all demo credentials. Do not enter real sensitive citizen information.

DATABASE
SQLite database is automatically created at data/smart_srikakulam.db on first run.
Back up this file to preserve project test data.
